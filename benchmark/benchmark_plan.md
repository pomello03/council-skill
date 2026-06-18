# benchmark_plan.md — Pre-registrazione

> ⚠️ **Committa questo file PRIMA di vedere qualsiasi risposta.** È il singolo controllo
> anti-cherry-picking più importante: senza, ogni risultato è contestabile.
> Riempi i campi `<DA FISSARE>` e fai un commit dedicato prima del primo prompt.

## 1. Modelli e parametri (congelati)

| Ruolo | Model ID | Note |
|-------|----------|------|
| Council overlord | `claude-opus-4-8` | overlord della skill `/council` |
| Council worker | `claude-sonnet-4-6` | ×3, effort low/medium/high |
| Condizione B | `claude-opus-4-8` | single-shot |
| Condizione C | `claude-fable-5` | single-shot — ⚠️ **verifica che NON sia famiglia Claude** prima di trattarlo come outsider |
| Condizione D | `claude-opus-4-8` | self-consistency ×3 + sintesi (baseline a pari budget) |
| Giudice 1 | `gpt-4o` | fuori dalla famiglia Claude |
| Giudice 2 | `gemini-2.5-pro` | fuori dalla famiglia Claude |
| Giudice 3 (opz.) | `<DA FISSARE>` | tie-break |

- Versione/commit skill `/council`: `<DA FISSARE — git rev della repo council-skill>`
- Temperatura (tutte le condizioni): `0.7`
- `max_tokens` per condizione: `<DA FISSARE dopo il pilota>`
- Seed campionamento dataset: `<DA FISSARE>`

## 2. Definizione operativa di "migliore"

- Task **verificabili** → ground truth (accuracy esatta / Pass@1 / exact-match). Nessun LLM-judge.
- Task **soggettivi** → rubrica 4 dimensioni (1–5), pesi pre-registrati:
  - Accuratezza fattuale: **40%**
  - Completezza: **20%**
  - Qualità del ragionamento: **20%**
  - Utilità pratica (usabile senza rielaborazione): **20%**

## 3. Dataset — matrice 2×2 (riempi ogni cella, no selezione discrezionale)

| | Verificabile | Soggettivo |
|---|---|---|
| Convergente | MATH/GSM8K, HumanEval/MBPP, QA fattuale | naming, riscrittura, micro-design |
| Divergente | refactoring con metrica oggettiva | strategia, trade-off architetturali, analisi rischio |

- Item per cella: **40** per concludere (~160 totali) · **8–10** solo come pilota dichiarato non conclusivo.
- Quota auto-verificabile target: **≥ 40%**.
- Trick question (falsi presupposti) incluse: **5–8** (misurano l'auto-correzione dell'overlord).
- Provenienza item verificabili: campionamento casuale con seed fisso da benchmark pubblici (no hand-pick).
- Provenienza item soggettivi: raccolti da log/uso reale **prima** del benchmark.

## 4. Condizioni e parità di budget

Quattro condizioni per item: **A** = `/council` · **B** = Opus single-shot · **C** = Fable single-shot · **D** = Opus self-consistency ×3 + sintesi.

Regime di parità (scegli e documenta — meglio riportare entrambi):
- [ ] Parità di **output**: `max_tokens` di B/C = output finale del council.
- [x] Parità di **costo totale**: budget di B/C/D = input+output totali del council. ← decisione primaria.

> Confronta SEMPRE il council contro **D**: isola il valore delle lenti diverse dal banale "campionare 3 volte".

## 5. Difesa del giudizio

- Giudice: **ensemble** GPT-4o + Gemini 2.5 Pro (mai Opus né Fable). Tieni i verdetti dove ≥2 concordano.
- Blind: etichette "Sistema X/Y/Z" rimescolate per ogni item.
- Position-bias: gira un sottocampione a ordine invertito e correggi.
- Anti-lunghezza: rubrica che premia densità / penalizza padding + diagnostica `win ~ Δlunghezza`.
- Human spot-check: 10–15% degli item.

## 6. Metriche

Qualità: accuracy (ground truth), win-rate pairwise (vs B/C/D), Bradley-Terry/Elo.
Costo: token totali, latenza wall-clock, qualità-per-token, ROI = `(win_rate−0.5)×2 / (token_council/token_single)`.

## 7. Soglie decisionali (congelate)

- Council **migliore**: win-rate > 55% **e** p < 0.05 **e** Cohen's d > 0.3 **e** vantaggio regge contro D.
- **Parità**: win-rate 45–55% o p ≥ 0.05.
- Council **peggiore**: win-rate < 45% con p < 0.05.

Reporting: IC di Wilson sui win-rate, bootstrap sugli score continui, effect size. **Verdetti per cella, mai aggregati.**

## 8. Potenza statistica (aspettative oneste)

- ~250–400 confronti per potenza 0.8 a α=0.05 con effetto atteso 55% vs 50%.
- ~150 item → rileva ±10pp con potenza ~0.8 (direzione, non claim forti).
- 30–50 item → IC Wilson ±13–18pp: **non conclusivo** sul braccio soggettivo; pilota go/no-go. Eccezione: task auto-verificabili.

---

**Firma pre-registrazione:** data `<DA FISSARE>` · commit `<DA FISSARE>`
