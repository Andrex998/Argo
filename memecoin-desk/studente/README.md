# Lo studente delle memecoin

Uno studente solo, con **10.000 $ finti** e libero arbitrio: sceglie lui cosa comprare,
quanto e come uscire. Gira nel progetto Supabase `argo-desk` accanto al vecchio desk, con
tabelle sue, senza toccare niente di quello che esiste. Solo paper trading: nessun ordine
reale.

Lo ha chiesto il proprietario il 2/12/2026: il vecchio desk aveva perso con tutte e dodici le
strategie, e bisognava cambiare approccio. Doveva anche sapere, quando è in profitto, quando
vendere, quanto vendere e quando lasciar correre «fino alla luna».

## Cosa cambia rispetto al vecchio desk

| Vecchio desk | Studente |
| --- | --- |
| Compra in automatico tutto quello che passa i filtri | Compra poco, solo con una tesi scritta |
| Uno stop e un obiettivo uguali per tutti | Un piano per ogni operazione, deciso prima di comprare |
| Vende tutto in una volta | Vende a gradini, e lascia correre l'ultima fetta col trailing |
| Conti da 1.000 $ | Un conto da 10.000 $, senza ricariche; sotto 2.000 $ è bocciato |

Il metro di paragone è il registro ombra del vecchio desk. Il 2/12 aveva 94.258 $ dei suoi
100.000 dopo 1.387 operazioni chiuse. Lo studente si giudica dopo almeno 50 operazioni chiuse.

## Come è fatto

- **Il corpo** (le funzioni SQL in `02-funzioni.sql`):
  - `studente_apply_orders()`, ogni minuto, esegue gli ordini scritti in `studente_ordini`;
  - `studente_exits()`, ogni 15 secondi, controlla le posizioni aperte con il prezzo di
    DexScreener ed esegue stop, gradini, trailing e uscite a tempo.
  - I conti dei costi sono quelli del vecchio desk: 2,25% di commissione a ogni lato,
    0,15 $ fissi, e l'impatto sulla pool.
- **Il cervello** (`PROCEDURA.md`): una sessione Claude, tre volte al giorno. Legge lo stato,
  cerca candidati, scrive gli ordini con il loro piano e tiene un diario.
- **Le tabelle** (`01-schema.sql`):
  - `studente_stato`: cassa, capitale e conteggi;
  - `studente_posizioni`: le posizioni, ognuna col suo piano;
  - `studente_ordini`: gli ordini del cervello;
  - `studente_equity`: la curva del capitale, una riga al minuto;
  - `studente_eventi`: ogni vendita, rifiuto, salto sospetto e il diario.
- **I lavori pianificati** (`03-cron.sql`): due lavori nuovi, `studente-apply` e
  `studente-exits`. Non toccano i cinque del vecchio desk.

Le regole del motore sono scritte in `PROCEDURA.md`, nella parte «I limiti del motore».

## Le prove

- `node memecoin-desk/studente/piano.test.mjs`: 43 prove della logica delle uscite.
- `bash memecoin-desk/studente/prova-sql.sh`: 64 prove delle funzioni SQL vere, su un
  PostgreSQL usa e getta con un DexScreener finto. Coprono acquisto, gradini, trailing, luna,
  salti sospetti, crollo, DexScreener giù, moneta sparita, ordini respinti, cambi di piano,
  vendite, uscita a tempo, pool vuota, scadenza, pausa, bocciatura e permessi. I numeri
  attesi sono quelli calcolati da `piano.mjs`.

Le prove SQL girano su PostgreSQL 16; Supabase usa il 17.11. Non sono ancora state
eseguite su Supabase.

## Come si accende

Serve una connessione a Supabase che possa scrivere: la sessione del 2/12 era in sola
lettura.

0. **Il timer del database deve funzionare.** Dalle 23:10 dell'1/12 pg_cron non gira più:
   nessun lavoro, nemmeno quelli del vecchio desk. Si rimette in moto riavviando il progetto
   dal pannello di Supabase. Verifica: in `cron.job_run_details` ci sono esecuzioni
   degli ultimi due minuti.
1. Applica `01-schema.sql` come migrazione `studente_memecoin_tabelle`.
2. Applica `02-funzioni.sql` come migrazione `studente_memecoin_funzioni`.
3. Prova a vuoto, senza ordini:
   - `select public.studente_prezzi(array['<un mint attivo di desk_tokens>']);` deve
     rispondere con prezzo e liquidità;
   - `select public.studente_apply_orders();` e `select public.studente_exits();` devono
     rispondere `"ok": true`.
4. Applica `03-cron.sql`: da qui il corpo gira da solo.
5. Crea la sessione programmata del cervello, tre volte al giorno, con il connettore
   Supabase in scrittura. Il messaggio: «Leggi `memecoin-desk/studente/PROCEDURA.md` e fai
   una sessione della Volpe».
6. Guarda la prima sessione: ordini scritti, eseguiti o respinti, diario.

## Come si torna indietro

- **Fermare lo studente:**
  `select cron.unschedule('studente-exits'); select cron.unschedule('studente-apply');`
  e disattiva la sessione programmata del cervello. Le posizioni restano dove sono, ferme.
- **Fermarlo insieme al vecchio desk:** `desk_state.paused = true` ferma anche lo studente.
- **Cancellare tutto** (solo se il proprietario lo chiede): togli i due lavori, poi le
  funzioni `studente_*` e le tabelle `studente_*`. Il vecchio desk non ne dipende.

## File

- `01-schema.sql`, `02-funzioni.sql`, `03-cron.sql`: le tre migrazioni, in quest'ordine.
- `piano.mjs` e `piano.test.mjs`: la logica delle uscite in JavaScript, con le sue prove.
- `prova-sql.sh`, `prova-sql-ambiente.sql`, `prova-sql.sql`: le prove sul database.
  `prova-sql-ambiente.sql` non va mai applicato su Supabase.
- `PROCEDURA.md`: come decide il cervello.
