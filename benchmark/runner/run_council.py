"""Condizione A — la skill /council, eseguita via Claude Code CLI in headless.

/council gira DENTRO Claude Code (motore Workflow + subagent), quindi non si chiama
via API Anthropic ma invocando il CLI in modalita' print/headless. Il costo e' a
carico dell'abbonamento Claude Code, non dell'API.

I token totali del council (worker Sonnet + overlord Opus) sono cio' che serve per
fissare il budget di parita' delle condizioni B/C/D: questo script prova a estrarli
dal JSON di output del CLI; se non disponibili, lasciali a 0 e leggili da /workflows
o dal transcript del workflow.

Uso:
    python runner/run_council.py --dataset dataset/ --out results/raw

NOTA: l'invocazione esatta dipende dalla tua versione di Claude Code CLI. Adatta
COUNCIL_CMD / il parsing sotto. Punti da verificare marcati con TODO.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time

import common


def run_council_cli(cfg: dict, question: str, mode: str) -> tuple[str, int, int]:
    """Esegue /council headless. Ritorna (output, tokens_in, tokens_out).

    TODO: verifica la sintassi reale del tuo CLI. Forma tipica headless:
        claude -p "/council <prompt>"  --output-format json
    Il prefisso 'code ' attiva il mode code nella skill.
    """
    cli = cfg["council_cli"]
    user_msg = f"/council {'code ' if mode == 'code' else ''}{question}"
    cmd = [cli["command"], cli["headless_flag"], user_msg, "--output-format", "json"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if proc.returncode != 0:
        raise RuntimeError(f"council CLI fallito: {proc.stderr[:500]}")
    # TODO: adatta al formato JSON reale del CLI. Fallback: testo grezzo, token=0.
    try:
        payload = json.loads(proc.stdout)
        output = payload.get("result", proc.stdout)
        usage = payload.get("usage", {}) or {}
        ti = usage.get("input_tokens", 0)
        to = usage.get("output_tokens", 0)
    except json.JSONDecodeError:
        output, ti, to = proc.stdout, 0, 0
    return output, ti, to


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="dataset/")
    ap.add_argument("--out", default="results/raw")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    cfg = common.load_config()
    items = common.load_dataset(args.dataset)
    if args.limit:
        items = items[: args.limit]

    for it in items:
        if common.Result.exists(args.out, it["id"], "A"):
            continue
        mode = it.get("mode", "general")
        t0 = time.perf_counter()
        output, ti, to = run_council_cli(cfg, it["prompt"], mode)
        dt = time.perf_counter() - t0
        common.Result(
            item_id=it["id"], condition="A", model="council",
            output=output, tokens_in=ti, tokens_out=to, latency_s=dt,
            meta={"category": it["category"], "mode": mode},
        ).save(args.out)
        print(f"[A] {it['id']}  {to} tok out  {dt:.1f}s")


if __name__ == "__main__":
    main()
