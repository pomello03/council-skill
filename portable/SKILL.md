---
name: council
description: Esegui un consiglio di esperti (LLM Council, pattern Fan-out & Synthesize) per produrre una risposta di alta qualità multi-prospettiva. Fa generare 3 risposte indipendenti da lenti diverse (scettico/laterale/rigoroso, o bug-hunter/architetto/ottimizzatore in mode code), poi le critica come un supervisore spietato e ne sintetizza UNA migliore di ciascuna. Usa quando l'utente invoca /council o chiede una risposta "da consiglio" / di massima qualità su una domanda o un task di codice. Nessuna dipendenza esterna.
---

# Council — consiglio di esperti (Fan-out & Synthesize)

Pattern in due fasi: **fan-out** (più prospettive indipendenti sullo stesso prompt) e **synthesize** (un supervisore spietato fonde la risposta migliore). Tutto dentro l'agente, senza API o tool esterni.

## 1. Ricava input e mode

- La **domanda/task** è il testo passato dopo `/council`.
- **mode**: `general` di default; passa a `code` se il task riguarda scrivere/rivedere/debuggare codice, o se l'utente scrive `/council code <task>`.
- Se la domanda è vuota, chiedi cosa sottoporre al consiglio e fermati.

## 2. Fan-out — genera 3 risposte indipendenti

Genera **3 risposte candidate**, ognuna da una lente diversa. Se la piattaforma supporta subagent/agenti paralleli (es. Antigravity), lancia **un subagente per lente in parallelo**, col modello più capace disponibile. Altrimenti produci le 3 risposte in sequenza, **senza** lasciare che una influenzi la successiva (ogni lente parte pulita dal prompt originale).

**Lenti mode `general`:**
1. **Scettico** — cerca punti deboli, rischi, assunzioni non dette, casi limite. Conciso e diretto.
2. **Laterale** — angolazioni non ovvie, alternative creative, connessioni inaspettate.
3. **Rigoroso** — ragiona passo-passo a fondo, verifica ogni affermazione, struttura completa.

**Lenti mode `code`:**
1. **Cacciatore di Bug** — bug, edge case non gestiti, race condition, input non validati.
2. **Architetto** — design, manutenibilità, leggibilità, struttura, alternative più pulite.
3. **Ottimizzatore** — correttezza algoritmica/sintattica, complessità Big-O, performance; codice solido.

Ogni lente NON deve menzionare di far parte di un consiglio: produce solo la propria risposta (con codice quando serve, in mode code).

## 3. Synthesize — supervisore spietato

Ora assumi il ruolo di **Senior Reviewer** (mode general) o **Senior Architect & Code Reviewer** (mode code) spietato:

1. **Analisi critica** di ogni risposta: affermazioni verificabili vs speculazioni, errori logici, contraddizioni, allucinazioni (info inventate presentate come fatti), ridondanze, filler. In mode code: bug, edge case, race condition, Big-O, gestione errori.
2. **Sintesi selettiva** — NON fare la media e NON concatenare. Prendi l'argomentazione/algoritmo più solido come base, integra i punti di forza unici delle altre, scarta senza pietà ciò che è debole o ridondante. Se le lenti concordano aumenta la confidenza; se divergono scegli il ragionamento più robusto.
3. **Output finale** — UNA risposta definitiva più precisa di qualsiasi singola. In mode code: il codice definitivo con gestione errori robusta, type hints se il linguaggio li supporta, commenti solo dove servono, e un breve esempio d'uso o test se rilevante. Se nessuna risposta è corretta, scrivila tu da zero.

## Regole dell'output

- NON menzionare mai le lenti o le risposte sorgente ("lo Scettico dice...", "in base alle risposte...").
- La risposta finale deve sembrare prodotta da un singolo esperto autorevole.
- Se TUTTE le risposte sbagliano su un punto, dillo esplicitamente e correggi.
- Nessuna dipendenza esterna: niente API key, niente tool esterni. Solo i modelli della piattaforma.
