"""Points d'accès de l'API."""

from __future__ import annotations

import base64
import json
import logging
import re
import secrets
import time

logger = logging.getLogger("kouma")

from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer

from app.core.auth import (
    AuthError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
    verify_google_credential,
)
from app.core.config import ROOT_DIR
from app.core.errors import ApiError
from app.core.languages import LANGUAGES, PIVOT
from app.core.logging import log_event
from app.core.timing import elapsed_ms
from app.schemas import (
    AgencyTicketRequest,
    AudioSynthesizeRequest,
    AudioSynthesizeResponse,
    AudioTranscribeResponse,
    AuthResponse,
    ChatDebug,
    ChatRequest,
    ChatResponse,
    EmailPasswordRequest,
    GoogleAuthRequest,
    ImageAnalyzeResponse,
    ImageGenerateRequest,
    ImageGenerateResponse,
    LanguageInfo,
    LinkAccountRequest,
    LinkedAccountOut,
    SaveSessionRequest,
    TokenStatsOut,
    TranslateRequest,
    TranslateResponse,
    UserOut,
    VoiceChatResponse,
)
from app.services.llm import LLMUnavailable

router = APIRouter(prefix="/api/v1")
public_router = APIRouter()

# Déclarer la clé comme schéma de sécurité (et non comme simple en-tête) :
# Swagger affiche alors un bouton « Authorize » et un cadenas sur les routes protégées.
# auto_error=False : c'est nous qui renvoyons le 401, au format d'erreur uniforme.
api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
    description="Clé d'API de l'application cliente (créée avec scripts/manage_keys.py).",
)
bearer_scheme = HTTPBearer(auto_error=False)


# --------------------------------------------------------------------------- #
# Dépendances                                                                 #
# --------------------------------------------------------------------------- #
def get_state(request: Request):
    state = request.app.state
    if not getattr(state, "ready", False):
        raise ApiError(503, "modele_indisponible", "Le service démarre, réessayez dans un instant.")
    return state


def get_optional_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict | None:
    state = get_state(request)
    if creds and creds.credentials:
        try:
            payload = decode_access_token(creds.credentials, state.settings.jwt_secret)
            user = state.db.get_user(payload["sub"])
            if user:
                return user
        except AuthError:
            pass
    return None


def require_auth_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    state = get_state(request)
    if not creds or not creds.credentials:
        raise ApiError(401, "non_authentifie", "Connexion requise (jeton Bearer absent).")
    try:
        payload = decode_access_token(creds.credentials, state.settings.jwt_secret)
    except AuthError as exc:
        raise ApiError(401, "jeton_invalide", str(exc)) from exc
    user = state.db.get_user(payload["sub"])
    if not user:
        raise ApiError(401, "utilisateur_introuvable", "Compte utilisateur introuvable.")
    return user


def require_client(
    request: Request,
    x_api_key: str | None = Depends(api_key_header),
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    state = get_state(request)
    user_id: str | None = None
    client: str | None = None

    # 1. Vérifier si un JWT utilisateur est fourni
    if creds and creds.credentials:
        try:
            payload = decode_access_token(creds.credentials, state.settings.jwt_secret)
            user = state.db.get_user(payload["sub"])
            if user:
                user_id = user["id"]
                client = user_id
        except AuthError:
            pass

    # 2. Vérifier si une clé X-API-Key liée à un compte utilisateur est fournie
    if x_api_key and getattr(state, "db", None) is not None:
        linked_user = state.db.lookup_user_by_api_key(x_api_key)
        if linked_user:
            user_id = linked_user["id"]
            client = user_id

    # 3. Fallback clé API classique ou mode anonyme
    if client is None:
        if not state.settings.auth_enabled:
            client = "anonyme"
        else:
            client = state.key_store.lookup(x_api_key) if x_api_key else None
            if client is None:
                raise ApiError(401, "cle_invalide", "Clé d'API absente ou invalide (X-API-Key).")

    if not state.rate_limiter.allow(client):
        raise ApiError(429, "trop_de_requetes", "Trop de requêtes, réessayez dans une minute.")
    request.state.client = client
    request.state.user_id = user_id
    return client


def _check_lang(state, code: str, allow_pivot: bool) -> None:
    if code == PIVOT and allow_pivot:
        return
    if code not in LANGUAGES:
        raise ApiError(422, "langue_inconnue", f"Langue inconnue : {code!r}.")
    if code == PIVOT and not allow_pivot:
        raise ApiError(422, "langue_invalide", "Cette opération nécessite une langue locale (ex: 'dyu').")
    if code != PIVOT and code not in state.settings.enabled_languages:
        raise ApiError(422, "langue_desactivee", f"Langue non activée : {code!r}.")


def _check_length(state, text: str) -> None:
    if len(text) > state.settings.max_message_chars:
        raise ApiError(
            422,
            "message_trop_long",
            f"Message trop long (max {state.settings.max_message_chars} caractères).",
        )


# --------------------------------------------------------------------------- #
# Points d'accès publics                                                       #
# --------------------------------------------------------------------------- #
@public_router.get("/health", tags=["service"])
def health(request: Request):
    state = request.app.state
    ready = getattr(state, "ready", False)
    body = {"status": "ok" if ready else "chargement", "version": request.app.version}
    if ready:
        body.update(
            translator=state.translator.info(),
            llm=state.llm.name,
            llm_model=getattr(state.llm, "model", None),
            audio=getattr(state, "audio", None) and state.audio.info(),
            languages_enabled=state.settings.enabled_languages,
            sessions_actives=len(state.sessions),
        )
    return body


@router.get("/languages", response_model=list[LanguageInfo], tags=["service"])
def languages(request: Request):
    enabled = get_state(request).settings.enabled_languages
    return [
        LanguageInfo(code=lang.code, name=lang.name, enabled=lang.code in enabled)
        for lang in LANGUAGES.values()
        if lang.code != PIVOT
    ]


# --------------------------------------------------------------------------- #
# Points d'accès protégés                                                      #
# --------------------------------------------------------------------------- #
@router.post("/translate", response_model=TranslateResponse, tags=["traduction"])
async def translate(req: TranslateRequest, request: Request, client: str = Depends(require_client)):
    state = request.app.state
    _check_lang(state, req.src, allow_pivot=True)
    _check_lang(state, req.tgt, allow_pivot=True)
    if req.src == req.tgt or PIVOT not in (req.src, req.tgt):
        raise ApiError(422, "sens_invalide", "Seuls les sens français ↔ langue locale sont gérés.")
    _check_length(state, req.text)

    t0 = time.perf_counter()
    translation = await state.orchestrator.translate(req.text, req.src, req.tgt)
    elapsed = elapsed_ms(t0)
    log_event(
        "translate",
        request_id=request.state.request_id,
        client=client,
        sens=f"{req.src}-{req.tgt}",
        time_ms=elapsed,
    )
    return TranslateResponse(
        text=req.text, src=req.src, tgt=req.tgt, translation=translation, time_ms=elapsed
    )


@router.post("/chat", response_model=ChatResponse, response_model_exclude_none=True, tags=["chat"])
async def chat(
    req: ChatRequest,
    request: Request,
    debug: bool = Query(default=False, description="Détails internes (si autorisé par la config)"),
    client: str = Depends(require_client),
):
    state = request.app.state
    _check_lang(state, req.lang, allow_pivot=True)
    _check_length(state, req.message)

    user_id = getattr(request.state, "user_id", None)
    user_api_keys = state.db.get_user_provider_keys(user_id) if user_id else None

    # La session est rattachée au client/utilisateur : deux comptes ne partagent jamais un historique.
    try:
        result = await state.orchestrator.chat(
            f"{client}:{req.session_id}",
            req.message,
            req.lang,
            tgt_lang=req.tgt_lang,
            user_api_keys=user_api_keys,
            profile=req.profile,
        )
    except LLMUnavailable as exc:
        raise ApiError(
            503, "llm_indisponible", "Le service de conversation est indisponible, réessayez."
        ) from exc

    tokens_used = int((result.usage or {}).get("total_tokens", 0))
    token_balance = None
    if user_id and tokens_used > 0:
        state.db.record_token_usage(
            user_id=user_id,
            session_id=req.session_id,
            provider=result.usage.get("provider", "cascade"),
            model=result.usage.get("model", ""),
            prompt_tokens=result.usage.get("prompt_tokens", 0),
            completion_tokens=result.usage.get("completion_tokens", 0),
            total_tokens=tokens_used,
            action="chat",
        )
        u_row = state.db.get_user(user_id)
        if u_row:
            token_balance = u_row["token_balance"]

    log_event(
        "chat",
        request_id=request.state.request_id,
        client=client,
        lang=req.lang,
        tgt_lang=result.reply_lang,
        timings_ms=result.timings_ms,
        tokens=tokens_used,
        fallback=result.fallback_reason,
    )
    response = ChatResponse(
        session_id=req.session_id,
        lang=result.reply_lang,
        reply=result.reply,
        tokens_used=tokens_used,
        token_balance=token_balance,
    )
    if debug and state.settings.debug_allowed:
        response.debug = ChatDebug(
            fr_input=result.fr_input,
            fr_reply=result.fr_reply,
            timings_ms=result.timings_ms,
            fallback_reason=result.fallback_reason,
        )
    return response


# --------------------------------------------------------------------------- #
# Points d'accès Audio (TTS, STT & Voice Chat)                                 #
# --------------------------------------------------------------------------- #
@router.post("/audio/synthesize", response_model=AudioSynthesizeResponse, tags=["audio"])
async def audio_synthesize(
    req: AudioSynthesizeRequest,
    request: Request,
    format: str = Query(
        default="base64",
        description="Format de retour : 'base64' (JSON) ou 'wav' (flux audio/wav binaire)",
    ),
    client: str = Depends(require_client),
):
    """Synthèse vocale (TTS) Dioula via Meta MMS-TTS avec modulation de vitesse."""
    state = request.app.state
    _check_lang(state, req.lang, allow_pivot=False)
    _check_length(state, req.text)

    t0 = time.perf_counter()
    wav_bytes, duration_s, sr = await state.audio.text_to_speech(
        req.text, speaking_rate=req.speaking_rate, fast_mode=req.fast_mode
    )
    elapsed = elapsed_ms(t0)

    log_event(
        "audio_synthesize",
        request_id=request.state.request_id,
        client=client,
        lang=req.lang,
        speaking_rate=req.speaking_rate,
        fast_mode=req.fast_mode,
        duration_s=duration_s,
        time_ms=elapsed,
    )

    if format == "wav" or request.headers.get("accept") == "audio/wav":
        return Response(content=wav_bytes, media_type="audio/wav")

    return AudioSynthesizeResponse(
        text=req.text,
        lang=req.lang,
        speaking_rate=req.speaking_rate,
        audio_base64=base64.b64encode(wav_bytes).decode("ascii"),
        sampling_rate=sr,
        duration_s=duration_s,
        time_ms=elapsed,
    )


@router.post("/audio/transcribe", response_model=AudioTranscribeResponse, tags=["audio"])
async def audio_transcribe(
    request: Request,
    file: UploadFile = File(..., description="Fichier audio WAV, MP3 ou OGG"),
    lang: str = Query(default="dyu", description="Langue de transcription"),
    client: str = Depends(require_client),
):
    """Reconnaissance vocale (STT) Dioula via Whisper Dioula (16 kHz mono)."""
    state = request.app.state
    _check_lang(state, lang, allow_pivot=True)

    audio_bytes = await file.read()
    if not audio_bytes:
        raise ApiError(422, "audio_vide", "Le fichier audio fourni est vide.")

    t0 = time.perf_counter()
    text = await state.audio.speech_to_text(
        audio_bytes, filename=file.filename or "audio.wav", lang=lang
    )
    elapsed = elapsed_ms(t0)

    log_event(
        "audio_transcribe",
        request_id=request.state.request_id,
        client=client,
        lang=lang,
        filename=file.filename,
        text=text,
        time_ms=elapsed,
    )
    return AudioTranscribeResponse(text=text, lang=lang, time_ms=elapsed)


@router.post(
    "/chat/voice",
    response_model=VoiceChatResponse,
    response_model_exclude_none=True,
    tags=["chat", "audio"],
)
async def chat_voice(
    request: Request,
    session_id: str = Form(..., description="Identifiant de session de conversation"),
    lang: str = Form(default="dyu", description="Langue de conversation ('dyu' ou 'fr')"),
    tgt_lang: str | None = Form(default=None, description="Langue souhaitée pour la réponse ('dyu' ou 'fr')"),
    speaking_rate: float = Form(
        default=1.0, description="Vitesse TTS (1.0 = normal, <1.0 = plus lent)"
    ),
    live: bool = Form(default=False, description="Active les optimisations temps réel du Mode Live"),
    profile: str | None = Form(default=None, description="Profil assistant ('standard' ou 'orange_agence')"),
    file: UploadFile = File(..., description="Fichier audio parlé par l'utilisateur"),
    debug: bool = Query(default=False, description="Détails internes si autorisés"),
    client: str = Depends(require_client),
):
    """Pipeline multimodal complet : Audio parlé -> STT -> LLM -> TTS audio (si dioula)."""
    state = request.app.state
    _check_lang(state, lang, allow_pivot=True)

    audio_bytes = await file.read()
    if not audio_bytes:
        raise ApiError(422, "audio_vide", "Le fichier audio fourni est vide.")

    user_id = getattr(request.state, "user_id", None)
    user_api_keys = state.db.get_user_provider_keys(user_id) if user_id else None

    timings = {}
    total_t0 = time.perf_counter()

    # 1. Reconnaissance vocale (STT)
    t0 = time.perf_counter()
    try:
        user_transcript = await state.audio.speech_to_text(
            audio_bytes, filename=file.filename or "audio.wav", lang=lang, fast_mode=live
        )
    except Exception as exc:
        logger.warning("Erreur non fatale STT: %s", exc)
        user_transcript = ""
    timings["stt"] = elapsed_ms(t0)

    if not user_transcript or not any(char.isalnum() for char in user_transcript):
        raise ApiError(422, "audio_inintelligible", "Impossible de transcrire l'audio envoyé. Veuillez reparler clairement dans le micro.")

    # 2. Pipeline conversationnel avec support bilingue et consigne dynamique
    try:
        chat_result = await state.orchestrator.chat(
            f"{client}:{session_id}",
            user_transcript,
            lang,
            tgt_lang=tgt_lang,
            user_api_keys=user_api_keys,
            live=live,
            profile=profile,
        )
    except LLMUnavailable as exc:
        raise ApiError(
            503, "llm_indisponible", "Le service de conversation est indisponible, réessayez."
        ) from exc
    except Exception as exc:
        logger.error("Erreur orchestrator chat: %s", exc)
        raise ApiError(500, "erreur_chat", f"Erreur lors de la génération de la réponse: {exc}")
    timings.update(chat_result.timings_ms)

    tokens_used = int((chat_result.usage or {}).get("total_tokens", 0))
    token_balance = None
    if user_id and tokens_used > 0:
        state.db.record_token_usage(
            user_id=user_id,
            session_id=session_id,
            provider=chat_result.usage.get("provider", "cascade"),
            model=chat_result.usage.get("model", ""),
            prompt_tokens=chat_result.usage.get("prompt_tokens", 0),
            completion_tokens=chat_result.usage.get("completion_tokens", 0),
            total_tokens=tokens_used,
            action="chat_live" if live else "chat_voice",
        )
        u_row = state.db.get_user(user_id)
        if u_row:
            token_balance = u_row["token_balance"]

    reply_lang = getattr(chat_result, "reply_lang", lang)
    audio_b64 = None

    # 3. Synthèse vocale si la réponse est en Dioula
    if reply_lang == "dyu":
        t0 = time.perf_counter()
        try:
            wav_bytes, duration_s, _ = await state.audio.text_to_speech(
                chat_result.reply, speaking_rate=speaking_rate, fast_mode=live
            )
            timings["tts"] = elapsed_ms(t0)
            audio_b64 = base64.b64encode(wav_bytes).decode("ascii")
        except Exception as exc:
            logger.warning("Erreur non fatale TTS: %s", exc)
            audio_b64 = None

    timings["total"] = elapsed_ms(total_t0)

    log_event(
        "chat_voice",
        request_id=request.state.request_id,
        client=client,
        lang=lang,
        tgt_lang=reply_lang,
        live=live,
        transcript=user_transcript,
        timings_ms=timings,
        tokens=tokens_used,
        fallback=chat_result.fallback_reason,
    )

    response = VoiceChatResponse(
        session_id=session_id,
        lang=lang,
        user_transcript=user_transcript,
        reply_text=chat_result.reply,
        audio_base64=audio_b64,
        reply_lang=reply_lang,
        timings_ms=timings,
        tokens_used=tokens_used,
        token_balance=token_balance,
    )
    if debug and state.settings.debug_allowed:
        response.debug = ChatDebug(
            fr_input=chat_result.fr_input,
            fr_reply=chat_result.fr_reply,
            timings_ms=timings,
            fallback_reason=chat_result.fallback_reason,
        )
    return response


# --------------------------------------------------------------------------- #
# Authentification Google / E-mail, Comptes liés, Tokens & Sessions DB       #
# --------------------------------------------------------------------------- #
@router.get("/auth/config", tags=["auth"])
def auth_config(request: Request):
    state = get_state(request)
    return {
        "google_client_id": state.settings.google_client_id or "",
        "google_enabled": bool(state.settings.google_client_id),
    }


def _auth_response_for_user(state, user: dict) -> AuthResponse:
    token = create_access_token(
        user_id=user["id"],
        secret=state.settings.jwt_secret,
        email=user.get("email"),
        name=user.get("name"),
        provider=user.get("auth_provider", "email"),
    )
    linked = state.db.list_linked_accounts(user["id"])
    return AuthResponse(
        access_token=token,
        user=UserOut(**user),
        linked_accounts=[LinkedAccountOut(**account) for account in linked],
    )


@router.post("/auth/google", response_model=AuthResponse, tags=["auth"])
def auth_google(req: GoogleAuthRequest, request: Request):
    state = get_state(request)
    try:
        profile = verify_google_credential(req.credential, state.settings.google_client_id)
    except AuthError as exc:
        raise ApiError(401, "google_auth_invalide", str(exc)) from exc

    user = state.db.upsert_google_user(
        sub=profile["sub"],
        email=profile["email"],
        name=profile["name"],
        picture=profile.get("picture"),
        initial_balance=state.settings.initial_token_balance,
    )
    return _auth_response_for_user(state, user)


@router.post("/auth/register", response_model=AuthResponse, tags=["auth"])
def auth_register(req: EmailPasswordRequest, request: Request):
    state = get_state(request)
    email = req.email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ApiError(422, "email_invalide", "Saisissez une adresse e-mail valide.")
    name = email.split("@", 1)[0][:80] or email
    user = state.db.register_email_user(
        email=email,
        name=name,
        password_hash=hash_password(req.password),
        initial_balance=state.settings.initial_token_balance,
    )
    if user is None:
        raise ApiError(
            409,
            "compte_existant",
            "Cette adresse a déjà un compte. Connectez-vous avec votre méthode habituelle.",
        )
    return _auth_response_for_user(state, user)


@router.post("/auth/login", response_model=AuthResponse, tags=["auth"])
def auth_login(req: EmailPasswordRequest, request: Request):
    state = get_state(request)
    email = req.email.strip().lower()
    user = state.db.get_email_user(email)
    if not user or not verify_password(req.password, user.get("password_hash", "")):
        raise ApiError(401, "identifiants_invalides", "E-mail ou mot de passe incorrect.")
    state.db.mark_user_login(user["id"])
    user["last_login_at"] = time.time()
    return _auth_response_for_user(state, user)


@router.get("/auth/me", tags=["auth"])
def auth_me(request: Request, user: dict = Depends(require_auth_user)):
    state = get_state(request)
    return {
        "user": UserOut(**user),
        "linked_accounts": state.db.list_linked_accounts(user["id"]),
        "token_stats": state.db.get_token_stats(user["id"]),
    }


@router.get("/accounts", tags=["accounts"])
def list_accounts(request: Request, user: dict = Depends(require_auth_user)):
    state = get_state(request)
    return {
        "linked_accounts": state.db.list_linked_accounts(user["id"]),
        "token_stats": state.db.get_token_stats(user["id"]),
    }


@router.post("/accounts/link", tags=["accounts"])
def link_account(
    req: LinkAccountRequest, request: Request, user: dict = Depends(require_auth_user)
):
    state = get_state(request)
    provider = req.provider.strip().lower()
    allowed = {"openrouter", "groq", "gemini", "kouman_api"}
    if provider not in allowed:
        raise ApiError(422, "fournisseur_invalide", f"Fournisseur non supporté : {provider!r}.")

    raw_token = req.token_value.strip()
    generated_key = None
    if provider == "kouman_api" and not raw_token:
        raw_token = "kma_" + secrets.token_urlsafe(24)
        generated_key = raw_token

    if not raw_token:
        raise ApiError(422, "token_requis", "Veuillez fournir un jeton / clé API valide.")

    linked = state.db.link_provider_account(
        user_id=user["id"],
        provider=provider,
        account_label=req.account_label.strip() or provider.upper(),
        token_value=raw_token,
    )
    if generated_key:
        linked["generated_key"] = generated_key
    return {"account": linked, "linked_accounts": state.db.list_linked_accounts(user["id"])}


@router.delete("/accounts/{account_id}", tags=["accounts"])
def unlink_account(
    account_id: int, request: Request, user: dict = Depends(require_auth_user)
):
    state = get_state(request)
    ok = state.db.unlink_provider_account(user["id"], account_id)
    if not ok:
        raise ApiError(404, "compte_introuvable", "Compte lié introuvable.")
    return {"ok": True, "linked_accounts": state.db.list_linked_accounts(user["id"])}


@router.get("/tokens/stats", response_model=TokenStatsOut, tags=["accounts"])
def token_stats(request: Request, user: dict = Depends(require_auth_user)):
    state = get_state(request)
    return TokenStatsOut(**state.db.get_token_stats(user["id"]))


@router.get("/sessions", tags=["sessions"])
def list_sessions(request: Request, user: dict = Depends(require_auth_user)):
    state = get_state(request)
    return {"sessions": state.db.list_user_sessions(user["id"])}


@router.post("/sessions", tags=["sessions"])
def save_session(
    req: SaveSessionRequest, request: Request, user: dict = Depends(require_auth_user)
):
    state = get_state(request)
    res = state.db.save_ui_session(
        user_id=user["id"],
        session_id=req.session_id,
        title=req.title,
        lang=req.lang,
        tgt_lang=req.tgt_lang,
        messages=req.messages,
    )
    return res


@router.delete("/sessions/{session_id}", tags=["sessions"])
def delete_session(
    session_id: str, request: Request, user: dict = Depends(require_auth_user)
):
    state = get_state(request)
    state.db.delete_user_session(user["id"], session_id)
    return {"ok": True}


# --------------------------------------------------------------------------- #
# Mode Agence Orange (Guichet bilingue, phrases rapides & tickets)            #
# --------------------------------------------------------------------------- #
@router.get("/agency/config", tags=["agence"])
def agency_config(request: Request):
    get_state(request)
    kb_path = ROOT_DIR / "config" / "orange_kb.json"
    if not kb_path.exists():
        return {"categories": [], "ussd_shortcuts": [], "quick_phrases": []}
    return json.loads(kb_path.read_text(encoding="utf-8"))


@router.get("/agency/tickets", tags=["agence"])
def agency_list_tickets(request: Request, client: str = Depends(require_client)):
    state = get_state(request)
    tickets = state.db.list_agency_tickets(limit=30)
    return {"tickets": tickets}


@router.post("/agency/tickets", tags=["agence"])
async def agency_create_ticket(
    req: AgencyTicketRequest,
    request: Request,
    client: str = Depends(require_client),
):
    state = get_state(request)
    user_id = getattr(request.state, "user_id", None) or client
    summary = req.summary_fr.strip()

    if not summary and req.auto_summarize and req.session_id:
        sess = state.sessions.get(f"{client}:{req.session_id}", req.lang, keep_history=True)
        if sess.history_fr:
            last_msgs = " | ".join(
                f"{'Client' if m['role'] == 'user' else 'Conseiller'}: {m['content']}"
                for m in sess.history_fr[-4:]
            )
            summary = last_msgs[:400]
        else:
            summary = f"Assistance guichet Orange ({req.category})"

    if not summary:
        summary = f"Passage guichet Orange ({req.category})"

    ticket = state.db.create_agency_ticket(
        user_id=user_id,
        session_id=req.session_id,
        category=req.category,
        summary_fr=summary,
        status=req.status,
        lang=req.lang,
    )
    return {"ticket": ticket}


# --------------------------------------------------------------------------- #
# Images : Analyse (Vision Gemini) & Génération (Gemini / Pollinations)       #
# --------------------------------------------------------------------------- #
@router.post("/images/analyze", response_model=ImageAnalyzeResponse, tags=["images"])
async def analyze_image(
    request: Request,
    session_id: str = Form(default="default"),
    lang: str = Form(default="fr"),
    tgt_lang: str | None = Form(default=None),
    prompt: str = Form(default=""),
    file: UploadFile = File(...),
    client: str = Depends(require_client),
):
    """Analyse une image envoyée par l'utilisateur et répond en Français ou Dioula."""
    import asyncio
    state = request.app.state
    _check_lang(state, lang, allow_pivot=True)
    effective_tgt = tgt_lang if tgt_lang in (PIVOT, "dyu") else lang

    img_bytes = await file.read()
    if not img_bytes:
        raise ApiError(422, "image_vide", "Le fichier image fourni est vide.")
    if len(img_bytes) > 10 * 1024 * 1024:
        raise ApiError(422, "image_trop_grande", "L'image dépasse la taille maximale de 10 Mo.")

    mime_type = (file.content_type or "image/jpeg").lower()
    if not mime_type.startswith("image/"):
        mime_type = "image/jpeg"

    user_id = getattr(request.state, "user_id", None)
    user_keys = state.db.get_user_provider_keys(user_id) if user_id else {}
    gemini_key = (user_keys or {}).get("gemini") or state.settings.gemini_api_key
    if not gemini_key:
        raise ApiError(503, "vision_indisponible", "Aucune clé Gemini configurée pour l'analyse d'image.")

    timings: dict[str, float] = {}
    t_total = time.perf_counter()

    clean_prompt = prompt.strip()
    if clean_prompt and lang != PIVOT:
        t0 = time.perf_counter()
        fr_prompt = await state.orchestrator.translate(clean_prompt, lang, PIVOT, num_beams=1)
        timings["mt_in"] = elapsed_ms(t0)
    else:
        fr_prompt = clean_prompt or "Décris clairement ce que tu vois sur cette image en français simple (2 à 3 phrases courtes)."
        timings["mt_in"] = 0.0

    def _run_vision():
        from google import genai
        from google.genai import types

        g_client = genai.Client(api_key=gemini_key)
        instruction = (
            f"{fr_prompt}\n"
            "(Réponds en français simple et clair, sans markdown ni puces, en 2 ou 3 phrases maximum.)"
        )
        resp = g_client.models.generate_content(
            model=state.settings.gemini_model,
            contents=[
                types.Part.from_bytes(data=img_bytes, mime_type=mime_type),
                instruction,
            ],
            config=types.GenerateContentConfig(temperature=0.3, max_output_tokens=260),
        )
        text = (resp.text or "").strip()
        meta = getattr(resp, "usage_metadata", None)
        tot = int(getattr(meta, "total_token_count", 0) or 0) if meta else max(50, len(text) // 4)
        return text, tot

    t0 = time.perf_counter()
    try:
        fr_reply, tokens_used = await asyncio.to_thread(_run_vision)
    except Exception as exc:
        logger.warning("Erreur vision Gemini: %s", exc)
        raise ApiError(503, "vision_erreur", f"Impossible d'analyser l'image : {exc}") from exc
    timings["llm"] = elapsed_ms(t0)

    if not fr_reply:
        fr_reply = "Je vois bien l'image, mais je n'ai pas pu en extraire de description."

    if effective_tgt == "dyu":
        t0 = time.perf_counter()
        reply, _ = await state.orchestrator.translate_reply(fr_reply, PIVOT, "dyu", num_beams=1)
        timings["mt_out"] = elapsed_ms(t0)
    else:
        reply = fr_reply
        timings["mt_out"] = 0.0

    timings["total"] = elapsed_ms(t_total)

    token_balance = None
    if user_id and tokens_used > 0:
        state.db.record_token_usage(
            user_id=user_id,
            session_id=session_id,
            provider="gemini",
            model=state.settings.gemini_model,
            prompt_tokens=tokens_used,
            completion_tokens=0,
            total_tokens=tokens_used,
            action="image_analyze",
        )
        u_row = state.db.get_user(user_id)
        if u_row:
            token_balance = u_row["token_balance"]

    return ImageAnalyzeResponse(
        session_id=session_id,
        lang=lang,
        reply_lang=effective_tgt,
        reply=reply,
        fr_reply=fr_reply,
        mime_type=mime_type,
        timings_ms=timings,
        tokens_used=tokens_used,
        token_balance=token_balance,
    )


@router.post("/images/generate", response_model=ImageGenerateResponse, tags=["images"])
async def generate_image(
    req: ImageGenerateRequest,
    request: Request,
    client: str = Depends(require_client),
):
    """Génère une image à partir d'un prompt en Français ou Dioula."""
    import asyncio
    import urllib.parse
    import httpx

    state = request.app.state
    _check_lang(state, req.lang, allow_pivot=True)
    t0 = time.perf_counter()

    prompt_fr = req.prompt.strip()
    if req.lang != PIVOT:
        prompt_fr = await state.orchestrator.translate(prompt_fr, req.lang, PIVOT, num_beams=1)

    # Traduire/enrichir en anglais concis pour les modèles de diffusion
    en_prompt = prompt_fr
    try:
        en_prompt_raw = await asyncio.to_thread(
            state.llm.reply,
            [{"role": "user", "content": f"Translate this image prompt to clear, descriptive English in one short sentence without quotes: {prompt_fr}"}],
            "You translate image prompts into concise English visual descriptions. Output only the English prompt.",
        )
        if en_prompt_raw and len(en_prompt_raw.strip()) > 2:
            en_prompt = en_prompt_raw.strip().strip('"')
    except Exception:
        pass

    user_id = getattr(request.state, "user_id", None)
    user_keys = state.db.get_user_provider_keys(user_id) if user_id else {}
    gemini_key = (user_keys or {}).get("gemini") or state.settings.gemini_api_key

    img_bytes: bytes | None = None
    mime_type = "image/jpeg"
    provider = "pollinations"

    # 1. Essai rapide via Gemini Image si disponible
    if gemini_key:
        def _try_gemini_img():
            from google import genai
            from google.genai import types
            g_client = genai.Client(api_key=gemini_key)
            ri = g_client.models.generate_content(
                model="gemini-2.5-flash-image",
                contents=en_prompt,
                config=types.GenerateContentConfig(response_modalities=["IMAGE", "TEXT"]),
            )
            for part in ri.candidates[0].content.parts:
                if part.inline_data and part.inline_data.data:
                    return bytes(part.inline_data.data), (part.inline_data.mime_type or "image/png")
            return None, None

        try:
            g_bytes, g_mime = await asyncio.to_thread(_try_gemini_img)
            if g_bytes:
                img_bytes = g_bytes
                mime_type = g_mime or "image/png"
                provider = "gemini-image"
        except Exception:
            img_bytes = None

    # 2. Fallback gratuit Pollinations (Flux)
    if not img_bytes:
        encoded = urllib.parse.quote(en_prompt)
        url = f"https://image.pollinations.ai/prompt/{encoded}?width={req.width}&height={req.height}&nologo=true"
        try:
            async with httpx.AsyncClient(timeout=35.0, follow_redirects=True) as hc:
                resp = await hc.get(url)
                if resp.status_code == 200 and resp.content:
                    img_bytes = resp.content
                    mime_type = resp.headers.get("content-type", "image/jpeg").split(";")[0]
                    provider = "pollinations"
        except Exception as exc:
            raise ApiError(503, "image_gen_indisponible", f"Génération d'image indisponible : {exc}") from exc

    if not img_bytes:
        raise ApiError(503, "image_gen_echec", "Aucune image générée par les fournisseurs.")

    return ImageGenerateResponse(
        prompt=req.prompt,
        en_prompt=en_prompt,
        image_base64=base64.b64encode(img_bytes).decode("ascii"),
        mime_type=mime_type,
        provider=provider,
        time_ms=elapsed_ms(t0),
    )
