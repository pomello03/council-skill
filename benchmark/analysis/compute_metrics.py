"""Metriche del benchmark: accuracy (ground truth), win-rate + IC Wilson,
Bradley-Terry, costo (token/latenza) e qualita'-per-token.

Verdetti riportati PER CELLA, mai solo aggregati (vedi benchmark_plan.md Fase 6).

Uso:
    python analysis/compute_metrics.py --results results/raw --judgments results/judgments.jsonl
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

from scipy.stats import norm

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "runner"))
import common  # noqa: E402


def wilson_ci(wins: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    """Intervallo di confidenza di Wilson per una proporzione (p, lo, hi)."""
    if n == 0:
        return 0.0, 0.0, 0.0
    p = wins / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom
    half = z * ((p * (1 - p) / n + z**2 / (4 * n**2)) ** 0.5) / denom
    return p, center - half, center + half


def grade_ground_truth(output: str, gt: str) -> bool:
    """Grading automatico per item verificabili. Per il codice ('test:...') va
    eseguito il test in sandbox: qui marcato come TODO per sicurezza."""
    if gt.startswith("test:"):
        # TODO: esegui `output` + l'assert in un sandbox isolato (subprocess, timeout, no rete).
        # Non eseguito qui per non lanciare codice arbitrario in fase di analisi.
        return False
    # match numerico o testuale tollerante
    nums = re.findall(r"-?\d+(?:\.\d+)?", output)
    if re.fullmatch(r"-?\d+(?:\.\d+)?", gt.strip()):
        return any(abs(float(x) - float(gt)) < 1e-6 for x in nums)
    return gt.strip().lower() in output.lower()


def bradley_terry(pairs: list[tuple[int, int]], n_models: int) -> list[float] | None:
    """Stima i punteggi BT dai confronti (winner_idx, loser_idx). Serve 'choix'."""
    try:
        import choix
    except ImportError:
        return None
    if not pairs:
        return None
    return list(choix.ilsr_pairwise(n_models, pairs, alpha=0.01))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results/raw")
    ap.add_argument("--judgments", default="results/judgments.jsonl")
    args = ap.parse_args()

    by_item: dict[str, dict[str, dict]] = defaultdict(dict)
    for r in common.iter_results(args.results):
        by_item[r["item_id"]][r["condition"]] = r

    # carica il dataset per ground_truth e category
    ds = {it["id"]: it for it in common.load_dataset(Path(args.results).parent.parent / "dataset")}

    # --- accuracy su ground truth, per cella ---
    print("=== ACCURACY (ground truth, per cella) ===")
    acc = defaultdict(lambda: defaultdict(lambda: [0, 0]))  # cella -> cond -> [ok, tot]
    for item_id, conds in by_item.items():
        it = ds.get(item_id, {})
        gt = it.get("ground_truth")
        if not gt:
            continue
        cell = it.get("category", "?")
        for cond, r in conds.items():
            ok = grade_ground_truth(r["output"], gt)
            acc[cell][cond][0] += int(ok)
            acc[cell][cond][1] += 1
    for cell, conds in sorted(acc.items()):
        print(f"\n[{cell}]")
        for cond in ("A", "B", "C", "D"):
            if cond in conds:
                ok, tot = conds[cond]
                print(f"  {cond}: {ok}/{tot} = {ok/tot:.0%}" if tot else f"  {cond}: -")

    # --- win-rate pairwise (A vs B/C/D) dai giudizi, per cella ---
    print("\n=== WIN-RATE (A vs avversario, soggettivi) ===")
    jpath = Path(args.judgments)
    wins = defaultdict(lambda: defaultdict(lambda: [0, 0]))  # cella -> opp -> [A_win, decided]
    bt_pairs: dict[str, list] = defaultdict(list)
    cond_idx = {"A": 0, "B": 1, "C": 2, "D": 3}
    if jpath.exists():
        for line in jpath.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            j = json.loads(line)
            cell = ds.get(j["item_id"], {}).get("category", "?")
            opp = j["right"]
            if j["winner"] == "tie":
                continue
            wins[cell][opp][1] += 1
            if j["winner"] == "A":
                wins[cell][opp][0] += 1
                bt_pairs[cell].append((cond_idx["A"], cond_idx[opp]))
            else:
                bt_pairs[cell].append((cond_idx[opp], cond_idx["A"]))
        for cell, opps in sorted(wins.items()):
            print(f"\n[{cell}]")
            for opp, (w, n) in sorted(opps.items()):
                p, lo, hi = wilson_ci(w, n)
                z = (p - 0.5) / ((0.25 / n) ** 0.5) if n else 0
                pval = 2 * (1 - norm.cdf(abs(z)))
                print(f"  A vs {opp}: {w}/{n} = {p:.0%}  [Wilson {lo:.0%}-{hi:.0%}]  p={pval:.3f}")
    else:
        print("  (nessun file di giudizi: esegui run_judge.py)")

    # --- Bradley-Terry per cella ---
    print("\n=== BRADLEY-TERRY (forza relativa, per cella) ===")
    for cell, pairs in sorted(bt_pairs.items()):
        scores = bradley_terry(pairs, 4)
        if scores is None:
            print(f"  [{cell}] (installa 'choix' o nessun confronto)")
            continue
        ranking = sorted(zip("ABCD", scores), key=lambda x: -x[1])
        print(f"  [{cell}] " + "  ".join(f"{c}={s:+.2f}" for c, s in ranking))

    # --- costo e qualita'-per-token ---
    print("\n=== COSTO (medie per condizione) ===")
    cost = defaultdict(lambda: [0, 0, 0.0, 0])  # cond -> [tok_in, tok_out, lat, n]
    for conds in by_item.values():
        for cond, r in conds.items():
            cost[cond][0] += r["tokens_in"]
            cost[cond][1] += r["tokens_out"]
            cost[cond][2] += r["latency_s"]
            cost[cond][3] += 1
    for cond in ("A", "B", "C", "D"):
        if cond in cost:
            ti, to, lat, n = cost[cond]
            tot = (ti + to) / n if n else 0
            print(f"  {cond}: {tot:.0f} tok/item  ({to/n:.0f} out)  {lat/n:.1f}s/item")
    print("\nNota: qualita'-per-token = (accuracy o win-rate normalizzato) / token medi. "
          "Calcolala per cella incrociando le due tabelle sopra.")


if __name__ == "__main__":
    main()
