"""Инференс: загрузка чекпоинта и предсказание класса."""

from __future__ import annotations

import logging

import numpy as np
import torch

from . import config
from .model import TextCNN
from .tokenizer import encode, load_vocab

logger = logging.getLogger("ml.inference")


class Classifier:
    """Обёртка над TextCNN. Если чекпоинта нет — модель не обучена
    (возвращает метку по случайным весам с низкой уверенностью)."""

    def __init__(self) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.is_trained = False
        self.vocab: dict[str, int] = {}
        self.model: TextCNN | None = None
        self._load()

    def _load(self) -> None:
        if config.CHECKPOINT_PATH.exists() and config.VOCAB_PATH.exists():
            self.vocab = load_vocab(config.VOCAB_PATH)
            self.model = TextCNN(
                vocab_size=max(len(self.vocab) + 1, 2),
                embed_dim=config.EMBED_DIM,
                num_filters=config.NUM_FILTERS,
                filter_sizes=config.FILTER_SIZES,
                num_classes=config.NUM_CLASSES,
            )
            checkpoint = torch.load(
                config.CHECKPOINT_PATH, map_location=self.device, weights_only=True
            )
            self.model.load_state_dict(checkpoint["model"])
            self.model.to(self.device).eval()
            self.is_trained = True
            logger.info("model loaded from %s", config.CHECKPOINT_PATH)
        else:
            logger.warning(
                "checkpoint not found (%s) — model is NOT trained, "
                "predictions are meaningless",
                config.CHECKPOINT_PATH,
            )

    def predict(self, text: str) -> tuple[str, float]:
        """Возвращает (label, confidence)."""
        if self.model is None:
            return "normal", 0.0

        ids = encode(text, self.vocab, config.MAX_LEN)
        tensor = torch.tensor([ids], dtype=torch.long, device=self.device)
        with torch.inference_mode():
            logits = self.model(tensor)
            probs = torch.softmax(logits, dim=1)[0]

        idx = int(probs.argmax().item())
        label = config.LABELS[idx]
        confidence = float(probs[idx].item())
        return label, confidence

    @property
    def vocab_size(self) -> int:
        return len(self.vocab) + 1
