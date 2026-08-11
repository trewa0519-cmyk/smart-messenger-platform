"""ML Backend API: классификация токсичности текста.

Эндпоинты:
  POST /classify     — {text} → {label, confidence}
  GET  /model-info   — статус модели (обучена ли)
  GET  /health       — живость сервиса
"""

from __future__ import annotations

import logging

from fastapi import FastAPI
from pydantic import BaseModel

from .inference import Classifier

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="ML Backend (TextCNN)", version="1.0.0")
classifier = Classifier()


class ClassifyRequest(BaseModel):
    text: str


@app.post("/classify")
def classify(req: ClassifyRequest) -> dict:
    label, confidence = classifier.predict(req.text)
    return {"label": label, "confidence": round(confidence, 4)}


@app.get("/model-info")
def model_info() -> dict:
    return {
        "trained": classifier.is_trained,
        "vocab_size": classifier.vocab_size,
        "device": str(classifier.device),
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "ml-backend"}
