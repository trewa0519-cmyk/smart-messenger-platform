"""Обучение TextCNN.

Запуск:  python -m src.train [--epochs N]

Данные: берутся из data/train.csv (колонки text,label).
Если файла нет — создаётся встроенный демо-датасет, чтобы
конвейер можно было проверить с нуля.

Результат: models/textcnn.pt + models/vocab.json
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset

from . import config
from .model import TextCNN
from .tokenizer import build_vocab, encode, save_vocab

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ml.train")

torch.manual_seed(config.SEED)
np.random.seed(config.SEED)

DEMO_DATASET: list[tuple[str, int]] = [
    ("привет как дела", 0),
    ("спасибо большое за помощь", 0),
    ("отличная работа команда", 0),
    ("доброе утро всем", 0),
    ("когда будет обновление", 0),
    ("иди ты куда подальше", 1),
    ("ты полный дурак", 1),
    ("заткнись уже", 1),
    ("ненавижу всех вас", 1),
    ("урод ты", 1),
    ("что ты несёшь вообще", 1),
    ("молодец справился", 0),
]


def load_data() -> list[tuple[str, int]]:
    csv_path = config.DATA_DIR / "train.csv"
    if csv_path.exists():
        samples: list[tuple[str, int]] = []
        for line in csv_path.read_text(encoding="utf-8").splitlines()[1:]:
            if not line.strip():
                continue
            text, label = line.split(",", 1)
            samples.append((text, int(label)))
        logger.info("loaded %d samples from %s", len(samples), csv_path)
        return samples or DEMO_DATASET
    logger.warning("data/train.csv not found — using built-in demo dataset")
    return DEMO_DATASET


class ToxicityDataset(Dataset):
    def __init__(self, samples: list[tuple[str, int]], vocab: dict[str, int]) -> None:
        self.x = torch.tensor(
            [encode(text, vocab, config.MAX_LEN) for text, _ in samples], dtype=torch.long
        )
        self.y = torch.tensor([label for _, label in samples], dtype=torch.long)

    def __len__(self) -> int:
        return len(self.y)

    def __getitem__(self, idx: int):
        return self.x[idx], self.y[idx]


def train(epochs: int = config.EPOCHS) -> None:
    samples = load_data()
    vocab = build_vocab([text for text, _ in samples], config.VOCAB_SIZE)
    save_vocab(vocab, config.VOCAB_PATH)

    dataset = ToxicityDataset(samples, vocab)
    dataloader = DataLoader(dataset, batch_size=config.BATCH_SIZE, shuffle=True)

    model = TextCNN(
        vocab_size=len(vocab) + 1,
        embed_dim=config.EMBED_DIM,
        num_filters=config.NUM_FILTERS,
        filter_sizes=config.FILTER_SIZES,
        num_classes=config.NUM_CLASSES,
    )
    optimizer = torch.optim.Adam(model.parameters(), lr=config.LEARNING_RATE)
    criterion = torch.nn.CrossEntropyLoss()

    for epoch in range(1, epochs + 1):
        total_loss, correct, total = 0.0, 0, 0
        for x, y in dataloader:
            optimizer.zero_grad()
            logits = model(x)
            loss = criterion(logits, y)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * len(y)
            correct += (logits.argmax(dim=1) == y).sum().item()
            total += len(y)
        acc = correct / max(total, 1)
        logger.info("epoch %d/%d  loss=%.4f  acc=%.3f", epoch, epochs, total_loss / max(total, 1), acc)

    config.CHECKPOINT_PATH.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"model": model.state_dict(), "vocab_size": len(vocab) + 1}, config.CHECKPOINT_PATH)
    logger.info("saved checkpoint to %s", config.CHECKPOINT_PATH)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=config.EPOCHS)
    args = parser.parse_args()
    train(epochs=args.epochs)
