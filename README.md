# 🏛️ Council — LLM Council nativo per Claude Code

> Un **consiglio di esperti** dentro Claude Code: 3 worker **Sonnet** rispondono in parallelo con prospettive diverse, poi un overlord **Opus** li critica e ne sintetizza UNA risposta migliore di ciascuna. **Zero API esterne, zero carta di credito, zero setup** — usa solo l'abbonamento Claude.

Council implementa il pattern **"Fan-out & Synthesize"** (noto come *LLM Council*) come **skill nativa di Claude Code**. Invece di affidarti a una singola risposta del modello, sottoponi la domanda a un piccolo consiglio di prospettive diverse e lasci che un supervisore spietato fonda il meglio di ciascuna.

```
                    /council <domanda>
                           │
          ┌────────────────┼────────────────┐
          ▼                ▼                ▼
   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
   │  Worker A   │  │  Worker B   │  │  Worker C   │
   │  Sonnet     │  │  Sonnet     │  │  Sonnet     │
   │ effort=low  │  │effort=medium│  │ effort=high │
   │  SCETTICO   │  │  LATERALE   │  │  RIGOROSO   │
   └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
          └────────────────┼────────────────┘
                           ▼
                  ┌───────────────────┐
                  │   Overlord Opus   │
                  │  effort = high    │
                  │ Senior Reviewer   │
                  │     spietato      │
                  └─────────┬─────────┘
                            ▼
                   Risposta definitiva
```

---

## ✨ Caratteristiche

- **Nativo in Claude Code** — gira interamente nel motore `Workflow` di Claude Code via subagent. Niente `.env`, niente API key, niente LiteLLM, niente subprocess.
- **Multi-prospettiva reale** — 3 worker indipendenti, ognuno con un *effort* e una *lente* diversa, danno all'overlord materiale eterogeneo da cui sintetizzare.
- **Sintesi spietata, non media** — l'overlord Opus non concatena né fa la media: prende l'argomentazione più solida come base, integra i punti di forza unici delle altre e scarta senza pietà ciò che è debole.
- **Due modalità** — `general` (domande/ragionamento) e `code` (review/scrittura/debug di codice da Senior Architect).
- **Costo trasparente** — solo i token del tuo abbonamento Claude. Nessuna carta, nessuna P.IVA, nessun provider esterno.
- **Versione portabile** — istruzioni equivalenti per piattaforme tipo Antigravity / Gemini, senza il motore Workflow (vedi [`portable/`](portable/)).

---

## 🚀 Installazione (Claude Code)

La skill è una cartella con due file. Va copiata in `~/.claude/skills/council/`.

### Windows (PowerShell)

```powershell
# Dalla root di questa repo, dopo averla clonata
$dest = "$env:USERPROFILE\.claude\skills\council"
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item "skills\council\*" $dest -Force
```

### macOS / Linux

```bash
dest="$HOME/.claude/skills/council"
mkdir -p "$dest"
cp skills/council/* "$dest/"
```

> ⚠️ **Importante:** il file `SKILL.md` contiene un percorso assoluto allo script Workflow:
> ```
> scriptPath: "C:\\Users\\<tuo-utente>\\.claude\\skills\\council\\council.workflow.js"
> ```
> Dopo l'installazione **modifica quel percorso** con la posizione reale sul tuo sistema (su macOS/Linux sarà qualcosa come `/Users/<tuo-utente>/.claude/skills/council/council.workflow.js`).

Riavvia Claude Code (o ricarica le skill) e la skill `council` sarà disponibile.

---

## 💡 Uso

Invoca la skill con lo slash command, passando la domanda o il task:

```
/council Conviene usare un message queue o chiamate HTTP sincrone per il mio microservizio?
```

### Mode `code`

Per task di programmazione (scrivere, rivedere, debuggare codice) usa il prefisso `code`:

```
/council code Scrivi una funzione Python thread-safe che fa il rate-limiting con sliding window
```

In mode `code` le lenti diventano **Cacciatore di Bug / Architetto / Ottimizzatore** e il supervisore è un **Senior Architect** che produce il codice definitivo (con gestione errori, type hints, ed eventuale esempio d'uso).

Se invochi `/council` senza testo, la skill ti chiede cosa sottoporre al consiglio.

---

## 🧠 Come funziona

| Fase | Chi | Cosa fa |
|------|-----|---------|
| **1. Consiglio** | 3× **Sonnet** (effort `low`/`medium`/`high`) | Rispondono in parallelo allo stesso prompt, ognuno con una lente diversa. Nessuno sa degli altri. |
| **2. Sintesi** | 1× **Opus** (effort `high`) | Critica ogni risposta (fatti vs speculazioni, errori logici, allucinazioni, bug) e produce UNA risposta definitiva, senza meta-riferimenti ai worker. |

Tutta l'orchestrazione è **deterministica** dentro [`council.workflow.js`](skills/council/council.workflow.js): i worker partono insieme con `parallel()`, l'overlord riceve le loro risposte etichettate per effort, e il valore di ritorno del Workflow è la sintesi finale.

### Le lenti

**Mode `general`:**
- 🔴 **Scettico** (`low`) — punti deboli, rischi, assunzioni non dette, casi limite.
- 🟡 **Laterale** (`medium`) — angolazioni non ovvie, alternative creative, connessioni inaspettate.
- 🟢 **Rigoroso** (`high`) — ragionamento passo-passo a fondo, ogni affermazione verificata, struttura completa.

**Mode `code`:**
- 🔴 **Cacciatore di Bug** (`low`) — bug, edge case, race condition, input non validati.
- 🟡 **Architetto** (`medium`) — design, manutenibilità, leggibilità, alternative più pulite.
- 🟢 **Ottimizzatore** (`high`) — correttezza algoritmica/sintattica, Big-O, performance.

---

## 🛠️ Personalizzazione

Tutto si modifica in [`council.workflow.js`](skills/council/council.workflow.js):

- **Numero di worker / effort / lenti** → array `LENSES`.
- **Modello dei worker / overlord** → opzioni `model` nelle chiamate `agent()` (`'sonnet'`, `'opus'`, …).
- **Prompt del supervisore** → oggetto `SUPERVISOR_SYSTEM` e costante `REGOLE`.

Vuoi 5 worker invece di 3? Aggiungi voci all'array della lente. Vuoi che anche i worker usino Opus? Cambia `model: 'sonnet'` → `model: 'opus'` (più costoso in token).

---

## 🌍 Versione portabile (Antigravity / Gemini / altri)

La cartella [`portable/`](portable/) contiene una variante della skill scritta come **istruzioni pure**, senza dipendere dal motore `Workflow` di Claude Code. Funziona su piattaforme che hanno subagent paralleli (es. Antigravity) facendo fan-out reale, oppure in fallback genera le 3 prospettive in sequenza *senza farle influenzare a vicenda*. Stesse lenti, stesso supervisore spietato, stessi due mode.

Vedi [`portable/README.md`](portable/README.md) per l'installazione.

---

## 🧪 Benchmark — /council vale il costo?

La cartella [`benchmark/`](benchmark/) contiene uno **scaffold eseguibile** per misurare in modo rigoroso se e quando il council batte un modello singolo (Opus 4.8, Fable 5) e a quale costo. Non un benchmark-giocattolo: implementa pre-registrazione anti-cherry-picking, una matrice di task 2×2 (convergente/divergente × verificabile/soggettivo), e — punto chiave — confronta il council **anche contro Opus self-consistency ×3 a pari budget** (condizione D), per isolare il valore delle "lenti diverse" dal banale "campionare 3 volte".

Include: runner per le 4 condizioni (A=council, B/C=single-shot, D=baseline), un giudice **ensemble fuori dalla famiglia Claude** (GPT-4o + Gemini, blind + anti-position-bias), e analisi con win-rate + IC di Wilson, Bradley-Terry, qualità-per-token e diagnostiche di bias (lunghezza→win, agreement giudici).

Vedi [`benchmark/README.md`](benchmark/README.md) per l'esecuzione e [`benchmark/benchmark_plan.md`](benchmark/benchmark_plan.md) per la metodologia da pre-registrare.

## 📁 Struttura della repo

```
council-skill/
├── README.md                       # questo file
├── LICENSE
├── skills/
│   └── council/
│       ├── SKILL.md                # definizione skill Claude Code (slash command)
│       └── council.workflow.js     # orchestratore Workflow (fan-out + synthesize)
├── portable/
│   ├── SKILL.md                    # variante portabile (no Workflow engine)
│   └── README.md                   # come installarla su Antigravity/Gemini
├── benchmark/                      # scaffold per misurare /council vs modelli singoli
│   ├── benchmark_plan.md           # pre-registrazione (metodologia, soglie)
│   ├── README.md                   # come eseguire il benchmark
│   ├── config.example.json
│   ├── requirements.txt
│   ├── dataset/                    # matrice 2×2 di task (*.jsonl)
│   ├── runner/                     # condizioni A/B/C/D + giudice ensemble
│   └── analysis/                   # metriche + bias check
└── docs/
    └── ARCHITECTURE.md             # dettagli di design e razionale
```

---

## 📜 Background

Il pattern *LLM Council* (popolarizzato da Andrej Karpathy) mette più modelli a rispondere alla stessa domanda e poi fa fare a un modello "chairman" la sintesi. Le implementazioni classiche richiedono chiamate API a più provider (OpenAI, Google, …) — quindi carte di credito, API key e, fuori dagli USA, spesso muri di pagamento (profili aziendali, P.IVA, ecc.).

**Council** ottiene lo stesso risultato usando **solo i modelli che Claude Code ti dà già con l'abbonamento**: Sonnet per i worker, Opus per la sintesi. Niente costi extra, niente integrazioni esterne, niente attriti.

---

## 📄 Licenza

[MIT](LICENSE) — usala, modificala, condividila.
