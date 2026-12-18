"""Filets de sécurité sur les sorties de traduction, et messages de repli."""

from __future__ import annotations

import json
import re
from pathlib import Path

_WORD = re.compile(r"\w+", re.UNICODE)


def _normalize(text: str) -> str:
    return " ".join(_WORD.findall(text.lower()))


def has_loop(text: str, n: int = 3, max_repeats: int = 3) -> bool:
    """Vrai si un même groupe de n mots se répète plus de max_repeats fois."""
    words = _WORD.findall(text.lower())
    counts: dict[tuple, int] = {}
    for i in range(len(words) - n + 1):
        gram = tuple(words[i : i + n])
        counts[gram] = counts.get(gram, 0) + 1
        if counts[gram] > max_repeats:
            return True
    return False


def check_translation(source: str, output: str) -> str | None:
    """Renvoie la raison du rejet, ou None si la sortie est acceptable."""
    if not output or not output.strip():
        return "sortie_vide"
    norm_src = _normalize(source)
    norm_out = _normalize(output)
    # Autoriser les termes courts / emprunts / noms propres identiques (ex: "carte sim", "Orange Money", "PUK")
    if norm_out == norm_src and len(norm_src.split()) > 3:
        return "identique_a_l_entree"
    if len(output) > 3 * len(source) + 50:
        return "trop_longue"
    if has_loop(output):
        return "repetition_en_boucle"
    return None


def check_reply_translation(source: str, output: str) -> str | None:
    """Rejette aussi une réponse anormalement courte par rapport au texte à traduire."""
    reason = check_translation(source, output)
    if reason:
        return reason

    source_words = _WORD.findall(source)
    output_words = _WORD.findall(output)
    if len(source_words) >= 6 and len(output_words) <= 1:
        return "sortie_trop_courte"
    if len(source_words) >= 10 and len(output_words) <= 2:
        return "sortie_trop_courte"
    if len(source) >= 60 and len(output.strip()) <= 10:
        return "sortie_trop_courte"
    return None


class Fallbacks:
    def __init__(self, path: Path) -> None:
        self.messages: dict[str, dict[str, str]] = json.loads(
            Path(path).read_text(encoding="utf-8")
        )["messages"]

    def get(self, kind: str, lang: str) -> str:
        return self.messages.get(kind, {}).get(lang) or self.messages["generic"]["fr"]
