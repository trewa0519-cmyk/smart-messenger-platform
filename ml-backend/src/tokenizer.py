"""Лёгкий токенизатор и сборка словаря (без тяжелых зависимостей)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterable

from . import config

_TOKEN_RE = re.compile(r"[а-яёa-z0-9]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def build_vocab(texts: Iterable[str], vocab_size: int = 20000) -> dict[str, int]:
    """Возвращает {token: index}, индекс 0 зарезервирован под <pad>."""
    counts: dict[str, int] = {}
    for text in texts:
        for token in tokenize(text):
            counts[token] = counts.get(token, 0) + 1

    top_tokens = sorted(counts, key=counts.get, reverse=True)[: vocab_size - 1]
    vocab = {"<pad>": 0}
    vocab.update({token: idx + 1 for idx, token in enumerate(top_tokens)})
    return vocab


def encode(text: str, vocab: dict[str, int], max_len: int) -> list[int]:
    ids = [vocab.get(token, 1) for token in tokenize(text)]  # 1 = <unk>
    return (ids[:max_len] + [0] * max_len)[:max_len]


def save_vocab(vocab: dict[str, int], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(vocab, ensure_ascii=False), encoding="utf-8")


def load_vocab(path: Path) -> dict[str, int]:
    return json.loads(path.read_text(encoding="utf-8"))
