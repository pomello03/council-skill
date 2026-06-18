"""Orchestratore: esegue tutte e 4 le condizioni (A/B/C/D) su tutti gli item.

Lancia in sequenza i runner per condizione. Ogni runner e' idempotente (salta gli
item gia' fatti), quindi puoi interrompere e riprendere. Il pilota (--limit 10)
serve a misurare il costo token reale del council PRIMA di fissare i budget.

Uso:
    python runner/run_eval.py --dataset dataset/ --out results/raw [--limit 10]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import common

HERE = Path(__file__).resolve().parent


def run(script: str, extra: list[str], limit: int | None) -> None:
    cmd = [sys.executable, str(HERE / script)] + extra
    if limit:
        cmd += ["--limit", str(limit)]
    print(f"\n=== {script} {' '.join(extra)} ===")
    subprocess.run(cmd, check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="dataset/")
    ap.add_argument("--out", default="results/raw")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    cfg = common.load_config()
    common_args = ["--dataset", args.dataset, "--out", args.out]

    # A = council (abbonamento Claude Code), B/C = single-shot, D = self-consistency
    run("run_council.py", common_args, args.limit)
    run("run_single.py", common_args + ["--model", cfg["models"]["condition_B"], "--condition", "B"], args.limit)
    run("run_single.py", common_args + ["--model", cfg["models"]["condition_C"], "--condition", "C"], args.limit)
    run("run_baseline_sc.py", common_args, args.limit)

    print("\nFatto. Prossimo passo: runner/run_judge.py per i task soggettivi.")


if __name__ == "__main__":
    main()
