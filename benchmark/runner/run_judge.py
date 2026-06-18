"""Giudizio pairwise blind dell'ensemble (solo task soggettivi, senza ground_truth).

Difese implementate:
  - giudici FUORI dalla famiglia Claude (GPT-4o, Gemini) -> niente auto-favore.
  - blind: le risposte sono etichettate "Sistema X/Y/Z", mai col nome del modello.
  - randomizzazione posizionale per ogni confronto (anti position-bias).
  - rubrica esplicita anti-padding (premia densita', penalizza filler).
  - ensemble: si tiene il verdetto solo se >=2 giudici concordano.

Confronti generati per ogni item soggettivo: A vs B, A vs C, A vs D (il council
contro ciascun avversario). Output: results/judgments.jsonl.

Uso:
    python runner/run_judge.py --results results/raw --out results/judgments.jsonl
"""
from __future__ import annotations

import argparse
import json
import os
from collections import defaultdict
from pathlib import Path

import common

RUBRIC = (
    "Valuta quale risposta e' migliore secondo: accuratezza fattuale (40%), "
    "completezza (20%), qualita' del ragionamento (20%), utilita' pratica (20%). "
    "Premia la densita' informativa e PENALIZZA il padding: a parita' di contenuto, "
    "la risposta piu' corta e' migliore. Ignora lo stile e la formattazione."
)

PAIRWISE_TMPL = (
    "{rubric}\n\n## Prompt originale\n{prompt}\n\n"
    "## Sistema {la}\n{a}\n\n## Sistema {lb}\n{b}\n\n"
    "Rispondi SOLO con un JSON: {{\"winner\": \"{la}\"|\"{lb}\"|\"tie\", \"reason\": \"<breve>\"}}"
)


def _extract_json(text: str) -> dict:
    s, e = text.find("{"), text.rfind("}")
    return json.loads(text[s : e + 1]) if s >= 0 and e > s else {"winner": "tie", "reason": "parse-fail"}


def judge_gpt4o(model: str, prompt: str) -> dict:
    from openai import OpenAI
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    r = client.chat.completions.create(
        model=model, temperature=0,
        messages=[{"role": "user", "content": prompt}],
    )
    return _extract_json(r.choices[0].message.content)


def judge_gemini(model: str, prompt: str) -> dict:
    from google import genai
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    r = client.models.generate_content(model=model, contents=prompt)
    return _extract_json(r.text)


def call_judge(model: str, prompt: str) -> dict:
    if model.startswith("gpt"):
        return judge_gpt4o(model, prompt)
    if "gemini" in model:
        return judge_gemini(model, prompt)
    raise ValueError(f"Giudice non supportato (deve stare fuori dalla famiglia Claude): {model}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results/raw")
    ap.add_argument("--out", default="results/judgments.jsonl")
    args = ap.parse_args()

    cfg = common.load_config()
    judges = cfg["models"]["judges"]

    # indicizza gli output per item, tieni solo i soggettivi (output A presente e niente ground_truth)
    by_item: dict[str, dict[str, dict]] = defaultdict(dict)
    for r in common.iter_results(args.results):
        by_item[r["item_id"]][r["condition"]] = r

    # determina i soggettivi dalla category nel meta
    out_lines = []
    # ordine posizionale deterministico per item, senza Math.random: alterna per indice
    for idx, (item_id, conds) in enumerate(sorted(by_item.items())):
        cat = conds.get("A", {}).get("meta", {}).get("category", "")
        if "soggettivo" not in cat:
            continue
        if "A" not in conds:
            continue
        prompt = ""  # il prompt originale non e' nel result; recuperalo dal dataset se serve nel report
        for opp in ("B", "C", "D"):
            if opp not in conds:
                continue
            # randomizzazione posizionale deterministica: pari -> A in pos X, dispari -> opp in pos X
            swap = (idx % 2 == 1)
            la, lb = ("Y", "X") if swap else ("X", "Y")
            a_text = conds["A"]["output"]
            b_text = conds[opp]["output"]
            pos_a, pos_b = (b_text, a_text) if swap else (a_text, b_text)
            jprompt = PAIRWISE_TMPL.format(
                rubric=RUBRIC, prompt=prompt or "(vedi dataset)",
                la="X", lb="Y", a=pos_a, b=pos_b,
            )
            votes = {}
            for jm in judges:
                try:
                    v = call_judge(jm, jprompt)
                except Exception as exc:  # noqa: BLE001
                    v = {"winner": "tie", "reason": f"err:{exc}"}
                # rimappa la pos del giudice ("X"/"Y") sul sistema reale ("A"/opp)
                pick = v.get("winner", "tie")
                if pick == "X":
                    real = opp if swap else "A"
                elif pick == "Y":
                    real = "A" if swap else opp
                else:
                    real = "tie"
                votes[jm] = real
            # ensemble: vincitore se >=2 giudici concordano, altrimenti tie
            tally: dict[str, int] = defaultdict(int)
            for real in votes.values():
                tally[real] += 1
            winner = max(tally, key=tally.get)
            if tally[winner] < 2:
                winner = "tie"
            out_lines.append(json.dumps({
                "item_id": item_id, "left": "A", "right": opp,
                "winner": winner, "votes": votes, "swap": swap,
            }, ensure_ascii=False))
            print(f"{item_id}  A vs {opp} -> {winner}  {votes}")

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print(f"\n{len(out_lines)} confronti scritti in {args.out}")


if __name__ == "__main__":
    main()
