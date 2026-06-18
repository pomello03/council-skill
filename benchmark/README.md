# benchmark/ — Misurare /council vs modelli single-shot

Scaffold eseguibile per testare se e quando la skill `/council` batte un modello singolo
(Opus 4.8, Fable 5) e a quale costo. Implementa il piano descritto qui sotto; il razionale
completo è in [`benchmark_plan.md`](benchmark_plan.md) (da pre-registrare PRIMA di iniziare).

## Le 4 condizioni

| | Cosa | Runner |
|---|---|---|
| **A** | `/council` (3 worker Sonnet + overlord Opus) | `runner/run_council.py` |
| **B** | Opus 4.8 single-shot | `runner/run_single.py --model claude-opus-4-8` |
| **C** | Fable 5 single-shot | `runner/run_single.py --model claude-fable-5` |
| **D** | Opus self-consistency ×3 + sintesi (baseline a pari budget) | `runner/run_baseline_sc.py` |

> La condizione **D** è quella da non saltare: senza, un risultato pro-council non distingue
> il valore delle lenti diverse dal banale "campionare 3 volte".

## Setup

```bash
cd benchmark
python -m venv .venv && .venv\Scripts\Activate.ps1   # Windows
pip install -r requirements.txt
cp config.example.json config.json                    # poi compila i campi
```

Variabili d'ambiente (API key dei provider):

```powershell
$env:ANTHROPIC_API_KEY = "..."   # condizioni B, C, D
$env:OPENAI_API_KEY    = "..."   # giudice GPT-4o
$env:GEMINI_API_KEY    = "..."   # giudice Gemini
```

La condizione **A** (`/council`) gira via Claude Code CLI in modalità headless (`claude -p`),
quindi usa l'abbonamento Claude Code, non l'API. Vedi `run_council.py` per i dettagli.

## Workflow

```bash
# 0. Pre-registra: compila benchmark_plan.md e fai un commit dedicato PRIMA di tutto.

# 1. Riempi i dataset (uno .jsonl per cella della matrice 2x2). Esempi in dataset/.

# 2. Pilota (10 item): verifica gli script e misura il costo token reale del council
python runner/run_eval.py --dataset dataset/ --limit 10 --out results/raw

# 3. Run completo (tutte le condizioni A/B/C/D su tutti gli item)
python runner/run_eval.py --dataset dataset/ --out results/raw

# 4. Giudizio dei task soggettivi (ensemble blind + randomizzato)
python runner/run_judge.py --results results/raw --out results/judgments.jsonl

# 5. Metriche + bias check
python analysis/compute_metrics.py --results results/raw --judgments results/judgments.jsonl
python analysis/bias_checks.py     --results results/raw --judgments results/judgments.jsonl
```

## Formato dataset (`dataset/*.jsonl`)

Una riga JSON per item:

```json
{"id": "math_001", "category": "convergente_verificabile", "prompt": "Quanto fa ...?", "ground_truth": "42", "mode": "general"}
{"id": "arch_007", "category": "divergente_soggettivo", "prompt": "Progetta ...", "rubric": "default", "mode": "code"}
```

- `category` ∈ {`convergente_verificabile`, `convergente_soggettivo`, `divergente_verificabile`, `divergente_soggettivo`}.
- `ground_truth` presente → grading automatico (no LLM-judge). Assente → va all'ensemble di giudici.
- `mode` ∈ {`general`, `code`} → passato a `/council`.

## Output

- `results/raw/{id}__{condition}.json` — output, token (in/out), latenza per ogni (item, condizione).
- `results/judgments.jsonl` — verdetti pairwise blind dell'ensemble.
- `analysis/` stampa: accuracy per cella, win-rate + IC Wilson, Bradley-Terry, qualità-per-token,
  e i bias check (lunghezza→win, position-bias, agreement tra giudici).

## Costo indicativo

~150 item × 4 condizioni + giudici ≈ **$30–70** in API (la condizione A è a carico dell'abbonamento Claude Code).
Un pilota a 30 item costa pochi dollari e dice già se vale scalare.

> ⚠️ Gli script sono uno scaffold pragmatico: i punti che dipendono dall'ambiente reale
> (invocazione esatta del CLI `/council`, eventuali differenze di SDK) sono marcati con `# TODO`.
> Verifica i `model_id` reali in `config.json` prima del run — in particolare se Fable 5 è
> davvero un modello fuori dalla famiglia Claude.
