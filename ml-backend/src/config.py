"""Конфигурация ml-backend."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = Path(os.getenv("ML_DATA_DIR", ROOT / "data"))
MODELS_DIR = Path(os.getenv("ML_MODELS_DIR", ROOT / "models"))

CHECKPOINT_PATH = MODELS_DIR / "textcnn.pt"
VOCAB_PATH = MODELS_DIR / "vocab.json"

# Гиперпараметры TextCNN
VOCAB_SIZE = 20000
EMBED_DIM = 128
NUM_FILTERS = 100
FILTER_SIZES = (3, 4, 5)
MAX_LEN = 128
NUM_CLASSES = 2  # 0 = normal, 1 = toxic

LABELS = ["normal", "toxic"]

# Обучение
BATCH_SIZE = 64
EPOCHS = 5
LEARNING_RATE = 1e-3
SEED = 42
