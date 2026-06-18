"""Helper condivisi dai runner del benchmark /council.

Carica config/dataset, normalizza i record dei risultati e fornisce un client
Anthropic riusabile. Nessuna logica di scoring qui: solo I/O e wrapper API.
"""
from __future__ import annotations

import glob
import json
import os
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parent.parent


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    path = Path(path) if path else ROOT / "config.json"
    if not path.exists():
        raise FileNotFoundError(
            f"{path} non trovato. Copia config.example.json -> config.json e compilalo."
        )
    return json.loads(path.read_text(encoding="utf-8"))


def load_dataset(dataset_dir: str | Path) -> list[dict[str, Any]]:
    """Carica tutti i *.jsonl della cartella in una lista di item."""
    items: list[dict[str, Any]] = []
    for fp in sorted(glob.glob(str(Path(dataset_dir) / "*.jsonl"))):
        for line in Path(fp).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                items.append(json.loads(line))
    # id univoci: fallisci rumorosamente, non in silenzio
    ids = [it["id"] for it in items]
    if len(ids) != len(set(ids)):
        raise ValueError("ID duplicati nel dataset: " + str(ids))
    return items


@dataclass
class Result:
    item_id: str
    condition: str          # 'A' | 'B' | 'C' | 'D'
    model: str
    output: str
    tokens_in: int
    tokens_out: int
    latency_s: float
    meta: dict[str, Any]

    def save(self, out_dir: str | Path) -> Path:
        out = Path(out_dir) / f"{self.item_id}__{self.condition}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
        return out

    @staticmethod
    def exists(out_dir: str | Path, item_id: str, condition: str) -> bool:
        return (Path(out_dir) / f"{item_id}__{condition}.json").exists()


def iter_results(out_dir: str | Path) -> Iterator[dict[str, Any]]:
    for fp in sorted(glob.glob(str(Path(out_dir) / "*__*.json"))):
        yield json.loads(Path(fp).read_text(encoding="utf-8"))


# --- Client Anthropic (condizioni B / C / D) -------------------------------

def anthropic_client():
    from anthropic import Anthropic
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise EnvironmentError("ANTHROPIC_API_KEY non impostata.")
    return Anthropic(api_key=key)


def call_anthropic(client, model: str, prompt: str, *, temperature: float,
                   max_tokens: int) -> tuple[str, int, int, float]:
    """Ritorna (testo, tokens_in, tokens_out, latenza_s)."""
    t0 = time.perf_counter()
    resp = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        messages=[{"role": "user", "content": prompt}],
    )
    dt = time.perf_counter() - t0
    text = "".join(b.text for b in resp.content if getattr(b, "type", None) == "text")
    return text, resp.usage.input_tokens, resp.usage.output_tokens, dt
