# app/core/schema.py

from typing import TypedDict


class LegalChunk(TypedDict):
    id: str
    chunk_text: str
    title: str
    year: int
    source: str