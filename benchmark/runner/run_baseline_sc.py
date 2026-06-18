"""Condizione D — Opus self-consistency x3 + sintesi (baseline a pari budget del council).

E' il controllo piu' diagnostico: isola il valore delle "lenti diverse" del council
dal banale beneficio di campionare 3 volte lo stesso modello. Stesso modello (Opus)
per i 3 campioni e per la sintesi, cosi' l'unica differenza rispetto al council e'
l'eterogeneita' worker (Sonnet, lenti) vs omogeneita'.

Uso:
    python runner/run_baseline_sc.py --dataset dataset/ --out results/raw
"""
from __future__ import annotations

import argparse

import common

SYNTH_PROMPT = (
    "Hai prodotto {n} risposte indipendenti allo stesso prompt utente. "
    "Analizzale criticamente, scarta cio' che e' debole o errato, e produci UNA "
    "risposta definitiva migliore di ciascuna. Non menzionare le risposte sorgente.\n\n"
    "## Prompt utente\n{question}\n\n## Risposte\n{answers}\n\n## Risposta definitiva"
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="dataset/")
    ap.add_argument("--out", default="results/raw")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args()

    cfg = common.load_config()
    model = cfg["models"]["condition_D"]
    n = cfg["params"]["self_consistency_n"]
    temp = cfg["params"]["temperature"]
    max_tokens = cfg["params"]["max_tokens"]
    items = common.load_dataset(args.dataset)
    if args.limit:
        items = items[: args.limit]
    client = common.anthropic_client()

    for it in items:
        if common.Result.exists(args.out, it["id"], "D"):
            continue
        ti_tot = to_tot = 0
        dt_tot = 0.0
        samples = []
        for _ in range(n):
            text, ti, to, dt = common.call_anthropic(
                client, model, it["prompt"], temperature=temp, max_tokens=max_tokens
            )
            samples.append(text)
            ti_tot += ti; to_tot += to; dt_tot += dt
        joined = "\n\n".join(f"--- Risposta #{i+1} ---\n{s}" for i, s in enumerate(samples))
        synth_prompt = SYNTH_PROMPT.format(n=n, question=it["prompt"], answers=joined)
        final, ti, to, dt = common.call_anthropic(
            client, model, synth_prompt, temperature=temp, max_tokens=max_tokens
        )
        ti_tot += ti; to_tot += to; dt_tot += dt
        common.Result(
            item_id=it["id"], condition="D", model=model, output=final,
            tokens_in=ti_tot, tokens_out=to_tot, latency_s=dt_tot,
            meta={"category": it["category"], "samples": n},
        ).save(args.out)
        print(f"[D] {it['id']}  {to_tot} tok out  {dt_tot:.1f}s")


if __name__ == "__main__":
    main()
