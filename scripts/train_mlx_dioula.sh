#!/usr/bin/env bash
set -euo pipefail

ARCH="$(uname -m)"
OS="$(uname -s)"

if [[ "$OS" == "Darwin" && "$ARCH" == "arm64" ]]; then
  echo "🍎 Apple Silicon ($ARCH) détecté -> Entraînement MLX-LM + LoRA"
  python3 -m pip install -U mlx-lm
  python3 -m mlx_lm.lora --config scripts/mlx_lora_config.yaml
  echo "✅ Entraînement MLX-LM terminé : models/kouman_qwen3_dioula_mlx_lora"
  echo "Serveur FastAPI :"
  echo "  python3 -m mlx_lm.server --model Qwen/Qwen3-8B-4bit --adapter-path models/kouman_qwen3_dioula_mlx_lora --port 8080"
  exit 0
fi

if python3 -c "import torch, sys; sys.exit(0 if torch.cuda.is_available() else 1)" 2>/dev/null; then
  echo "⚡ GPU CUDA détecté -> Entraînement QLoRA GPU"
  python3 scripts/train_qlora_gpu.py "$@"
  exit 0
fi

echo "❌ Ni Apple Silicon (arm64) ni GPU CUDA détecté sur cette machine ($OS / $ARCH)."
echo "☁️  Le corpus est déjà en ligne sur Hugging Face : https://huggingface.co/datasets/syndou/kouman-dioula-corpus"
echo "📓 Ouvrez le notebook Colab prêt à l'emploi : scripts/kouman_qwen3_dioula_colab.ipynb"
exit 1
