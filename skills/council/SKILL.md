---
name: council
description: Esegui un consiglio di esperti (LLM Council) interamente dentro Claude Code, senza API esterne. Fa rispondere 3 worker Sonnet con effort e lenti diverse, poi un overlord Opus critica e sintetizza la risposta migliore. Supporta mode "general" e mode "code" (review/sintesi da Senior Architect). Usa quando l'utente invoca /council o vuole una risposta "da consiglio" multi-prospettiva di alta qualità su una domanda o un task di codice.
---

# Council — LLM Council nativo in Claude Code

Orchestratore "Fan-out & Synthesize" che usa **solo i modelli di Claude Code** (subscription), senza API key né provider esterni.

## Quando usarla

L'utente invoca `/council <domanda>`, oppure chiede esplicitamente una risposta "da consiglio", multi-prospettiva, o di massima qualità su una domanda/task non banale.

## Mode

- **general** (default): worker con lenti scettico/laterale/rigoroso, supervisore Senior Reviewer.
- **code**: worker con lenti cacciatore-di-bug/architetto/ottimizzatore, supervisore Senior Architect che produce il codice definitivo. Attiva il mode code quando il task riguarda scrivere/rivedere/debuggare codice, oppure quando l'utente scrive `/council code <task>` o `/council --code <task>`.

## Come eseguirla

1. **Ricava la domanda e il mode**: la domanda è il testo passato dopo `/council` (togliendo l'eventuale prefisso `code`/`--code`). Se è vuota, chiedi all'utente cosa sottoporre al consiglio e fermati.

2. **Lancia il Workflow**. Invoca lo strumento `Workflow` passando la domanda e il mode come `args`:

   ```
   Workflow({
     scriptPath: "C:\\Users\\<TUO-UTENTE>\\.claude\\skills\\council\\council.workflow.js",  // adatta al tuo path reale
     args: { question: "<la domanda/task dell'utente>", mode: "general" }   // oppure mode: "code"
   })
   ```

   Lo script fa partire in parallelo 3 worker **Sonnet** (effort `low`/`medium`/`high`, lenti diverse per mode) e poi un overlord **Opus** che li critica e produce una singola sintesi. Tutto deterministico nello script: non orchestrare i subagent a mano.

3. **Restituisci la sintesi**. Il valore di ritorno del Workflow è la risposta definitiva dell'overlord Opus. Presentala come risposta finale, senza meta-commenti sui singoli worker.

## Note

- Costo: solo token dell'abbonamento Claude. Nessuna carta, API key o setup esterno.
- Per modificare il consiglio (numero worker, effort, lenti, prompt) edita `council.workflow.js`.
