"""Diagnostiche di bias del giudizio (obbligatorie prima di concludere).

1. Bias di lunghezza: regressione logistica `vittoria_A ~ Δlunghezza(A - avversario)`.
   Se la lunghezza predice la vittoria, il win-rate e' confuso -> riportalo come tale.
2. Position-bias: con i giudizi a ordine invertito (campo `swap`), verifica che il
   tasso di vittoria della posizione 1 non sia sistematicamente diverso.
3. Agreement tra giudici: quota di confronti in cui i giudici dell'ensemble concordano.

Uso:
    python analysis/bias_checks.py --results results/raw --judgments results/judgments.jsonl
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "runner"))
import common  # noqa: E402


def logistic_length_bias(deltas: list[float], wins: list[int]) -> None:
    """Regressione logistica 1D win ~ Δlunghezza via Newton-Raphson (no sklearn)."""
    x = np.array(deltas, dtype=float)
    y = np.array(wins, dtype=float)
    if len(x) < 8 or len(set(wins)) < 2:
        print("  (campione troppo piccolo o nessuna varianza nei win)")
        return
    # standardizza x per stabilita'
    xs = (x - x.mean()) / (x.std() + 1e-9)
    b0, b1 = 0.0, 0.0
    for _ in range(50):
        z = b0 + b1 * xs
        p = 1 / (1 + np.exp(-z))
        w = p * (1 - p) + 1e-9
        # gradiente e hessiana
        g0 = np.sum(y - p)
        g1 = np.sum((y - p) * xs)
        h00 = -np.sum(w); h11 = -np.sum(w * xs * xs); h01 = -np.sum(w * xs)
        det = h00 * h11 - h01 * h01
        if abs(det) < 1e-12:
            break
        db0 = (h11 * g0 - h01 * g1) / det
        db1 = (h00 * g1 - h01 * g0) / det
        b0 -= db0; b1 -= db1
    # b1 sulla x standardizzata: effetto per 1 SD di Δlunghezza
    odds = np.exp(b1)
    verdict = "SOSPETTO bias di lunghezza" if abs(b1) > 0.4 else "ok"
    print(f"  coeff(Δlen std) = {b1:+.3f}  odds-ratio per 1SD = {odds:.2f}  -> {verdict}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results/raw")
    ap.add_argument("--judgments", default="results/judgments.jsonl")
    args = ap.parse_args()

    by_item: dict[str, dict[str, dict]] = defaultdict(dict)
    for r in common.iter_results(args.results):
        by_item[r["item_id"]][r["condition"]] = r

    jpath = Path(args.judgments)
    if not jpath.exists():
        print("Nessun file di giudizi. Esegui prima run_judge.py.")
        return
    judgments = [json.loads(l) for l in jpath.read_text(encoding="utf-8").splitlines() if l.strip()]

    # 1. bias di lunghezza
    print("=== BIAS DI LUNGHEZZA (win_A ~ Δlunghezza output) ===")
    deltas, wins = [], []
    for j in judgments:
        if j["winner"] == "tie":
            continue
        conds = by_item.get(j["item_id"], {})
        if "A" not in conds or j["right"] not in conds:
            continue
        len_a = len(conds["A"]["output"])
        len_o = len(conds[j["right"]]["output"])
        deltas.append(len_a - len_o)
        wins.append(1 if j["winner"] == "A" else 0)
    logistic_length_bias(deltas, wins)
    if deltas:
        print(f"  Δlunghezza media (A - avversario): {np.mean(deltas):+.0f} caratteri "
              f"(il council tende a output piu' lunghi se >0)")

    # 2. position-bias
    print("\n=== POSITION-BIAS ===")
    pos1_wins = pos1_tot = 0
    for j in judgments:
        if j["winner"] == "tie":
            continue
        # 'swap' True => A era in posizione 2; vincitore in pos1 = right
        winner_pos1 = (j["winner"] == ("A" if not j["swap"] else j["right"]))
        pos1_wins += int(winner_pos1)
        pos1_tot += 1
    if pos1_tot:
        rate = pos1_wins / pos1_tot
        verdict = "SOSPETTO" if abs(rate - 0.5) > 0.1 else "ok"
        print(f"  vittorie della posizione 1: {pos1_wins}/{pos1_tot} = {rate:.0%} -> {verdict}")

    # 3. agreement tra giudici
    print("\n=== AGREEMENT GIUDICI ===")
    agree = total = 0
    for j in judgments:
        votes = list(j.get("votes", {}).values())
        if len(votes) >= 2:
            total += 1
            agree += int(len(set(votes)) == 1)
    if total:
        print(f"  unanimita': {agree}/{total} = {agree/total:.0%} "
              f"(bassa unanimita' = molto rumore di giudizio, alza il campione)")


if __name__ == "__main__":
    main()
