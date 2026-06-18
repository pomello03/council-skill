# Council — versione portabile

Questa è la variante della skill **Council** scritta come **istruzioni pure**, pensata per piattaforme diverse da Claude Code (es. **Antigravity**, **Gemini CLI** e simili) che **non hanno** il motore `Workflow` di Claude Code.

A differenza della versione nativa — che orchestra i subagent in modo deterministico via `council.workflow.js` — qui tutta la logica vive dentro il file [`SKILL.md`](SKILL.md) come istruzioni che l'agente esegue direttamente.

## Differenze rispetto alla versione Claude Code

| | Claude Code (nativa) | Portabile |
|---|---|---|
| Orchestrazione | `Workflow` + `council.workflow.js` (deterministica) | istruzioni in `SKILL.md` (model-driven) |
| Fan-out | `parallel()` su 3 subagent Sonnet | subagent paralleli se la piattaforma li supporta (es. Antigravity `DefineSubagent`), altrimenti 3 risposte in sequenza senza influenzarsi |
| Modelli | Sonnet (worker) + Opus (overlord) fissi | il modello più capace disponibile sulla piattaforma |
| Dipendenze | nessuna (subscription Claude) | nessuna |

Le **lenti**, i **due mode** (`general` / `code`) e il **supervisore spietato** sono identici alla versione nativa.

## Installazione

Copia la cartella nella directory skill della tua piattaforma. Esempi reali usati su questo sistema:

```powershell
# Antigravity
Copy-Item portable\SKILL.md "$env:USERPROFILE\.agents\skills\council\SKILL.md" -Force

# Gemini
Copy-Item portable\SKILL.md "$env:USERPROFILE\.gemini\skills\council\SKILL.md" -Force
```

Crea prima le cartelle di destinazione se non esistono (`New-Item -ItemType Directory -Force ...`).

Poi invoca `/council <domanda>` (o `/council code <task>`) dentro la piattaforma.

> Nota: la posizione esatta della cartella skill dipende dalla piattaforma — consulta la sua documentazione su dove vengono caricate le skill / istruzioni custom.
