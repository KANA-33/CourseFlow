"""OpenAI embeddings for CourseFlow document chunks and search queries."""

import httpx

MODEL = "text-embedding-3-small"
DIMENSIONS = 1536


def embed_texts(client: httpx.Client, texts: list[str]) -> list[list[float]]:
    response = client.post("/v1/embeddings", json={
        "model": MODEL,
        "dimensions": DIMENSIONS,
        "input": texts,
    })
    response.raise_for_status()
    data = sorted(response.json()["data"], key=lambda item: item["index"])
    if [item["index"] for item in data] != list(range(len(texts))):
        raise ValueError("Embedding response did not include one vector per input.")
    return [item["embedding"] for item in data]
