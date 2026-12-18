"""Construit le corpus unifié Dioula Ivoirien - Français pour MLX-LM / QLoRA.

Combine :
  1. Traductions locales (data/processed_v2_train.json, processed_v2_val.json)
  2. Expressions & dialogues métier Orange CI (data/orange_idioms.json, custom_idioms.json)
  3. Corpus Dioula ivoirien Hugging Face (uvci/koumankan4dyula, texte uniquement)
Exclut strictement data/test_sacre.csv pour éviter toute fuite d'évaluation.
Produit data/corpus_mlx/{train,valid,test}.jsonl au format chat `messages`.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
OUT_DIR = DATA_DIR / "corpus_mlx"

SYSTEM_PROMPT_CHAT = (
    "Tu es Kouman AI, un assistant bilingue français et dioula ivoirien. "
    "Réponds de façon claire, polie et naturelle en dioula de Côte d'Ivoire ou en français selon la demande."
)
SYSTEM_PROMPT_TRANS = (
    "Tu es un traducteur expert français ↔ dioula ivoirien. "
    "Traduis fidèlement sans ajouter de commentaire."
)


def normalize_dyu(text: str) -> str:
    s = text.replace("’", "'").replace("‘", "'").replace("`", "'")
    s = " ".join(s.split())
    s = re.sub(r"\bfiny([ɛe])\b", r"fiɲ\1", s, flags=re.IGNORECASE)
    s = re.sub(r"\bbiny([ɛe])\b", r"biɲ\1", s, flags=re.IGNORECASE)
    return s


def normalize_fr(text: str) -> str:
    return " ".join(text.replace("’", "'").split())


def load_test_sacre_blocklist() -> set[str]:
    blocked: set[str] = set()
    p = DATA_DIR / "test_sacre.csv"
    if not p.exists():
        return blocked
    with p.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for col in ("fr", "dyu"):
                val = (row.get(col) or "").strip().lower()
                if val:
                    blocked.add(val)
    return blocked


def load_local_pairs() -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for fname in ("processed_v2_train.json", "processed_v2_val.json"):
        p = DATA_DIR / fname
        if not p.exists():
            continue
        rows = json.loads(p.read_text(encoding="utf-8"))
        for r in rows:
            src_lang = r.get("src_lang", "")
            tgt_lang = r.get("tgt_lang", "")
            src = (r.get("src_text") or "").strip()
            tgt = (r.get("tgt_text") or "").strip()
            if not src or not tgt:
                continue
            if src_lang == "fra_Latn" and tgt_lang == "dyu_Latn":
                pairs.append((normalize_fr(src), normalize_dyu(tgt)))
            elif src_lang == "dyu_Latn" and tgt_lang == "fra_Latn":
                pairs.append((normalize_fr(tgt), normalize_dyu(src)))

    for fname in ("orange_idioms.json", "custom_idioms.json"):
        p = DATA_DIR / fname
        if not p.exists():
            continue
        rows = json.loads(p.read_text(encoding="utf-8"))
        for r in rows:
            fr = (r.get("francais") or "").strip()
            dyu = (r.get("dioula") or "").strip()
            if fr and dyu:
                pairs.append((normalize_fr(fr), normalize_dyu(dyu)))
    return pairs


def load_koumankan_pairs(max_rows: int = 15000) -> list[tuple[str, str]]:
    from datasets import load_dataset

    pairs: list[tuple[str, str]] = []
    for split in ("train", "dev"):
        ds = load_dataset("uvci/koumankan4dyula", split=split, streaming=True)
        if "audio" in ds.column_names:
            ds = ds.remove_columns(["audio"])
        for row in ds:
            fr = (row.get("fr") or "").strip()
            dyu = (row.get("dyu") or "").strip()
            if fr and dyu:
                pairs.append((normalize_fr(fr), normalize_dyu(dyu)))
            if len(pairs) >= max_rows:
                return pairs
    return pairs


def build_conversations() -> list[dict]:
    """Dialogues validés en dioula ivoirien (salutations + scénarios Orange CI)."""
    raw_dialogs = [
        ("Aw ni sɔgɔma", "Aw ni sɔgɔma ! I ka kɛnɛ wa ? N bɛ se ka i dɛmɛ cogo di bi ?"),
        ("I ka kɛnɛ wa ?", "N ka kɛnɛ kosɛbɛ, i ni cɛ ! I do, i ka kɛnɛ wa ?"),
        ("N bɛ taa sugu la", "A ka ɲi ! Taa ni hɛrɛ ye. I bɛna mun san sugu la ?"),
        ("N bɛ fɛ ka n ka puce falen", "I bisimila Orange la. I bɛ fɛ ka i ka SIM falen walima Orange Money code lo ?"),
        ("Carte SIM", "A ka ɲi. I ka carte d'identité ta ka taa agence Orange la walasa ka i ka SIM kura ta."),
        ("N ka rezo tɛ baara kɛ", "Yafa an ma. I ka téléphone faga ka lɔ ka a wuli kokura, walima i ka réseau paramɛtiri lajɛ."),
        ("N bɛ fɛ ka crédit san", "I bɛ se ka *144# weele walima ka taa Orange Money app kɔnɔ ka crédit san."),
        ("I ni cɛ kosɛbɛ", "A tɛ foyi ye ! Ni i mako bɛ fɛn wɛrɛ la, i ka fɔ n ye."),
        ("Bonjour, comment vas-tu en dioula ?", "En dioula ivoirien, on dit : Aw ni sɔgɔma, i ka kɛnɛ wa ?"),
        ("Comment dit-on merci beaucoup en dioula ?", "On dit : I ni cɛ kosɛbɛ (ou Aw ni cɛ kosɛbɛ pour plusieurs personnes)."),
        ("An bɛ bɛn kɔfɛ", "An bɛ bɛn kɔfɛ ! K'a kɛ tile ɲuman ye."),
    ]
    examples = []
    for user_msg, assistant_msg in raw_dialogs:
        examples.append({
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT_CHAT},
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": assistant_msg},
            ]
        })
    return examples


def make_translation_examples(fr: str, dyu: str) -> list[dict]:
    return [
        {
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT_TRANS},
                {"role": "user", "content": f"Traduis en dioula ivoirien : {fr}"},
                {"role": "assistant", "content": dyu},
            ]
        },
        {
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT_TRANS},
                {"role": "user", "content": f"Traduis en français : {dyu}"},
                {"role": "assistant", "content": fr},
            ]
        },
    ]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-hf", action="store_true", help="Ne pas télécharger uvci/koumankan4dyula")
    parser.add_argument("--max-hf", type=int, default=12000)
    args = parser.parse_args()

    blocked = load_test_sacre_blocklist()
    local_pairs = load_local_pairs()
    print(f"Paires locales chargées : {len(local_pairs)}")

    hf_pairs: list[tuple[str, str]] = []
    if not args.skip_hf:
        try:
            print("Chargement texte de uvci/koumankan4dyula...")
            hf_pairs = load_koumankan_pairs(max_rows=args.max_hf)
            print(f"Paires uvci/koumankan4dyula chargées : {len(hf_pairs)}")
        except Exception as exc:
            print(f"⚠️ Ignoré uvci/koumankan4dyula : {exc}")

    seen: set[tuple[str, str]] = set()
    clean_pairs: list[tuple[str, str]] = []
    skipped_leak = 0
    for fr, dyu in local_pairs + hf_pairs:
        if fr.lower() in blocked or dyu.lower() in blocked:
            skipped_leak += 1
            continue
        key = (fr.lower(), dyu.lower())
        if key not in seen and len(fr) >= 2 and len(dyu) >= 2:
            seen.add(key)
            clean_pairs.append((fr, dyu))

    examples: list[dict] = []
    for fr, dyu in clean_pairs:
        examples.extend(make_translation_examples(fr, dyu))

    # Sur-pondérer légèrement les dialogues validés (x5) pour l'apprentissage conversationnel
    dialogs = build_conversations()
    examples.extend(dialogs * 5)

    rng = random.Random(42)
    rng.shuffle(examples)

    n = len(examples)
    n_valid = max(50, int(n * 0.05))
    n_test = max(50, int(n * 0.02))
    valid_rows = examples[:n_valid]
    test_rows = examples[n_valid : n_valid + n_test]
    train_rows = examples[n_valid + n_test :]

    write_jsonl(OUT_DIR / "train.jsonl", train_rows)
    write_jsonl(OUT_DIR / "valid.jsonl", valid_rows)
    write_jsonl(OUT_DIR / "test.jsonl", test_rows)

    print(
        f"Corpus MLX prêt dans {OUT_DIR} | paires uniques={len(clean_pairs)} "
        f"(test_sacre exclus={skipped_leak}) | train={len(train_rows)}, valid={len(valid_rows)}, test={len(test_rows)}"
    )


if __name__ == "__main__":
    main()
