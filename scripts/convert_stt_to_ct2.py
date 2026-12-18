#!/usr/bin/env python3
"""
Convert Hugging Face Whisper model (MALIBA-AI/bambara-asr-v3) to CTranslate2 INT8 format
for ultra-fast STT inference via faster-whisper.
"""
import os
import shutil
import time
import json
from pathlib import Path
import torch
from transformers import WhisperForConditionalGeneration, AutoTokenizer, AutoFeatureExtractor
import ctranslate2.converters.transformers as ct_tf
from huggingface_hub import snapshot_download

MODEL_ID = "MALIBA-AI/bambara-asr-v3"
OUTPUT_DIR = Path("/Users/oda_51/Downloads/kouman_AI/models/bambara-asr-v3-ct2")

def main():
    print(f"=== Converting {MODEL_ID} to CTranslate2 INT8 ===")
    t0 = time.time()
    
    # 1. Download snapshot to get all aux files (tokenizer, config, etc.)
    print("Fetching repository files...")
    model_dir = snapshot_download(MODEL_ID)
    print(f"Model files at: {model_dir}")

    # 2. Load model in PyTorch float32 (CPU)
    print("Loading model weights in PyTorch...")
    t_load = time.time()
    model = WhisperForConditionalGeneration.from_pretrained(
        MODEL_ID, torch_dtype=torch.float32
    )
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    print(f"Model loaded in {time.time()-t_load:.2f}s")

    # 3. Build CTranslate2 model spec
    print("Building CTranslate2 spec...")
    loader = ct_tf._MODEL_LOADERS["WhisperConfig"]
    spec = loader(model, tokenizer)

    # 4. Quantize to INT8
    print("Quantizing weights to INT8...")
    spec.validate()
    spec.optimize(quantization="int8")

    # 5. Save model
    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    print(f"Saving CTranslate2 model to {OUTPUT_DIR}...")
    spec.save(str(OUTPUT_DIR))

    # 6. Copy essential configuration and tokenizer files
    for fname in [
        "preprocessor_config.json",
        "tokenizer_config.json",
        "vocab.json",
        "merges.txt",
        "normalizer.json",
        "added_tokens.json",
        "special_tokens_map.json"
    ]:
        src = Path(model_dir) / fname
        if src.exists():
            shutil.copy2(src, OUTPUT_DIR / fname)
            print(f"Copied {fname}")

    print(f"=== Conversion completed in {time.time()-t0:.2f}s ===")

if __name__ == "__main__":
    main()
