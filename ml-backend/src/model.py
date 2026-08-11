"""TextCNN (Kim, 2014) для классификации токсичности.

Классическая свёрточная сеть поверх эмбеддингов слов.
Работает на CPU, не требует GPU.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


class TextCNN(nn.Module):
    def __init__(
        self,
        vocab_size: int,
        embed_dim: int = 128,
        num_filters: int = 100,
        filter_sizes: tuple[int, ...] = (3, 4, 5),
        num_classes: int = 2,
        padding_idx: int = 0,
    ) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=padding_idx)
        self.convs = nn.ModuleList(
            [nn.Conv1d(embed_dim, num_filters, size) for size in filter_sizes]
        )
        self.dropout = nn.Dropout(0.5)
        self.fc = nn.Linear(len(filter_sizes) * num_filters, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: [B, L] индексы токенов
        embedded = self.embedding(x).transpose(1, 2)  # [B, E, L]
        pooled = [
            F.relu(conv(embedded)).max(dim=2).values for conv in self.convs
        ]  # [B, F] каждый
        cat = torch.cat(pooled, dim=1)  # [B, F*K]
        return self.fc(self.dropout(cat))
