# Architettura di Council

Documento di design: come è costruita la skill, perché, e come modificarla in sicurezza.

## Il pattern: Fan-out & Synthesize

Council implementa il pattern **LLM Council**:

1. **Fan-out** — la stessa domanda viene posta a N "membri del consiglio" indipendenti, ciascuno con una prospettiva (lente) e un livello di sforzo (effort) diversi. Sono indipendenti: nessuno vede la risposta dell'altro, così l'output non collassa su un'unica linea di pensiero.
2. **Synthesize** — un "overlord" (chairman) riceve tutte le risposte, le critica come un reviewer spietato e produce **una** risposta migliore di ogni singola, scartando errori e ridondanze.

Il valore aggiunto rispetto a una singola chiamata è la **diversità strutturata** in fan-out + la **selezione critica** in synthesize.

## Scelte di modello

| Ruolo | Modello | Effort | Perché |
|-------|---------|--------|--------|
| Worker A | Sonnet | `low` | Lente scettica/bug-hunter: veloce, diretto, costo basso. |
| Worker B | Sonnet | `medium` | Lente laterale/architetto: bilanciato. |
| Worker C | Sonnet | `high` | Lente rigorosa/ottimizzatore: ragionamento profondo. |
| Overlord | **Opus** | `high` | La sintesi è il passo critico: serve il modello più capace per giudicare e fondere. |

Usare **Sonnet per i worker** tiene basso il costo del fan-out (3 chiamate), mentre l'unica chiamata Opus — quella che conta di più — fa la sintesi. È un compromesso costo/qualità deliberato: spendi i token Opus dove rendono di più.

Variare l'`effort` tra i worker (oltre alla lente) aumenta l'eterogeneità del materiale che l'overlord riceve, a parità di modello.

## Flusso nel codice

Vedi [`../skills/council/council.workflow.js`](../skills/council/council.workflow.js).

1. **Parsing args** — `args` può essere una stringa (la domanda, mode=`general`) o un oggetto `{ question, mode }`. Se la domanda è vuota → ritorno con errore.
2. **Selezione lenti** — `LENSES[MODE]` sceglie il set di 3 lenti (general o code).
3. **Fase "Consiglio"** — `parallel()` lancia i 3 worker insieme; ciascuno riceve l'intro del mode + la sua lente + il task. I risultati vengono raccolti con `.filter(Boolean)` (un worker che fallisce diventa `null` e viene scartato).
4. **Costruzione prompt overlord** — le risposte vengono numerate ed etichettate per effort, concatenate sotto il system prompt del supervisore (`SUPERVISOR_SYSTEM[MODE]` + `REGOLE`).
5. **Fase "Sintesi"** — una chiamata `agent()` a Opus produce la risposta definitiva, che è il valore di ritorno del Workflow.

## Le regole anti-leak

Il blocco `REGOLE` impone che la risposta finale **non** menzioni i worker sorgente ("la risposta A dice…") né usi meta-riferimenti ("in base alle risposte ricevute…"). L'output deve sembrare prodotto da un singolo esperto autorevole. Questo è ciò che distingue una vera sintesi da un riassunto incollato.

## Estendere

- **Più worker:** aggiungi voci agli array in `LENSES`. Il resto del codice è già generico sul numero (`answers.length`).
- **Modelli diversi:** cambia `model`/`effort` nelle chiamate `agent()`.
- **Nuovo mode:** aggiungi una chiave a `LENSES`, `WORKER_INTRO` e `SUPERVISOR_SYSTEM`, e mappa il trigger nel parsing del mode (in `SKILL.md` e nello script).

## Razionale: perché nativo e non multi-provider

Le implementazioni classiche di LLM Council chiamano più provider via API (OpenAI, Google, Anthropic…). Questo richiede API key, carte di credito e — fuori dagli USA — spesso muri burocratici (profili aziendali, P.IVA). Council evita tutto: usa **solo i modelli che l'abbonamento Claude Code mette già a disposizione** (Sonnet + Opus) tramite subagent nativi. La "diversità di provider" è sostituita dalla **diversità di lente + effort**, che per lo scopo del consiglio è sufficiente a generare prospettive distinte.
