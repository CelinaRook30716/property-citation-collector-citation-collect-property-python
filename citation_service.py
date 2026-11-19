"""Collect property-management notes and keep one citation per source."""
from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any, Iterable

import requests
from openai import OpenAI


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected ({code})")
        self.code, self.detail, self.status = code, detail, status


@dataclass(frozen=True)
class ResearchNote:
    property_id: str
    kind: str
    text: str
    source_url: str


class InfraiClient:
    def __init__(self, api_key: str | None = None, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        self.openai = OpenAI(api_key=self.api_key, base_url="https://api.infrai.cc/v1")

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        for attempt in range(4):
            response = requests.post(self.base_url + path, json=payload, headers=self.headers, timeout=30)
            env = response.json()
            if response.status_code == 429:
                delay = float(response.headers.get("Retry-After", 2 ** attempt))
                time.sleep(delay)
                continue
            if not env.get("ok"):
                error = env.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, response.status_code)
            if response.status_code >= 500:
                raise InfraiError("SERVER_ERROR", env.get("error"), response.status_code)
            return env["data"]
        raise InfraiError("RATE_LIMITED", {}, 429)

    def embedding(self, text: str) -> list[float]:
        result = self.openai.embeddings.create(model="text-embedding-3-small", input=text)
        return list(result.data[0].embedding)

    def ensure_collection(self, collection: str, dimension: int) -> None:
        self._post("/v1/vector/collection/create", {"collection": collection, "dimension": dimension, "metric": "cosine", "metadata": {}})

    def upsert(self, collection: str, vector: list[float], metadata: dict[str, Any]) -> None:
        self._post("/v1/vector/upsert", {"collection": collection, "vectors": [{"id": str(uuid.uuid4()), "values": vector, "metadata": metadata}]})

    def query(self, collection: str, embedding: list[float], top_k: int) -> list[dict[str, Any]]:
        data = self._post("/v1/vector/query", {"collection": collection, "embedding": embedding, "top_k": top_k, "filter": {}, "include_metadata": True})
        return data if isinstance(data, list) else data.get("matches", [])


def collect_unique(notes: Iterable[ResearchNote], client: InfraiClient, collection: str = "property-research") -> list[ResearchNote]:
    """Return notes whose source URL has not already been represented by a close vector."""
    unique: list[ResearchNote] = []
    collection_ready = False
    for note in notes:
        embedding = client.embedding(note.text)
        if not collection_ready:
            client.ensure_collection(collection, len(embedding))
            collection_ready = True
        neighbors = client.query(collection, embedding, top_k=5)
        duplicate = any((item.get("score", 0) >= 0.92 and item.get("metadata", {}).get("source_url") == note.source_url) for item in neighbors)
        if not duplicate:
            client.upsert(collection, embedding, {"source_url": note.source_url, "property_id": note.property_id, "kind": note.kind})
            unique.append(note)
    return unique


def load_notes(path: str) -> list[ResearchNote]:
    rows = json.loads(open(path, encoding="utf-8").read())
    return [ResearchNote(**row) for row in rows]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Collect unique property-management citations")
    parser.add_argument("notes_json")
    args = parser.parse_args()
    notes = load_notes(args.notes_json)
    result = collect_unique(notes, InfraiClient())
    print(json.dumps([note.__dict__ for note in result], indent=2))
