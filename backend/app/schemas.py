"""Schémas d'entrée/sortie (Pydantic v2)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128, examples=["user-42"])
    lang: str = Field(..., examples=["dyu"])
    message: str = Field(..., min_length=1, examples=["I ni sɔgɔma"])
    tgt_lang: str | None = Field(default=None, examples=["fr", "dyu"], description="Langue de réponse souhaitée")
    profile: str | None = Field(default=None, examples=["standard", "orange_agence"])


class ChatDebug(BaseModel):
    fr_input: str
    fr_reply: str
    timings_ms: dict[str, float]
    fallback_reason: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    lang: str
    reply: str
    tokens_used: int = 0
    token_balance: int | None = None
    debug: ChatDebug | None = None


class TranslateRequest(BaseModel):
    text: str = Field(..., min_length=1, examples=["Bonjour, comment vas-tu ?"])
    src: str = Field(..., examples=["fr"])
    tgt: str = Field(..., examples=["dyu"])


class TranslateResponse(BaseModel):
    text: str
    src: str
    tgt: str
    translation: str
    time_ms: float


class LanguageInfo(BaseModel):
    code: str
    name: str
    enabled: bool


class AudioSynthesizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000, examples=["I ni sɔgɔma, i ka kɛnɛ wa ?"])
    lang: str = Field(default="dyu", examples=["dyu"])
    speaking_rate: float = Field(
        default=1.0, ge=0.5, le=2.0, description="Vitesse de voix (1.0 = normal, 0.75 = ralenti)"
    )
    fast_mode: bool = Field(default=False, description="Synthèse rapide pour la lecture automatique")


class AudioSynthesizeResponse(BaseModel):
    text: str
    lang: str
    speaking_rate: float
    audio_base64: str
    sampling_rate: int
    duration_s: float
    time_ms: float


class AudioTranscribeResponse(BaseModel):
    text: str
    lang: str
    time_ms: float


class VoiceChatResponse(BaseModel):
    session_id: str
    lang: str
    user_transcript: str
    reply_text: str
    audio_base64: str | None = None
    reply_lang: str = "dyu"
    timings_ms: dict[str, float]
    tokens_used: int = 0
    token_balance: int | None = None
    debug: ChatDebug | None = None


# --------------------------------------------------------------------------- #
# Authentification Google, Comptes liés & Tokens                              #
# --------------------------------------------------------------------------- #
class GoogleAuthRequest(BaseModel):
    credential: str = Field(..., min_length=10, description="Google ID Token ou OAuth2 Access Token")


class EmailPasswordRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)


class UserOut(BaseModel):
    id: str
    email: str | None = None
    name: str
    picture: str | None = None
    auth_provider: str = "local"
    token_balance: int = 50000
    tokens_used: int = 0


class LinkedAccountOut(BaseModel):
    id: int
    provider: str
    account_label: str
    external_id: str
    token_preview: str = ""
    is_active: int = 1
    created_at: float


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    linked_accounts: list[LinkedAccountOut] = Field(default_factory=list)


class LinkAccountRequest(BaseModel):
    provider: str = Field(..., description="openrouter | groq | gemini | kouman_api")
    account_label: str = Field(default="", max_length=100)
    token_value: str = Field(default="", max_length=512)


class TokenStatsOut(BaseModel):
    token_balance: int
    tokens_used: int
    by_provider: dict[str, int] = Field(default_factory=dict)
    recent_logs: list[dict] = Field(default_factory=list)


class SaveSessionRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128)
    title: str = Field(default="Nouvelle discussion", max_length=200)
    lang: str = Field(default="dyu")
    tgt_lang: str | None = Field(default=None)
    messages: list[dict] = Field(default_factory=list)


class AgencyTicketRequest(BaseModel):
    session_id: str = Field(default="", max_length=128)
    category: str = Field(default="orange_money", max_length=64)
    summary_fr: str = Field(default="", max_length=1000)
    status: str = Field(default="resolu", max_length=32)
    lang: str = Field(default="dyu", max_length=16)
    auto_summarize: bool = Field(default=True)


class ImageGenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=2, max_length=800)
    lang: str = Field(default="fr")
    session_id: str = Field(default="default", max_length=128)
    width: int = Field(default=768, ge=256, le=1024)
    height: int = Field(default=768, ge=256, le=1024)


class ImageGenerateResponse(BaseModel):
    prompt: str
    en_prompt: str
    image_base64: str
    mime_type: str = "image/jpeg"
    provider: str
    time_ms: float


class ImageAnalyzeResponse(BaseModel):
    session_id: str
    lang: str
    reply_lang: str
    reply: str
    fr_reply: str = ""
    mime_type: str = "image/jpeg"
    timings_ms: dict[str, float] = Field(default_factory=dict)
    tokens_used: int = 0
    token_balance: int | None = None
