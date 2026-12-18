"""Entraînement QLoRA (GPU CUDA / Google Colab) pour Kouman AI Dioula.

Compatible avec Google Colab (T4 15 Go / L4 / A100) ou tout serveur Linux GPU.
Charge le corpus depuis data/corpus_mlx/ (local) ou syndou/kouman-dioula-corpus (HF).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import torch
from datasets import load_dataset
from peft import LoraConfig, prepare_model_for_kbit_training
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from trl import SFTConfig, SFTTrainer


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="Qwen/Qwen3-8B")
    parser.add_argument("--dataset", default="syndou/kouman-dioula-corpus")
    parser.add_argument("--output-dir", default="models/kouman_qwen3_dioula_lora")
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--max-steps", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--grad-accum", type=int, default=4)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--max-seq-len", type=int, default=512)
    parser.add_argument("--push-to-hub", default="")
    args = parser.parse_args()

    if not torch.cuda.is_available():
        raise SystemExit("❌ GPU CUDA requis pour QLoRA (exécutez ce script sur Google Colab GPU ou un serveur CUDA).")

    local_dir = Path("data/corpus_mlx")
    if (local_dir / "train.jsonl").exists():
        print(f"📂 Chargement du corpus local : {local_dir}")
        ds = load_dataset(
            "json",
            data_files={
                "train": str(local_dir / "train.jsonl"),
                "validation": str(local_dir / "valid.jsonl"),
            },
        )
    else:
        print(f"☁️ Chargement du corpus Hugging Face : {args.dataset}")
        ds = load_dataset(
            args.dataset,
            data_files={"train": "train.jsonl", "validation": "valid.jsonl"},
        )

    tokenizer = AutoTokenizer.from_pretrained(args.model)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16,
    )

    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        quantization_config=bnb_config,
        device_map="auto",
    )
    model = prepare_model_for_kbit_training(model)

    lora_config = LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )

    def format_chat(example):
        return {
            "text": tokenizer.apply_chat_template(
                example["messages"], tokenize=False, add_generation_prompt=False
            )
        }

    train_ds = ds["train"].map(format_chat, remove_columns=ds["train"].column_names)
    val_ds = ds["validation"].map(format_chat, remove_columns=ds["validation"].column_names)

    sft_config = SFTConfig(
        output_dir=args.output_dir,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        logging_steps=25,
        eval_strategy="steps",
        eval_steps=200,
        save_steps=200,
        save_total_limit=2,
        fp16=not torch.cuda.is_bf16_supported(),
        bf16=torch.cuda.is_bf16_supported(),
        gradient_checkpointing=True,
        dataset_text_field="text",
        max_length=args.max_seq_len,
        report_to="none",
    )

    trainer = SFTTrainer(
        model=model,
        args=sft_config,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        peft_config=lora_config,
        processing_class=tokenizer,
    )
    trainer.train()
    trainer.save_model(args.output_dir)
    tokenizer.save_pretrained(args.output_dir)
    print(f"✅ Adaptateur QLoRA sauvegardé dans {args.output_dir}")

    if args.push_to_hub:
        trainer.model.push_to_hub(args.push_to_hub)
        tokenizer.push_to_hub(args.push_to_hub)
        print(f"☁️ Poussé sur Hugging Face : {args.push_to_hub}")


if __name__ == "__main__":
    main()
