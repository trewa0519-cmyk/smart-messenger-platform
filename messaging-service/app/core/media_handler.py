"""Сжатие и очистка медиа (Pillow).

- Вырезает EXIF-метаданные (приватность!).
- Большие/сложные картинки → WEBP q75, простые → PNG.
"""

from __future__ import annotations

import io

from PIL import Image


def process_upload(file_bytes: bytes) -> dict:
    """Принимает байты картинки, возвращает оптимизированные байты и мета.

    Returns:
        {"bytes": bytes, "width": int, "height": int, "format": str}
    """
    with Image.open(io.BytesIO(file_bytes)) as img:
        img.load()
        width, height = img.size
        # Сложность ≈ мегапиксели × число каналов
        complexity_score = (width * height * len(img.getbands())) / 1_000_000

        # Нормализуем режим для WEBP (без прозрачности → RGB)
        target = img
        if img.mode not in ("RGB", "RGBA"):
            target = img.convert("RGB")

        out = io.BytesIO()
        # Порог ≈ 5 мегапикселей RGB: крупные фото → WEBP, мелкие → PNG
        if complexity_score > 15:
            target.save(out, format="WEBP", quality=75)
            fmt = "WEBP"
        else:
            target.save(out, format="PNG", optimize=True)
            fmt = "PNG"

    return {
        "bytes": out.getvalue(),
        "width": width,
        "height": height,
        "format": fmt,
    }
