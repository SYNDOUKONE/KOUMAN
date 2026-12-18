"""Point d'entrée de l'API KOUMA AI.

Lancement :  uvicorn app.main:app --host 0.0.0.0 --port 8000
Les modèles sont chargés UNE fois, au démarrage (lifespan).
"""

from __future__ import annotations

import asyncio
import re
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import public_router, router
from app.core.config import Settings, get_settings
from app.core.database import KoumanDatabase
from app.core.errors import register_error_handlers
from app.core.logging import log_event, setup_logging
from app.core.security import ApiKeyStore, RateLimiter
from app.services.audio import build_audio_service
from app.services.llm import build_llm
from app.services.orchestrator import ChatOrchestrator
from app.services.safety import Fallbacks
from app.services.sessions import SessionStore
from app.services.translator import build_translator

VERSION = "0.4.0"
_REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")


def _load_components(app: FastAPI, settings: Settings) -> None:
    state = app.state
    state.settings = settings
    state.db = KoumanDatabase(settings.db_path)
    state.key_store = ApiKeyStore(settings.api_keys_db)
    state.rate_limiter = RateLimiter(settings.rate_limit_per_minute)
    state.sessions = SessionStore(
        settings.session_ttl_seconds, settings.history_max_turns, db=state.db
    )
    state.translator = build_translator(settings, db=state.db)
    state.llm = build_llm(settings)
    state.audio = build_audio_service(settings, db=state.db)
    orange_prompt_path = settings.system_prompt_path.parent / "system_prompt_orange.txt"
    orange_prompt = (
        orange_prompt_path.read_text(encoding="utf-8") if orange_prompt_path.exists() else None
    )
    state.orchestrator = ChatOrchestrator(
        translator=state.translator,
        llm=state.llm,
        sessions=state.sessions,
        fallbacks=Fallbacks(settings.fallbacks_path),
        system_prompt=settings.system_prompt_path.read_text(encoding="utf-8"),
        max_concurrent_translations=settings.max_concurrent_translations,
        split_reply_sentences=settings.split_reply_sentences,
        orange_system_prompt=orange_prompt,
    )

    # Warmup : précharge le pipeline audio et compile les graphes de calcul
    if hasattr(state.audio, "warmup"):
        state.audio.warmup()
    try:
        # Mini passe de pré-chauffe du traducteur NLLB sur GPU/CPU
        state.translator.translate("i ni ce", "dyu", "fr")
    except Exception:
        pass

    state.ready = True


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.ready = False
        # Chargement dans un thread : le chargement de NLLB prend du temps.
        await asyncio.to_thread(_load_components, app, settings)
        log_event(
            "demarrage",
            translator=app.state.translator.info(),
            llm=app.state.llm.name,
            langues=settings.enabled_languages,
        )
        prewarm_task = None
        if settings.audio_backend == "real":
            async def _prewarm_tts_cache():
                import json
                from app.core.config import ROOT_DIR
                phrases = [
                    "Aw ni sɔgɔma",
                    "I ni cɛ",
                    "N ka kɛnɛ",
                    "Aw bisimila",
                ]
                kb_path = ROOT_DIR / "config" / "orange_kb.json"
                if kb_path.exists():
                    try:
                        kb = json.loads(kb_path.read_text(encoding="utf-8"))
                        for qp in kb.get("quick_phrases", []):
                            if qp.get("dyu"):
                                phrases.append(qp["dyu"])
                    except Exception:
                        pass
                for txt in phrases:
                    try:
                        await app.state.audio.text_to_speech(
                            txt, speaking_rate=settings.tts_default_speaking_rate
                        )
                        await asyncio.sleep(0.2)
                    except asyncio.CancelledError:
                        break
                    except Exception:
                        pass

            prewarm_task = asyncio.create_task(_prewarm_tts_cache())
        try:
            yield
        finally:
            if prewarm_task and not prewarm_task.done():
                prewarm_task.cancel()

    app = FastAPI(
        title="KOUMA AI",
        description="Chatbot et traduction français ↔ dioula (pipeline MT → LLM → MT).",
        version=VERSION,
        lifespan=lifespan,
    )
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
            allow_headers=["X-API-Key", "Authorization", "Content-Type"],
        )

    @app.middleware("http")
    async def request_id(request: Request, call_next):
        incoming = request.headers.get("X-Request-ID", "")
        request.state.request_id = (
            incoming if _REQUEST_ID.fullmatch(incoming) else uuid.uuid4().hex[:12]
        )
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id  # ASCII uniquement
        return response

    register_error_handlers(app)
    app.include_router(public_router)
    app.include_router(router)

    from pathlib import Path
    from fastapi.staticfiles import StaticFiles
    from fastapi.responses import RedirectResponse

    frontend_dir = Path(__file__).resolve().parents[1] / "frontend"
    if frontend_dir.exists():
        app.mount("/ui", StaticFiles(directory=str(frontend_dir), html=True), name="ui")

        @app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
        def index():
            return RedirectResponse(url="/ui")

        @app.get("/favicon.ico", include_in_schema=False)
        def favicon():
            from fastapi.responses import FileResponse
            fav = frontend_dir / "favicon.svg"
            if fav.exists():
                return FileResponse(fav, media_type="image/svg+xml")
            return RedirectResponse(url="/ui")

    return app


app = create_app()
