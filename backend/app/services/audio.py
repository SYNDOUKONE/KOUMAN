"""Services Audio pour KOUMA AI : TTS (synthèse vocale) et STT (reconnaissance vocale).

- TTS Dioula : facebook/mms-tts-dyu (VITS) avec contrôle de la vitesse via librosa.effects.time_stretch.
- STT Dioula : Dama12/whisper-tiny-dioula (Whisper) avec extraction audio à 16 kHz.
- Mode 'stub' pour tests automatisés et CI/CD sans GPU ni dépendances lourdes.
"""

from __future__ import annotations

import io
import logging
import math
import struct
import wave
from typing import TYPE_CHECKING, Protocol

logger = logging.getLogger("kouma")

if TYPE_CHECKING:
    from app.core.config import Settings


class AudioService(Protocol):
    def info(self) -> dict: ...

    async def text_to_speech(
        self, text: str, speaking_rate: float = 1.0
    ) -> tuple[bytes, float, int]:
        """Convertit du texte en audio WAV.

        Retourne: (wav_bytes, duration_seconds, sampling_rate)
        """
        ...

    async def speech_to_text(self, audio_bytes: bytes, filename: str = "audio.wav") -> str:
        """Convertit des données audio en texte transcrit."""
        ...


class StubAudioService:
    """Service audio factice pour tests rapides et développement local sans modèle."""

    def __init__(self, default_speaking_rate: float = 1.0) -> None:
        self.default_speaking_rate = default_speaking_rate

    def info(self) -> dict:
        return {
            "mode": "stub",
            "tts_model": "stub-mms-dyu",
            "stt_model": "stub-whisper-dyu",
        }

    async def text_to_speech(
        self, text: str, speaking_rate: float = 1.0
    ) -> tuple[bytes, float, int]:
        rate = speaking_rate or self.default_speaking_rate
        sampling_rate = 16000
        duration = max(0.5, min(5.0, len(text) * 0.05 / max(rate, 0.1)))
        num_samples = int(sampling_rate * duration)

        # Générer un bip sinusoïdal doux (440 Hz) au format WAV PCM 16-bit
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sampling_rate)
            # Signal doux
            frames = bytearray()
            for i in range(num_samples):
                val = int(1000 * math.sin(2 * math.pi * 440 * i / sampling_rate))
                frames.extend(struct.pack("<h", val))
            wav_file.writeframes(frames)

        return buf.getvalue(), round(duration, 2), sampling_rate

    async def speech_to_text(self, audio_bytes: bytes, filename: str = "audio.wav", lang: str = "dyu") -> str:
        if not audio_bytes:
            return ""
        # Réponse déterministe en stub
        return "I ni sɔgɔma, i ka kɛnɛ wa ?"

    def warmup(self) -> None:
        pass


class RealAudioService:
    """Service audio utilisant transformers (MMS-TTS / Spark-TTS Bambara et Whisper Tiny Dioula)."""

    def __init__(
        self,
        tts_model_id: str = "facebook/mms-tts-dyu",
        stt_model_id: str = "kalilouisangare/whisper-small-bambara-v2-kis",
        stt_base_id: str = "openai/whisper-small",
        stt_fr_model_id: str = "openai/whisper-base",
        device: str = "auto",
        default_speaking_rate: float = 1.0,
        tts_speaker: str = "Bourama",
        db=None,
    ) -> None:
        self.tts_model_id = tts_model_id
        self.tts_speaker = tts_speaker
        self.stt_model_id = stt_model_id
        self.stt_base_id = stt_base_id
        self.stt_fr_model_id = stt_fr_model_id
        self.default_speaking_rate = default_speaking_rate
        self.db = db

        import torch

        if device == "auto":
            self.device = (
                "mps"
                if torch.backends.mps.is_available()
                else ("cuda" if torch.cuda.is_available() else "cpu")
            )
        else:
            self.device = device

        self.tts_tokenizer = None
        self.tts_model = None
        self.tts_codec = None
        self.stt_model = None
        self.stt_feature_extractor = None
        self.stt_tokenizer = None
        self._stt_fr_model = None
        self._stt_fr_tokenizer = None
        self._stt_fr_feature_extractor = None
        self._stt_fr_forced_ids = None
        self._stt_device = "cpu"  # Whisper avec aten::isin plus stable sur CPU que MPS

    @property
    def is_spark_tts(self) -> bool:
        mid = (self.tts_model_id or "").lower()
        return "bambara-tts" in mid or "spark" in mid

    def info(self) -> dict:
        return {
            "mode": "real",
            "tts_model": self.tts_model_id,
            "tts_speaker": self.tts_speaker if self.is_spark_tts else None,
            "stt_model": self.stt_model_id,
            "stt_fr_model": self.stt_fr_model_id,
            "device": self.device,
        }

    def _ensure_tts(self) -> None:
        if self.tts_model is not None:
            return

        if self.is_spark_tts:
            import torch
            from huggingface_hub import snapshot_download
            from transformers import AutoModelForCausalLM, AutoTokenizer
            from maliba_ai.sparktts.models.audio_tokenizer import BiCodecTokenizer

            spark_dir = snapshot_download(
                "SparkAudio/Spark-TTS-0.5B",
                allow_patterns=["config.yaml", "BiCodec/*"],
            )

            self.tts_tokenizer = AutoTokenizer.from_pretrained(
                self.tts_model_id, use_fast=False
            )
            vocab = self.tts_tokenizer.get_vocab()
            self._end_semantic_id = vocab.get("<|end_semantic_token|>", 165157)

            # Sur Mac Intel avec GPU AMD, la génération autoregressive token par token sur MPS
            # subit une latence PCIe élevée (~5.6 tok/s vs ~11.1 tok/s sur CPU 8 threads).
            self.tts_device = "cpu"
            import torch
            torch.set_num_threads(8)

            # Toujours utiliser float32 pour Qwen2 TTS (float16 produit un underflow '!' sur MPS)
            compute_dtype = torch.float32
            self.tts_model = AutoModelForCausalLM.from_pretrained(
                self.tts_model_id,
                torch_dtype=compute_dtype,
            ).to(self.tts_device)
            self.tts_model.eval()

            self.tts_codec = BiCodecTokenizer(
                model_dir=spark_dir, device=self.tts_device, load_wav2vec2=False
            )

            # Résoudre le nom humain du speaker en token SPEAKER_X
            try:
                from maliba_ai.config.speakers import Speakers
                speaker_obj = getattr(Speakers, self.tts_speaker, None)
                self._speaker_token = speaker_obj.id if speaker_obj else "SPEAKER_1"
            except Exception:
                self._speaker_token = "SPEAKER_1"
        else:
            import platform
            from transformers import AutoTokenizer, VitsModel

            # Sur la machine x86 actuelle, la synthèse non autorégressive VITS est
            # plus rapide et plus stable sur CPU que sur le backend MPS AMD.
            self.tts_device = (
                "cpu" if self.device == "mps" and platform.machine() == "x86_64" else self.device
            )
            if self.tts_device == "cpu":
                import torch
                torch.set_num_threads(8)
            self.tts_tokenizer = AutoTokenizer.from_pretrained(self.tts_model_id)
            self.tts_model = VitsModel.from_pretrained(self.tts_model_id).to(self.tts_device)
            self.tts_model.eval()

    def _ensure_stt(self) -> None:
        if self.stt_model is not None:
            return
        from transformers import (
            AutoFeatureExtractor,
            AutoTokenizer,
            WhisperForConditionalGeneration,
        )

        token = None
        try:
            from huggingface_hub import HfFolder
            token = HfFolder.get_token()
        except Exception:
            pass

        # Feature extractor : modèle spécifique ou fallback base
        try:
            self.stt_feature_extractor = AutoFeatureExtractor.from_pretrained(
                self.stt_model_id, token=token
            )
        except Exception:
            self.stt_feature_extractor = AutoFeatureExtractor.from_pretrained(
                self.stt_base_id, token=token
            )

        # Tokenizer : modèle spécifique ou fallback base
        try:
            self.stt_tokenizer = AutoTokenizer.from_pretrained(
                self.stt_model_id, token=token
            )
        except Exception:
            try:
                self.stt_tokenizer = AutoTokenizer.from_pretrained(
                    self.stt_base_id, language="bm", task="transcribe", token=token
                )
            except Exception:
                self.stt_tokenizer = AutoTokenizer.from_pretrained(
                    self.stt_base_id, task="transcribe", token=token
                )

        self.stt_model = WhisperForConditionalGeneration.from_pretrained(
            self.stt_model_id, token=token
        ).to(self._stt_device)
        self.stt_model.eval()

        # MALIBA-AI/bambara-asr-v3 est un modèle monolingue Bambara sans token de langue.
        # Son préfixe attendu est uniquement <|transcribe|> (50360) et <|notimestamps|> (50364).
        # Ne JAMAIS forcer de token de langue (ni <|en|>, ni <|ar|>), sinon le décodeur dévie ou boucle !
        transcribe_token = self.stt_tokenizer.convert_tokens_to_ids("<|transcribe|>")
        notimestamps_token = self.stt_tokenizer.convert_tokens_to_ids("<|notimestamps|>")
        self._stt_dyu_forced_ids = [
            [1, transcribe_token],
            [2, notimestamps_token],
        ]

        # Interdire strictement les tokens de traduction vers l'anglais
        suppress = list(getattr(self.stt_model.generation_config, "suppress_tokens", None) or [])
        translate_token = self.stt_tokenizer.convert_tokens_to_ids("<|translate|>")
        en_token = self.stt_tokenizer.convert_tokens_to_ids("<|en|>")
        for tok_id in (translate_token, en_token):
            if tok_id is not None and tok_id not in suppress:
                suppress.append(tok_id)
        self._stt_dyu_suppress_tokens = suppress

    def _ensure_stt_fr(self) -> None:
        """Charge le modèle Whisper haute précision pour le français (ex. whisper-base)."""
        if getattr(self, "_stt_fr_model", None) is not None:
            return
        from transformers import (
            AutoFeatureExtractor,
            AutoTokenizer,
            WhisperForConditionalGeneration,
        )

        fr_id = getattr(self, "stt_fr_model_id", "openai/whisper-base") or "openai/whisper-base"
        self._stt_fr_feature_extractor = AutoFeatureExtractor.from_pretrained(fr_id)
        self._stt_fr_tokenizer = AutoTokenizer.from_pretrained(
            fr_id, language="french", task="transcribe"
        )
        self._stt_fr_forced_ids = self._stt_fr_tokenizer.get_decoder_prompt_ids(
            language="french", task="transcribe"
        )
        self._stt_fr_model = WhisperForConditionalGeneration.from_pretrained(fr_id).to(
            self._stt_device
        )
        self._stt_fr_model.eval()

    def warmup(self) -> None:
        """Précharge les modèles audio (TTS et STT) en mémoire pour éviter le gel de la 1ère requête."""
        import logging
        import numpy as np
        logger = logging.getLogger("kouma")
        dummy_audio = np.zeros(16000, dtype=np.float32)
        try:
            logger.info("Warmup STT (Bambara/Dioula)...")
            self._ensure_stt()
            if self.stt_feature_extractor:
                self.stt_feature_extractor(dummy_audio, sampling_rate=16000, return_tensors="pt")
        except Exception as e:
            logger.warning("Warmup STT dyu non initialisé: %s", e)
        try:
            logger.info("Warmup STT (Français)...")
            self._ensure_stt_fr()
            if self._stt_fr_feature_extractor:
                self._stt_fr_feature_extractor(dummy_audio, sampling_rate=16000, return_tensors="pt")
        except Exception as e:
            logger.warning("Warmup STT fr non initialisé: %s", e)
        try:
            logger.info("Warmup TTS...")
            self._ensure_tts()
        except Exception as e:
            logger.warning("Warmup TTS non initialisé: %s", e)

    async def text_to_speech(
        self, text: str, speaking_rate: float = 1.0, fast_mode: bool = False
    ) -> tuple[bytes, float, int]:
        import asyncio
        import hashlib

        rate = speaking_rate or self.default_speaking_rate
        cache_key = hashlib.sha256(
            f"{self.tts_model_id}:{self.tts_speaker}:{rate:.2f}:{int(fast_mode)}:{text.strip().lower()}".encode("utf-8")
        ).hexdigest()

        if self.db is not None:
            cached = self.db.get_tts_cache(cache_key)
            if cached is not None:
                logger.info("TTS cache HIT (%s chars)", len(text))
                return cached

        def _generate():
            import re
            import librosa
            import scipy.io.wavfile as wavfile
            import torch

            self._ensure_tts()

            if self.is_spark_tts:
                try:
                    from maliba_ai.utils.utils import normalize_text
                    norm_text = normalize_text(text)
                except Exception:
                    norm_text = text

                speaker_token = getattr(self, "_speaker_token", None) or "SPEAKER_1"
                formatted = f"{speaker_token}: {norm_text}"
                prompt = (
                    f"<|task_tts|><|start_content|>{formatted}<|end_content|><|start_global_token|>"
                )
                tts_device = getattr(self, "tts_device", self.device)
                inputs = self.tts_tokenizer([prompt], return_tensors="pt").to(tts_device)

                word_count = len(norm_text.split())
                if fast_mode:
                    # Le plafond de 220 tronquait les réponses Live de plusieurs phrases.
                    # On garde un budget proportionnel au texte, sans borner la parole à une phrase.
                    dyn_max_tokens = max(100, min(640, word_count * 20 + 80))
                else:
                    dyn_max_tokens = max(120, min(640, word_count * 20 + 80))

                eos_ids = list(
                    {
                        self.tts_tokenizer.eos_token_id,
                        151645,
                        151643,
                        getattr(self, "_end_semantic_id", None) or 165157,
                    }
                    - {None}
                )

                gen_kwargs = {
                    "max_new_tokens": dyn_max_tokens,
                    "do_sample": True,
                    "temperature": 0.8,
                    "top_k": 50,
                    "top_p": 0.9,
                    "eos_token_id": eos_ids if len(eos_ids) > 1 else eos_ids[0],
                    "pad_token_id": self.tts_tokenizer.pad_token_id,
                    "use_cache": True,
                }

                torch.set_num_threads(8)
                with torch.inference_mode():
                    generated_ids = self.tts_model.generate(**inputs, **gen_kwargs)
                    trimmed = generated_ids[:, inputs.input_ids.shape[1] :]
                    predicted_text = self.tts_tokenizer.batch_decode(
                        trimmed, skip_special_tokens=False
                    )[0]

                semantic_re = re.compile(r"<\|bicodec_semantic_(\d+)\|>")
                global_re = re.compile(r"<\|bicodec_global_(\d+)\|>")
                semantic_ids = [int(t) for t in semantic_re.findall(predicted_text)]
                global_ids = [int(t) for t in global_re.findall(predicted_text)]

                waveform = self.tts_codec.wav_from_token_ids(global_ids, semantic_ids)
                sampling_rate = 16000
            else:
                tts_device = getattr(self, "tts_device", self.device)
                inputs = self.tts_tokenizer(text.lower(), return_tensors="pt").to(tts_device)
                torch.manual_seed(42)
                with torch.inference_mode():
                    waveform = self.tts_model(**inputs).waveform[0].cpu().numpy()
                sampling_rate = self.tts_model.config.sampling_rate

            if rate != 1.0 and len(waveform) > 0:
                waveform = librosa.effects.time_stretch(waveform, rate=rate)

            buf = io.BytesIO()
            wavfile.write(buf, sampling_rate, waveform)
            duration = float(len(waveform) / sampling_rate) if sampling_rate else 0.0
            wav_bytes = buf.getvalue()
            if self.db is not None and wav_bytes:
                try:
                    self.db.set_tts_cache(cache_key, text, wav_bytes, round(duration, 2), sampling_rate)
                except Exception:
                    pass
            return wav_bytes, round(duration, 2), sampling_rate

        return await asyncio.to_thread(_generate)

    async def speech_to_text(
        self, audio_bytes: bytes, filename: str = "audio.wav", lang: str = "dyu", fast_mode: bool = False
    ) -> str:
        import asyncio

        def _transcribe():
            import subprocess
            import librosa
            import numpy as np
            import torch

            # --- Validation de base de la taille audio ---
            if not audio_bytes or len(audio_bytes) < 300:
                logger.warning("Audio reçu trop court ou vide (%s octets)", len(audio_bytes) if audio_bytes else 0)
                return ""

            # --- Conversion universelle vers WAV 16kHz mono via ffmpeg (fichier temporaire seekable) ---
            raw_bytes = None
            tmp_in_path = None
            try:
                import os, tempfile
                ext = os.path.splitext(filename)[1].lower() if filename else ""
                if not ext or len(ext) > 5:
                    ext = ".webm"

                with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp_in:
                    tmp_in.write(audio_bytes)
                    tmp_in_path = tmp_in.name

                cmd = [
                    "ffmpeg", "-y", "-i", tmp_in_path,
                    "-f", "wav", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", "pipe:1",
                ]
                proc = subprocess.run(
                    cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=12
                )
                if proc.returncode == 0 and len(proc.stdout) > 44:
                    raw_bytes = proc.stdout
                else:
                    err_msg = proc.stderr.decode("utf-8", errors="ignore")[-400:] if proc.stderr else ""
                    logger.warning("ffmpeg n'a pas pu décoder l'audio (code %s): %s", proc.returncode, err_msg)
            except Exception as e:
                logger.warning("Erreur subprocess ffmpeg: %s", e)
            finally:
                if tmp_in_path and os.path.exists(tmp_in_path):
                    try:
                        os.remove(tmp_in_path)
                    except Exception:
                        pass

            if not raw_bytes:
                return ""

            # --- Lecture WAV ultra-rapide et propre via soundfile / scipy ---
            audio = None
            try:
                import soundfile as sf
                audio, sr = sf.read(io.BytesIO(raw_bytes), dtype="float32")
                if audio.ndim > 1:
                    audio = audio.mean(axis=1)
            except Exception:
                try:
                    import scipy.io.wavfile as wavfile
                    sr, audio = wavfile.read(io.BytesIO(raw_bytes))
                    if audio.ndim > 1:
                        audio = audio.mean(axis=1)
                    if audio.dtype == np.int16:
                        audio = audio.astype(np.float32) / 32768.0
                    elif audio.dtype == np.int32:
                        audio = audio.astype(np.float32) / 2147483648.0
                    elif audio.dtype != np.float32:
                        audio = audio.astype(np.float32)
                except Exception as e:
                    logger.warning("Erreur décodage WAV mémoire: %s", e)
                    return ""

            if audio is None or len(audio) == 0:
                return ""

            # --- Trim silence doux vectorisé ultra-rapide (< 1ms vs 2900ms avec librosa.effects.trim) ---
            if len(audio) == 0:
                return ""
            peak = float(np.max(np.abs(audio)))
            # Ne pas amplifier un silence numérique pur, mais accepter les micros à faible gain
            if peak < 0.0002:
                logger.info("Audio ignoré : niveau sonore trop faible (peak=%.6f, len=%s)", peak, len(audio))
                return ""
            if peak > 0:
                # Seuil à -35 dB : 10^(-35/20) ~ 0.01778
                threshold = peak * 0.01778
                above = np.where(np.abs(audio) > threshold)[0]
                if len(above) > 0:
                    pad_len = int(16000 * 0.1)  # 100ms de marge de sécurité phonétique
                    start_idx = max(0, above[0] - pad_len)
                    end_idx = min(len(audio), above[-1] + 1 + pad_len)
                    audio = audio[start_idx:end_idx]
                audio = audio / peak * 0.95

            # --- Sélection du modèle et du feature extractor selon la langue ---
            suppress_tokens = None
            if lang == "fr":
                self._ensure_stt_fr()
                stt_model = self._stt_fr_model
                stt_tokenizer = self._stt_fr_tokenizer
                stt_fe = self._stt_fr_feature_extractor
                forced_ids = self._stt_fr_forced_ids
            else:
                self._ensure_stt()
                stt_model = self.stt_model
                stt_tokenizer = self.stt_tokenizer
                stt_fe = self.stt_feature_extractor
                # Forcer Bambara/Dioula : empêche formellement Whisper de dévier en anglais
                forced_ids = getattr(self, "_stt_dyu_forced_ids", None)
                suppress_tokens = getattr(self, "_stt_dyu_suppress_tokens", None)

            inputs = stt_fe(
                audio, sampling_rate=16000, return_tensors="pt"
            ).to(self._stt_device)

            # --- Transcription selon la langue ----------------------------
            torch.set_num_threads(12)
            with torch.inference_mode():
                gen_kwargs = {
                    "num_beams": 1,
                    "max_new_tokens": 48 if fast_mode else 64,
                    "no_repeat_ngram_size": 3,
                    "repetition_penalty": 1.2,
                    "use_cache": True,
                }
                if forced_ids is not None:
                    gen_kwargs["forced_decoder_ids"] = forced_ids
                if suppress_tokens is not None:
                    gen_kwargs["suppress_tokens"] = suppress_tokens
                predicted_ids = stt_model.generate(
                    inputs["input_features"],
                    **gen_kwargs,
                )
            text = stt_tokenizer.batch_decode(
                predicted_ids, skip_special_tokens=True
            )[0].strip()

            logger.info("STT raw decoded (lang=%s, peak=%.4f, dur=%.2fs): %r", lang, peak, len(audio) / 16000.0, text)

            # Whisper peut renvoyer des points de suspension sur un bruit ou un silence.
            if not any(char.isalnum() for char in text):
                return ""

            return text

        return await asyncio.to_thread(_transcribe)


def build_audio_service(settings: Settings, db=None) -> AudioService:
    if settings.audio_backend == "real":
        return RealAudioService(
            tts_model_id=settings.tts_model_id,
            tts_speaker=getattr(settings, "tts_speaker", "Bourama"),
            stt_model_id=settings.stt_model_id,
            stt_base_id=settings.stt_base_id,
            stt_fr_model_id=getattr(settings, "stt_fr_model_id", "openai/whisper-base"),
            device=settings.device,
            default_speaking_rate=settings.tts_default_speaking_rate,
            db=db,
        )
    return StubAudioService(default_speaking_rate=settings.tts_default_speaking_rate)
