"""Traducteurs interchangeables.

- StubTranslator : aucun modèle, pour les tests et la CI.
- NllbLoraTranslator : NLLB-200 + un adaptateur LoRA par sens (optionnel).

Les imports lourds (torch, transformers, peft) sont faits DANS la classe NLLB,
pour que l'API démarre et que les tests tournent sans eux.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from abc import ABC, abstractmethod
from pathlib import Path

from app.core.config import ROOT_DIR, Settings
from app.core.languages import to_nllb

log = logging.getLogger("kouma")


# --------------------------------------------------------------------------- #
# Expressions figées & Salutations (Niveau 1 : Fast-path haute précision)     #
# --------------------------------------------------------------------------- #
class IdiomMatcher:
    """Glossaire d'expressions figées et salutations (Level 1 fast-path).

    Garantit une traduction 100% fidèle et instantanée des salutations courantes
    (Bonjour, Bonsoir, Merci, Comment vas-tu...) et résout les contresens de NLLB
    (ex: 'Aw ni sɔgɔma' traduit mot-à-mot en 'Vous et le matin', ou 'bonjour' en 'Bonya').
    """

    def __init__(self, idioms_path: Path | None = None) -> None:
        self.fr_to_dyu: dict[str, str] = {
            "bonjour": "Aw ni sɔgɔma",
            "salut": "Aw ni sɔgɔma",
            "bonjour comment vas-tu": "Aw ni sɔgɔma, i ka kɛnɛ wa ?",
            "bonjour comment vas tu": "Aw ni sɔgɔma, i ka kɛnɛ wa ?",
            "bonjour comment allez-vous": "Aw ni sɔgɔma, aw ka kɛnɛ wa ?",
            "bonjour comment allez vous": "Aw ni sɔgɔma, aw ka kɛnɛ wa ?",
            "bonjour comment vas-tu aujourd'hui": "Aw ni sɔgɔma, i ka kɛnɛ wa bi ?",
            "bonjour comment vas tu aujourd'hui": "Aw ni sɔgɔma, i ka kɛnɛ wa bi ?",
            "comment vas-tu": "I ka kɛnɛ wa ?",
            "comment vas tu": "I ka kɛnɛ wa ?",
            "comment allez-vous": "Aw ka kɛnɛ wa ?",
            "comment allez vous": "Aw ka kɛnɛ wa ?",
            "bonsoir": "Aw ni wula",
            "bonne nuit": "Aw ni su",
            "merci": "I ni cɛ",
            "merci beaucoup": "I ni cɛ kosɛbɛ",
            "merci bien": "I ni cɛ kosɛbɛ",
            "au revoir": "An bɛ bɛn kɔfɛ",
            "à demain": "An bɛ bɛn sini",
            "a demain": "An bɛ bɛn sini",
            "à plus tard": "An bɛ bɛn kɔfɛ",
            "a plus tard": "An bɛ bɛn kɔfɛ",
            "bienvenue": "I bisimila",
            "comment t'appelles-tu": "I tɔgɔ bi di ?",
            "comment tu t'appelles": "I tɔgɔ bi di ?",
            "comment vous appelez-vous": "Aw tɔgɔ bi di ?",
            "je vais au marché": "N bɛ taa sugu la",
            "donne-moi de l'eau": "Jii di n ma",
            "donne-moi de l'eau s'il te plaît": "Jii di n ma dusu",
            "donne moi de l'eau s'il te plait": "Jii di n ma dusu",
            "je comprends la langue dioula": "Ne bɛ dioula kan mɛn",
            "l'enfant dort": "Denmisɛn bɛ sunɔgɔ",
            "le travail est difficile mais il est bon": "Baara ka gɛlɛn nka a ka ɲi",
            "j'apprends le dioula": "N bɛ dioula kan kalan",
            "combien ça coûte": "Jɔn bi di ?",
            "combien ca coute": "Jɔn bi di ?",
            "ça va": "Ka kɛnɛ",
            "ça va bien": "Ka kɛnɛ kosɛbɛ",
            "ca va bien": "Ka kɛnɛ kosɛbɛ",
            "je vais bien": "N ka kɛnɛ",
            "de rien": "A tɛ foyi ye",
            "excuse-moi": "Yafa n ma",
            "excusez-moi": "Aw yafa n ma",
            "pardon": "Yafa n ma",
            "je ne comprends pas": "N ma a faamu",
            "répète s'il te plaît": "A fɔ tugun dusu",
            "oui": "Ɔwɔ",
            "non": "Ayi",
            "d'accord": "A ka ɲi",
            "bonne journée": "Tile bɛɛ ka ɲi",
            "bon appétit": "I ka dumuni ka di",
            "où vas-tu": "I bɛ taa min ?",
            "j'ai faim": "Kɔngɔ bɛ n na",
            "j'ai soif": "Minnɔgɔ bɛ n na",
            "je suis fatigué": "N sɛgɛnna",
        }
        self.dyu_to_fr: dict[str, str] = {
            "aw ni sɔgɔma": "Bonjour.",
            "aw ni sogoma": "Bonjour.",
            "i ni sɔgɔma": "Bonjour.",
            "i ni sogoma": "Bonjour.",
            "aw ni tile": "Bonjour.",
            "i ni tile": "Bonjour.",
            "aw ni wula": "Bonsoir.",
            "i ni wula": "Bonsoir.",
            "aw ni su": "Bonne nuit.",
            "i ni su": "Bonne nuit.",
            "i ka kɛnɛ wa": "Comment vas-tu ?",
            "i ka kene wa": "Comment vas-tu ?",
            "i ka kɛnɛ": "Comment vas-tu ?",
            "i ka kene": "Comment vas-tu ?",
            "aw ka kɛnɛ wa": "Comment allez-vous ?",
            "aw ka kene wa": "Comment allez-vous ?",
            "aw ka kɛnɛ": "Comment allez-vous ?",
            "aw ka kene": "Comment allez-vous ?",
            "aw ni sɔgɔma, i ka kɛnɛ wa": "Bonjour, comment vas-tu ?",
            "aw ni sɔgɔma i ka kɛnɛ wa": "Bonjour, comment vas-tu ?",
            "aw ni sɔgɔma, aw ka kɛnɛ wa": "Bonjour, comment allez-vous ?",
            "aw ni sɔgɔma aw ka kɛnɛ wa": "Bonjour, comment allez-vous ?",
            "i ni sɔgɔma, i ka kɛnɛ wa": "Bonjour, comment vas-tu ?",
            "i ni sɔgɔma i ka kɛnɛ wa": "Bonjour, comment vas-tu ?",
            "aw ni sogoma, i ka kene wa": "Bonjour, comment vas-tu ?",
            "aw ni sogoma, aw ka kene wa": "Bonjour, comment allez-vous ?",
            "i ni cɛ": "Merci.",
            "i ni ce": "Merci.",
            "aw ni cɛ": "Merci.",
            "aw ni ce": "Merci.",
            "i ni cɛ kosɛbɛ": "Merci beaucoup.",
            "i ni ce kosebe": "Merci beaucoup.",
            "aw ni cɛ kosɛbɛ": "Merci beaucoup.",
            "aw ni ce kosebe": "Merci beaucoup.",
            "an bɛ bɛn sini": "À demain.",
            "an be ben sini": "À demain.",
            "an bɛ ben sini": "À demain.",
            "an bɛ bɛn kɔfɛ": "Au revoir.",
            "an be ben kofe": "Au revoir.",
            "k'an bɛn": "Au revoir.",
            "k'an ben": "Au revoir.",
            "i bisimila": "Bienvenue.",
            "aw bisimila": "Bienvenue.",
            "i tɔgɔ bi di": "Comment t'appelles-tu ?",
            "i togo bi di": "Comment t'appelles-tu ?",
            "aw tɔgɔ bi di": "Comment vous appelez-vous ?",
            "aw togo bi di": "Comment vous appelez-vous ?",
            "n bɛ taa sugu la": "Je vais au marché.",
            "n be taa sugu la": "Je vais au marché.",
            "jii di n ma": "Donne-moi de l'eau s'il te plaît.",
            "jii di n ma dusu": "Donne-moi de l'eau s'il te plaît.",
            "ne bɛ dioula kan mɛn": "Je comprends la langue dioula.",
            "ne be dioula kan men": "Je comprends la langue dioula.",
            "denmisɛn bɛ sunɔgɔ": "L'enfant dort.",
            "denmisen be sunogo": "L'enfant dort.",
            "baara ka gɛlɛn nka a ka ɲi": "Le travail est difficile mais il est bon.",
            "baara ka gelen nka a ka gni": "Le travail est difficile mais il est bon.",
            "n ka kɛnɛ": "Je vais bien.",
            "n ka kene": "Je vais bien.",
            "a ka kɛnɛ": "Il/elle va bien.",
            "bɛɛ ka kɛnɛ": "Tout le monde va bien.",
            "n ma a faamu": "Je n'ai pas compris.",
            "n ma faamu": "Je n'ai pas compris.",
            "a fɔ tugun": "Répète s'il te plaît.",
            "yafa n ma": "Excuse-moi / Pardon.",
            "aw yafa n ma": "Excusez-moi.",
            "a tɛ foyi ye": "De rien / Ce n'est rien.",
            "barika": "Merci.",
            "aw barika": "Merci beaucoup.",
            "ɔwɔ": "Oui.",
            "ayi": "Non.",
            "a ka ɲi": "C'est bien / D'accord.",
            "a ma ɲi": "Ce n'est pas bien.",
            "i bɛ taa min": "Où vas-tu ?",
            "i bi taa min": "Où vas-tu ?",
            "i bɛ taga min": "Où vas-tu ?",
            "i bi taga min": "Où vas-tu ?",
            "aw bɛ taa min": "Où allez-vous ?",
            "aw bi taa min": "Où allez-vous ?",
            "aw bɛ taga min": "Où allez-vous ?",
            "n bɛ taa": "Je m'en vais / Je pars.",
            "n bi taa": "Je m'en vais / Je pars.",
            "n bɛ taga": "Je m'en vais / Je pars.",
            "n bi taga": "Je m'en vais / Je pars.",
            "a bi na": "Il/elle vient.",
            "a bɛ na": "Il/elle vient.",
            "a ti na": "Il/elle ne vient pas.",
            "a tɛ na": "Il/elle ne vient pas.",
            "a bina na": "Il/elle viendra.",
            "a bɛna na": "Il/elle viendra.",
            "a tina na": "Il/elle ne viendra pas.",
            "a tɛna na": "Il/elle ne viendra pas.",
            "a tagara": "Il/elle est parti(e).",
            "a taara": "Il/elle est parti(e).",
            "a ma taga": "Il/elle n'est pas parti(e).",
            "a ma taa": "Il/elle n'est pas parti(e).",
            "a bi yen": "Il/elle est là.",
            "a be yen": "Il/elle est là.",
            "a bɛ yen": "Il/elle est là.",
            "a ti yen": "Il/elle n'est pas là.",
            "a te yen": "Il/elle n'est pas là.",
            "a tɛ yen": "Il/elle n'est pas là.",
            "u bi yen wa": "Sont-ils présents ?",
            "u bɛ yen wa": "Sont-ils présents ?",
            "cogo di": "Comment ? / De quelle manière ?",
            "a ko di": "Qu'a-t-il dit ?",
            "mun lo": "Qu'est-ce que c'est ?",
            "mun do": "Qu'est-ce que c'est ?",
            "mun le": "Qu'est-ce que c'est ?",
            "jɔn lo": "Qui est-ce ?",
            "jɔn do": "Qui est-ce ?",
            "foyi ma kɛ": "Rien ne s'est passé.",
            "fosi ma kɛ": "Rien ne s'est passé.",
            "a ma foyi fɔ": "Il/elle n'a rien dit.",
            "a ma fosi fɔ": "Il/elle n'a rien dit.",
            "foyi tɛ": "Il n'y a rien.",
            "fosi tɛ": "Il n'y a rien.",
            "n ma a lɔn": "Je ne sais pas.",
            "n ma lɔn": "Je ne sais pas.",
            "n ma a dɔn": "Je ne sais pas.",
            "n ma dɔn": "Je ne sais pas.",
            "n b'a lɔn": "Je le sais.",
            "n b'a dɔn": "Je le sais.",
            "n b'a fɛ": "Je le veux / J'en veux.",
            "n bɛ a fɛ": "Je le veux / J'en veux.",
            "n t'a fɛ": "Je n'en veux pas.",
            "n tɛ a fɛ": "Je n'en veux pas.",
            "i tɔgɔ bɛ di": "Comment t'appelles-tu ?",
            "joli lo": "Combien ça coûte ?",
            "joli do": "Combien ça coûte ?",
            "joli bi di": "Combien ça coûte ?",
            "joli bɛ di": "Combien ça coûte ?",
            "nasɔrɔ": "Peut-être.",
            "sɔbɛkɔrɔ": "Très bien.",
            "kɔngɔ bɛ n na": "J'ai faim.",
            "minnɔgɔ bɛ n na": "J'ai soif.",
            "n sɛgɛnna": "Je suis fatigué.",
        }
        if idioms_path and Path(idioms_path).exists():
            try:
                data = json.loads(Path(idioms_path).read_text(encoding="utf-8"))
                for item in data:
                    fr = self._normalize(item.get("francais", ""))
                    dyu = item.get("dioula", "").strip()
                    if fr and dyu:
                        if fr not in self.fr_to_dyu:
                            self.fr_to_dyu[fr] = dyu
                        self.dyu_to_fr[self._normalize(dyu)] = item.get("francais", "").strip()
            except Exception as e:
                log.warning("erreur_chargement_idiomes", extra={"fields": {"err": str(e)}})

        # Indexer aussi les variantes sans diacritiques (ɛ->e, ɔ->o, ɲ->ny) pour le match rapide
        for table in (self.fr_to_dyu, self.dyu_to_fr):
            for k, v in list(table.items()):
                fk = self._fold_diacritics(k)
                if fk not in table:
                    table[fk] = v

    @staticmethod
    def _normalize(text: str) -> str:
        s = text.strip().lower().replace("’", "'").replace("‘", "'")
        s = re.sub(r"[.!?,;:…\s]+$", "", s)
        s = re.sub(r"^[¡¿\s]+", "", s)
        return " ".join(s.split())

    @staticmethod
    def _fold_diacritics(text: str) -> str:
        return (
            text.replace("ɛ", "e")
            .replace("ɔ", "o")
            .replace("ɲ", "ny")
            .replace("ŋ", "ng")
            .replace("é", "e")
            .replace("è", "e")
            .replace("ê", "e")
            .replace("à", "a")
            .replace("ç", "c")
            .replace("î", "i")
            .replace("ô", "o")
            .replace("ù", "u")
        )

    def match(self, text: str, src: str, tgt: str) -> str | None:
        norm = self._normalize(text)
        folded = self._fold_diacritics(norm)
        if src == "fr" and tgt in ("dyu", "bam"):
            return self.fr_to_dyu.get(norm) or self.fr_to_dyu.get(folded)
        if src in ("dyu", "bam") and tgt == "fr":
            return self.dyu_to_fr.get(norm) or self.dyu_to_fr.get(folded)
        return None


class Translator(ABC):
    name: str = "abstract"

    @abstractmethod
    def translate(self, text: str, src: str, tgt: str) -> str:
        """src/tgt : codes API ('fr', 'dyu', 'bam')."""

    def translate_batch(self, texts: list[str], src: str, tgt: str) -> list[str]:
        return [self.translate(t, src, tgt) for t in texts]

    def info(self) -> dict:
        return {"name": self.name}


class StubTranslator(Translator):
    name = "stub"

    def translate(self, text: str, src: str, tgt: str) -> str:
        return f"[stub {src}→{tgt}] {text}"


# --------------------------------------------------------------------------- #
# Post-traitement par règles (versionné, désactivable)                        #
# --------------------------------------------------------------------------- #
class PostProcessor:
    """Règles de correction de sortie, lues dans un fichier JSON.

    Format : {"version": "...", "rules": [{"pair": "fr-dyu", "pattern": "...",
    "replacement": "...", "reason": "...", "enabled": true}]}
    """

    def __init__(self, path: Path | None) -> None:
        self.version = "aucune"
        self.rules: list[tuple[str, re.Pattern, str]] = []
        if path and Path(path).exists():
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            self.version = str(data.get("version", "?"))
            for rule in data.get("rules", []):
                if rule.get("enabled", True):
                    self.rules.append(
                        (rule["pair"], re.compile(rule["pattern"]), rule["replacement"])
                    )

    def apply(self, text: str, src: str, tgt: str) -> str:
        pair = f"{src}-{tgt}"
        for rule_pair, pattern, replacement in self.rules:
            if rule_pair == pair:
                text = pattern.sub(replacement, text)
        return text


def _fingerprint(adapter_path: str) -> str:
    """Empreinte courte du fichier de poids, pour savoir quelle version tourne."""
    weights = Path(adapter_path) / "adapter_model.safetensors"
    if not weights.exists():
        return "introuvable"
    digest = hashlib.sha256()
    with weights.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()[:12]


class NllbLoraTranslator(Translator):
    name = "nllb-lora"

    def __init__(self, settings: Settings, db=None) -> None:
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        self.settings = settings
        self.db = db
        self._torch = torch
        self.device = self._pick_device(settings.device)
        dtype = torch.float16 if self.device == "cuda" else torch.float32

        log.info("chargement_nllb", extra={"fields": {"device": self.device}})
        rev = {"revision": settings.nllb_revision} if settings.nllb_revision else {}
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(settings.nllb_base_model, **rev)
        except Exception:
            # Fallback vers le tokenizer standard NLLB-200 si le dépôt du modèle fine-tuné
            # n'a pas de sentencepiece.bpe.model ou présente une incompatibilité de fast tokenizer.
            self.tokenizer = AutoTokenizer.from_pretrained("facebook/nllb-200-1.3B")
        # transformers >= 4.56 attend `dtype`, les versions plus anciennes `torch_dtype`.
        import transformers

        major, minor = (int(x) for x in transformers.__version__.split(".")[:2])
        dtype_kw = "dtype" if (major, minor) >= (4, 56) else "torch_dtype"
        base = AutoModelForSeq2SeqLM.from_pretrained(
            settings.nllb_base_model, **rev, **{dtype_kw: dtype}
        )

        # Adaptateurs : un nom par dossier distinct (un dossier partagé = chargé une fois).
        self.adapters: dict[str, str] = {}  # sens "fr-dyu" -> nom d'adaptateur
        self.fingerprints: dict[str, str] = {}
        paths = {"fr-dyu": settings.adapter_fra_dyu, "dyu-fr": settings.adapter_dyu_fra}
        model = base
        loaded: dict[str, str] = {}  # chemin -> nom
        for direction, path in paths.items():
            if not path:
                continue
            if path not in loaded:
                from peft import PeftModel

                adapter_name = f"a{len(loaded)}"
                if not loaded:
                    model = PeftModel.from_pretrained(base, path, adapter_name=adapter_name)
                else:
                    model.load_adapter(path, adapter_name=adapter_name)
                loaded[path] = adapter_name
                self.fingerprints[adapter_name] = _fingerprint(path)
            self.adapters[direction] = loaded[path]

        self.model = model.to(self.device).eval()
        # Le generation_config du modèle fusionné fixe max_length (200, puis 64 en 5c36e48).
        # L'API passe toujours max_new_tokens : transformers avertirait à CHAQUE traduction
        # que les deux sont réglés. On remet max_length à sa valeur par défaut :
        # c'est max_new_tokens (KOUMA_MAX_NEW_TOKENS) qui borne la sortie.
        from transformers import GenerationConfig

        gen_config = getattr(self.model, "generation_config", None)
        if gen_config is not None:
            gen_config.max_length = GenerationConfig().max_length
        if not self.adapters:
            log.info(
                "modele_sans_adaptateur",
                extra={
                    "fields": {
                        "model": settings.nllb_base_model,
                        "revision": settings.nllb_revision or "non figée",
                    }
                },
            )
        self.postprocessor = PostProcessor(settings.postprocess_rules_path)
        idioms_file = ROOT_DIR.parent / "data" / "custom_idioms.json"
        self.idiom_matcher = IdiomMatcher(idioms_file if idioms_file.exists() else None)
        orange_idioms = ROOT_DIR.parent / "data" / "orange_idioms.json"
        if orange_idioms.exists():
            try:
                data = json.loads(orange_idioms.read_text(encoding="utf-8"))
                for item in data:
                    fr = self.idiom_matcher._normalize(item.get("francais", ""))
                    dyu = item.get("dioula", "").strip()
                    if fr and dyu:
                        self.idiom_matcher.fr_to_dyu.setdefault(fr, dyu)
                        self.idiom_matcher.dyu_to_fr.setdefault(
                            self.idiom_matcher._normalize(dyu), item.get("francais", "").strip()
                        )
            except Exception:
                pass

    @staticmethod
    def _pick_device(wanted: str) -> str:
        import torch
        import platform

        if wanted != "auto":
            return wanted
        if torch.cuda.is_available():
            return "cuda"
        if torch.backends.mps.is_available():
            # Sur Mac Intel avec GPU AMD, MPS ajoute une latence de transfert à
            # chaque token généré. Le CPU multithread est plus rapide pour NLLB
            # sur cette machine (comme pour Spark-TTS dans audio.py).
            if platform.machine().lower() in {"x86_64", "amd64"}:
                torch.set_num_threads(12)
                return "cpu"
            return "mps"
        return "cpu"

    def translate(self, text: str, src: str, tgt: str, num_beams: int | None = None) -> str:
        return self.translate_batch([text], src, tgt, num_beams=num_beams)[0]

    def translate_batch(
        self, texts: list[str], src: str, tgt: str, num_beams: int | None = None
    ) -> list[str]:
        effective_beams = num_beams if num_beams is not None else self.settings.num_beams
        results: list[str | None] = [None] * len(texts)
        missing_indices: list[int] = []
        missing_texts: list[str] = []
        missing_cache_keys: list[str] = []

        # 1. Vérification dans le glossaire d'expressions figées puis cache SQLite
        for i, text in enumerate(texts):
            idiom_hit = self.idiom_matcher.match(text, src, tgt)
            if idiom_hit is not None:
                results[i] = idiom_hit
                continue

            ckey = hashlib.sha256(
                f"{src}:{tgt}:b{effective_beams}:{text.strip().lower()}".encode("utf-8")
            ).hexdigest()
            cached = self.db.get_translation_cache(ckey) if self.db is not None else None
            if cached is not None:
                results[i] = cached
            else:
                missing_indices.append(i)
                missing_texts.append(text)
                missing_cache_keys.append(ckey)

        # 2. Inférence NLLB pour les textes non trouvés dans le glossaire ou cache
        if missing_texts:
            direction = f"{src}-{tgt}"
            adapter = self.adapters.get(direction)
            tok = self.tokenizer
            tok.src_lang = to_nllb(src)
            inputs = tok(missing_texts, return_tensors="pt", padding=True, truncation=True, max_length=256)
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            gen_kwargs = dict(
                forced_bos_token_id=tok.convert_tokens_to_ids(to_nllb(tgt)),
                num_beams=effective_beams,
                max_new_tokens=self.settings.max_new_tokens,
                no_repeat_ngram_size=self.settings.no_repeat_ngram_size,
            )
            with self._torch.inference_mode():
                if adapter is None and hasattr(self.model, "disable_adapter"):
                    # Pas d'adaptateur pour ce sens : modèle de base pur.
                    with self.model.disable_adapter():
                        out = self.model.generate(**inputs, **gen_kwargs)
                else:
                    if adapter is not None:
                        self.model.set_adapter(adapter)
                    out = self.model.generate(**inputs, **gen_kwargs)
            # clean_up_tokenization_spaces=False : sinon l'espace avant « ? » ou « ! » est supprimé.
            decoded = tok.batch_decode(
                out, skip_special_tokens=True, clean_up_tokenization_spaces=False
            )
            for idx, dec, ckey, orig in zip(missing_indices, decoded, missing_cache_keys, missing_texts):
                clean_dec = dec.strip()
                results[idx] = clean_dec
                if self.db is not None and clean_dec:
                    try:
                        post_dec = self.postprocessor.apply(clean_dec, src, tgt)
                        self.db.set_translation_cache(ckey, src, tgt, post_dec)
                    except Exception:
                        pass

        # 3. Post-traitement systématique par règles (corrections d'hallucinations)
        return [self.postprocessor.apply((t or "").strip(), src, tgt) for t in results]

    def info(self) -> dict:
        info = {
            "name": self.name,
            # "model" : un seul modèle chargé (déjà fusionné, ou NLLB de base sans adaptateur).
            # "adapters" : NLLB de base + au moins un adaptateur LoRA.
            "mode": "adapters" if self.adapters else "model",
            "base_model": self.settings.nllb_base_model,
            "revision": self.settings.nllb_revision,
            "device": self.device,
            # Réglages de génération : indispensables pour comparer deux mesures de latence.
            "generation": {
                "num_beams": self.settings.num_beams,
                "max_new_tokens": self.settings.max_new_tokens,
                "no_repeat_ngram_size": self.settings.no_repeat_ngram_size,
            },
            "postprocess_rules_version": self.postprocessor.version,
            "idioms_count": {
                "fr_to_dyu": len(self.idiom_matcher.fr_to_dyu),
                "dyu_to_fr": len(self.idiom_matcher.dyu_to_fr),
            },
        }
        if self.adapters:
            info["directions"] = {
                d: {"adapter": a, "fingerprint": self.fingerprints.get(a)}
                for d, a in self.adapters.items()
            }
            info["directions_base_only"] = [
                d for d in ("fr-dyu", "dyu-fr") if d not in self.adapters
            ]
        return info


def build_translator(settings: Settings, db=None) -> Translator:
    if settings.translator_backend == "stub":
        return StubTranslator()
    if settings.translator_backend == "nllb":
        return NllbLoraTranslator(settings, db=db)
    raise ValueError(f"KOUMA_TRANSLATOR inconnu : {settings.translator_backend!r}")
