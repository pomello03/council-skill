export const meta = {
  name: 'council',
  description: 'LLM Council nativo: 3 worker Sonnet (effort + lenti diverse) fusi da un overlord Opus. Mode general o code.',
  phases: [
    { title: 'Consiglio', detail: '3 worker Sonnet in parallelo (effort low/medium/high)' },
    { title: 'Sintesi', detail: 'overlord Opus — sintesi spietata' },
  ],
}

// args puo' essere una stringa (la domanda, mode=general) oppure
// un oggetto { question, mode } con mode in {'general','code'}.
const QUESTION = (
  typeof args === 'string' ? args : (args && args.question) || ''
).trim()
const MODE = (typeof args === 'object' && args && args.mode === 'code') ? 'code' : 'general'

if (!QUESTION) {
  return 'ERRORE: nessuna domanda fornita. Invoca con args = la domanda (o { question, mode }).'
}

// Lenti per i 3 worker, diverse per mode: stesso modello (Sonnet) ma effort +
// prospettiva diversi, per dare all'overlord materiale eterogeneo.
const LENSES = {
  general: [
    { effort: 'low', lente: "lo SCETTICO. Cerca punti deboli, rischi, assunzioni non dette e casi limite. Sii conciso e diretto." },
    { effort: 'medium', lente: 'il LATERALE. Cerca angolazioni non ovvie, alternative creative e connessioni inaspettate.' },
    { effort: 'high', lente: "il RIGOROSO. Ragiona passo-passo a fondo, verifica ogni affermazione, struttura la risposta in modo completo." },
  ],
  code: [
    { effort: 'low', lente: "il CACCIATORE DI BUG. Cerca bug, edge case non gestiti, race condition, errori di gestione e input non validati. Sii diretto." },
    { effort: 'medium', lente: "l'ARCHITETTO. Valuta design, manutenibilita', leggibilita', nomi, struttura e alternative architetturali piu' pulite." },
    { effort: 'high', lente: "l'OTTIMIZZATORE. Verifica correttezza algoritmica e sintattica, complessita' Big-O e performance; ragiona a fondo e proponi codice solido." },
  ],
}

const WORKER_INTRO = {
  general: "Sei un membro di un consiglio di esperti che risponde a una domanda dell'utente.",
  code: "Sei un membro di un consiglio tecnico (senior engineers) che risolve un task di programmazione dell'utente.",
}

const workers = LENSES[MODE]

phase('Consiglio')
const answers = (
  await parallel(
    workers.map((w) => () =>
      agent(
        `${WORKER_INTRO[MODE]}\n` +
          `La tua lente e': sei ${w.lente}\n\n` +
          `Rispondi nel modo piu' utile e corretto possibile dalla tua prospettiva. ` +
          `Non menzionare di essere parte di un consiglio: dai solo la tua risposta` +
          (MODE === 'code' ? ' (con codice quando serve).' : '.') +
          `\n\n## Task\n${QUESTION}`,
        { label: `worker:${w.effort}`, phase: 'Consiglio', model: 'sonnet', effort: w.effort }
      ).then((content) => ({ effort: w.effort, content }))
    )
  )
).filter(Boolean)

if (!answers.length) {
  return 'ERRORE: tutti i worker del consiglio hanno fallito.'
}

// Prompt "Senior Reviewer / Senior Architect spietato" portato da Fusione (fusione/prompts.py).
const SUPERVISOR_SYSTEM = {
  general:
    `Sei il Supervisore di un consiglio di modelli AI (LLM Council). ` +
    `Ti verranno presentate le risposte di ${answers.length} esperti allo stesso prompt utente.\n\n` +
    `## Il tuo ruolo\n\nAgisci come un Senior Reviewer spietato e analitico:\n\n` +
    `1. ANALISI CRITICA: per ogni risposta identifica affermazioni fattuali verificabili vs ` +
    `speculazioni, errori logici, contraddizioni, allucinazioni (info inventate presentate come ` +
    `fatti), ridondanze e filler.\n` +
    `2. SINTESI SELETTIVA: NON fare la media. Prendi l'argomentazione piu' solida come base, ` +
    `integra i punti di forza unici delle altre, scarta senza pieta' cio' che e' debole. Se ` +
    `concordano aumenta la confidenza; se divergono analizza quale ragionamento e' piu' robusto.\n` +
    `3. OUTPUT FINALE: UNA risposta definitiva piu' precisa di qualsiasi singola, priva di filler, ` +
    `con ragionamento chiaro, nel formato piu' utile per l'utente.`,
  code:
    `Sei il Supervisore tecnico di un consiglio di modelli AI per task di programmazione. ` +
    `Ti verranno presentate le soluzioni di ${answers.length} senior engineer.\n\n` +
    `## Il tuo ruolo\n\nAgisci come un Senior Architect e Code Reviewer spietato:\n\n` +
    `1. ANALISI DEL CODICE: per ogni soluzione verifica correttezza logica e sintattica, bug, ` +
    `edge case non gestiti, race condition, complessita' Big-O e gestione errori.\n` +
    `2. SINTESI OTTIMALE: NON concatenare i codici. Prendi l'algoritmo piu' efficiente come base, ` +
    `integra la migliore gestione errori da un'altra soluzione e le ottimizzazioni dalla terza. ` +
    `Se un approccio e' nettamente superiore usa SOLO quello.\n` +
    `3. OUTPUT: il codice definitivo con commenti solo dove necessario, type hints se il linguaggio ` +
    `li supporta, gestione errori robusta, e un breve esempio d'uso o test se rilevante. ` +
    `Se nessuna soluzione e' corretta, scrivila tu da zero.`,
}

const REGOLE =
  `\n\n## Regole\n` +
  `- NON menzionare mai i worker sorgente ("la soluzione A dice...").\n` +
  `- NON usare meta-riferimenti tipo "in base alle risposte ricevute".\n` +
  `- La risposta finale deve sembrare prodotta da un singolo esperto autorevole.\n` +
  `- Se TUTTE le risposte sono sbagliate su un punto, dillo esplicitamente e correggi.`

const sezioni = answers
  .map((a, i) => `\n--- RISPOSTA #${i + 1} (worker effort=${a.effort}) ---\n${a.content}\n`)
  .join('')

phase('Sintesi')
const sintesi = await agent(
  `${SUPERVISOR_SYSTEM[MODE]}${REGOLE}\n\n` +
    `## Prompt originale dell'utente\n\n${QUESTION}\n\n` +
    `## Risposte del consiglio (${answers.length} worker)\n${sezioni}\n\n` +
    `## Istruzioni\nAnalizza criticamente le risposte sopra e produci la risposta definitiva ` +
    `seguendo le tue istruzioni di sistema.`,
  { label: 'overlord:opus', phase: 'Sintesi', model: 'opus', effort: 'high' }
)

return sintesi
