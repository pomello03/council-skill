"""Condizioni B (Opus single-shot) e C (Fable single-shot).

Uso:
    python runner/run_single.py --model claude-opus-4-8 --condition B \
        --dataset dataset/ --out results/raw
"""
from __future__ import annotations

import argparse

import common


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--condition", required=True, choices=["B", "C"])
    ap.add_argument("--dataset", default="dataset/")
    ap.add_argument("--out", default="results/raw")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--max-tokens", type=int, default=None)
    args = ap.parse_args()

    cfg = common.load_config()
    items = common.load_dataset(args.dataset)
    if args.limit:
        items = items[: args.limit]
    client = common.anthropic_client()
    max_tokens = args.max_tokens or cfg["params"]["max_tokens"]
    temp = cfg["params"]["temperature"]

    for it in items:
        if common.Result.exists(args.out, it["id"], args.condition):
            continue  # idempotente: riprendi senza rifare
        text, ti, to, dt = common.call_anthropic(
            client, args.model, it["prompt"], temperature=temp, max_tokens=max_tokens
        )
        common.Result(
            item_id=it["id"], condition=args.condition, model=args.model,
            output=text, tokens_in=ti, tokens_out=to, latency_s=dt,
            meta={"category": it["category"]},
        ).save(args.out)
        print(f"[{args.condition}] {it['id']}  {to} tok out  {dt:.1f}s")


if __name__ == "__main__":
    main()
