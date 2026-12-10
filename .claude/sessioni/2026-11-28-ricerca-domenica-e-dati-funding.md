# Sessione: 2026-11-28 — ricerca della domenica, studio degli eventi, dati del funding

**Branch:** claude/beautiful-feynman-6mv3m5
**Ultimo commit:** 45e2e55 feat(crypto-school): the office PC saves the open interest every hour, without Claude

Questa sessione continua quella salvata in
`.claude/sessioni/2026-11-28-stato-scuole-e-limiti-uso.md`: per il quadro generale (desk,
scuole, pagine, attività programmate) leggi anche quel file.

## Cosa stiamo costruendo

ARGO è il progetto di trading del proprietario. La Scuola Cripto è una classe di otto agenti
IA che si allenano con soldi finti su prezzi veri di BingX. Il proprietario vuole che gli
agenti ragionino in modo indipendente, facciano le loro ricerche e, solo dopo mesi di numeri
verificati, che il metodo diventi uno strumento per guadagnare davvero. La decisione sui
soldi veri resta sua.

In questa sessione: correzioni al campus, una giornata di ricerca settimanale per gli
agenti, uno strumento per misurare l'effetto delle notizie sui prezzi, e la correzione di un
difetto nei dati del funding.

## Cosa funziona (con le prove)

- **Pagina Scuola Cripto, versione 6, pubblicata e privata:**
  https://claude.ai/artifact/WEB5jaWNy37UBRKYuscQne
  - Quattro correzioni al campus (commit fa4759a):
    - la riga di stato non dice più «riunione in corso» senza un segnale di diretta;
    - aprendo la pagina a riunione iniziata gli agenti sono subito seduti (provato: dopo
      2,5 secondi tutti e otto fermi al tavolo);
    - i posti al bancone del caffè sono a 1,3 m;
    - ombra della visiera più leggera sul Guardiano.
  - Nuova sezione «La ricerca»: 5 controlli su 5 con un database finto, compreso testo
    ostile (non diventa codice né link).
- **Le prove della pagina ora sono nel repository:** `crypto-school/prove-pagina/`
  (`smoke.js`, `live.js`, `ricerca.js`). Si lanciano con `node`, dopo
  `npm i three@0.128.0 marked@4.3.0 dompurify@3.0.6` in quella cartella.
- **La ricerca della domenica è accesa:** attività «Scuola Cripto · ricerca»
  (trig_01SeFSGerXrvkwgWK1WZt457), ogni domenica alle 16:23 ora italiana, prima corsa il
  29/11. La procedura è `crypto-school/RICERCA.md`. È aggiunta all'elenco di fine trimestre
  (PROCEDURA.md §11, README, messaggio della riunione del mattino).
- **Lo studio degli eventi:** `crypto-school/eventi.py` e `eventi.json` (le decisioni della
  Fed dal 2023, dal sito della Fed). 6 prove passano.
- **Il conto sul passato:** `crypto-school/storia.py` rifà i quattro portafogli a regole
  sugli anni passati.
- **Il lettore del funding ripara o rifiuta i buchi:** `crypto-school/data.py`, 7 prove.
  Con i parametri della corsa di ogni giorno (ultimi 200 giorni) le 36 monete sono arrivate
  complete, senza errori, in 27 secondi.
- **Il salvataggio dell'open interest dal PC dell'ufficio** (`crypto-school/pc-ufficio/`,
  commit 45e2e55): ogni ora, al minuto 7, senza Claude. Lo script è stato provato dal
  container sul BingX vero (36 monete); l'utente ha confermato in chat il 28/11 che sul PC
  funziona tutto, compresa l'attività pianificata. I dati restano sul PC, in `dati/`.
- **Tutte le prove della scuola:** 61 su 61 (56 più le 5 del salvataggio) con
  `cd trading-desk && uv run --frozen pytest ../crypto-school/ -q`.
  Le 317 del trading desk non sono state rilanciate: il desk non è stato toccato.

## I numeri trovati (da non citare senza queste avvertenze)

**Le quattro regole su due anni** (dal 28/11/2024, 10.000 USDT, costi della scuola, funding
riparato, senza XRP, ATOM, AAVE e FTM che hanno ancora buchi):

| Agente | Finale | Anno 1 | Anno 2 | Perdita massima | Operazioni |
| --- | --- | --- | --- | --- | --- |
| Falco | 11.542 | −5,9% | +22,7% | −22,7% | 245 |
| Tartaruga | 9.898 | −1,3% | +0,3% | −2,7% | non contate |
| Spazzino | 10.524 | +2,6% | +2,5% | −1,9% | 230 |
| Ragioniere | 12.070 | +25,3% | −3,7% | −22,7% | 300 |

Le parti del risultato: Spazzino prezzo +766, funding −12, costi −231; Ragioniere prezzo
+2.823, funding +756, costi −1.509.

- Con i dati bucati il Ragioniere risultava a 19.061: **quel +90% era in gran parte un
  errore dei dati**. All'utente era stato dato il +90% (con l'avvertenza che non
  convinceva) e poi la correzione, nella stessa chat.
- Anche a 12.070 il guadagno del Ragioniere viene quasi quattro volte più dal prezzo che dal
  funding. La biblioteca (E08, «Cosa la smentirebbe») dice che in quel caso è una scommessa
  di direzione travestita, e che un netto negativo dopo il primo anno la boccia: l'anno 2 è
  a −3,7%. L'esame E08 completo (3 anni) non è stato fatto.
- È un solo passato, e alcune scelte (lo stop al 12% del Falco) sono state fatte guardando
  questi dati.

**Lo studio degli eventi** (dal 2023, BTC, ETH, SOL; 27 confronti):
- dopo le decisioni della Fed (31 casi): leggermente peggio del normale, non distinguibile
  dal caso;
- dopo un crollo di BTC del 5% o più (32 casi): nessun rimbalzo affidabile;
- dopo un rialzo di BTC del 5% o più (46 casi): BTC a 7 giorni +2,9% contro +0,85%, p = 0,03.
  Su 27 confronti uno così capita anche per fortuna.

## Cosa NON ha funzionato (e perché)

- **L'endpoint del funding di BingX sulla storia vecchia:** la stessa richiesta dà 0 righe e
  poi 90, senza errore. Gli ultimi 6-7 mesi arrivano completi (8 prove su 8). Per questo
  alcune monete restano fuori dai conti sul passato anche dopo 6 tentativi.
- **Spostare il motore fuori da Claude** (l'idea proposta all'utente come «punto 1») è meno
  utile di quanto detto in chat. Motivi verificati nel codice:
  - i portafogli a regole si rifanno ogni giorno dall'inizio, quindi un giorno saltato non
    perde niente;
  - `mark` controlla stop e target su tutte le candele orarie dall'ultimo controllo;
  - il database della pagina si scrive solo con `ArtifactData`, cioè da una sessione di
    Claude.

  In un giorno saltato si perdono solo le decisioni degli agenti di quel giorno e la
  **fotografia dell'open interest**, che BingX non conserva.
- **Le inquadrature di spalle nel campus:** non toccate. Il codice cerca già il viso di chi
  parla; serve un caso preciso dall'utente.

## Cosa non è ancora stato provato

- **La prima corsa vera della ricerca della domenica** (29/11 alle 16:23) e quanto consuma.
- **L'effetto a schermo** del bancone del caffè e della faccia del Guardiano: cambiati nel
  codice, non guardati.
- **L'esame E08 completo** del Ragioniere (3 anni, ribilanciamento nei 7 giorni, costi doppi).
- **I conti sul passato con più monete riparate:** rilanciare `storia.py` in un altro
  momento può recuperare XRP, ATOM, AAVE e FTM.

## Stato dei file

| File | Stato | Note |
|------|-------|------|
| crypto-school/pagina/scuola-cripto.html | finito | pubblicato v6; sezione «La ricerca», riga di stato corretta |
| crypto-school/pagina/campus/{life,people,world}.js | finito | pubblicati con la v5 |
| crypto-school/RICERCA.md | finito | la procedura della ricerca; mai girata dal vero |
| crypto-school/PROCEDURA.md | finito | il lunedì legge `ricerca/<ieri>`; otto attività a fine trimestre |
| crypto-school/data.py, test_data.py | finito | funding riparato o rifiutato, 7 prove |
| crypto-school/eventi.py, eventi.json, test_eventi.py | finito | 6 prove |
| crypto-school/storia.py | finito | senza prove proprie: usa le funzioni di `rules.py` |
| crypto-school/prove-pagina/ | finito | tre prove della pagina |
| trading-desk/, fx-school/, memecoin-desk/, argostudio/ | invariati | |

## Decisioni prese

- **Tutto resta in paper trading.** Nessun `DESK_MODE=live`, nessuna chiave, limiti di
  rischio invariati.
- **Una ricerca può cambiare il quaderno di un agente e proporre un'ipotesi, mai le regole o
  i limiti.** Il coraggio sta nelle idee, non nella dimensione degli ordini.
- **Le emozioni degli agenti sono la voce del personaggio** (`stato_d_animo`), come i
  pensieri del campus. All'utente è stato detto che non si può garantire che provino
  qualcosa.
- **Dati incompleti fermano i conti:** se un buco nel funding resta, il motore dà errore
  invece di calcolare. La riunione si fa lo stesso, senza ordini, come già previsto dalla
  procedura.
- **Niente lavori pesanti o multi-agente nei giorni di scuola** senza dire prima all'utente
  quanto pesano (regola della sessione precedente, rispettata qui: tutto fatto da una sola
  sessione).
- **OpenClaw:** l'utente ha chiesto se può servire. Risposta data: per ora no (vedi sotto).

## Problemi aperti e domande per l'utente

- **Quanto pesa la ricerca della domenica:** stima non misurata, tra una e due riunioni del
  mattino. Limiti: al massimo 26 ricerche sul web e 14 pagine lette. Se fa saltare il
  controllo della sera delle 20:41, abbassare i limiti o far ricercare tre agenti a turno.
- **Il Ragioniere:** va fatto l'esame E08 prima di fidarsi del suo portafoglio a regole.
- **Monetizzare con il prodotto** (la scuola come formazione o intrattenimento): proposto
  all'utente, nessuna decisione. Vendere segnali o consigli è un'attività regolata: serve un
  parere legale.
- **Crediti Higgsfield:** 0,98; rinnovo atteso intorno al 6/12, da confermare nell'app.
- **Non archiviare la chat vecchia** (session_01WVrQuMeJss5jp4rb7ivoVt): il promemoria del
  5/1/2027 è legato a quella.

## Prossimo passo esatto

Domenica 29/11, dopo le 17:30 italiane, controllare in modo leggero (solo letture con
`ArtifactData` e `list_triggers`) che siano riuscite: la riunione delle 06:47, la palestra
delle 11:13, il controllo della sera del 28/11 (`classe/sera`), il diario forex e la prima
ricerca (`ricerca/2026-11-29`). Guardare quanto è durata la corsa della ricerca e dirlo
all'utente in poche righe.

## Note su ambiente e configurazione

- **Modalità:** `DESK_MODE=paper`, mai `live` senza una richiesta esplicita in chat. I
  segreti stanno solo in `.env` (`ANTHROPIC_API_KEY`, `exchange_api_key`,
  `exchange_api_secret`: solo i nomi).
- **Le prove:**
  - `cd trading-desk && uv run --frozen pytest ../crypto-school/ -q` (61);
  - `cd trading-desk && uv run --frozen pytest` (317, non rilanciate oggi).
- **Gli strumenti nuovi,** da lanciare da `trading-desk/`:
  - `uv run --frozen python ../crypto-school/storia.py 2024-11-28 out.json`
  - `uv run --frozen python ../crypto-school/eventi.py ../crypto-school/eventi.json 2023-01-01 BTC ETH SOL`
- **Le attività programmate** (ora italiana): riunione 06:47; forex 08:23; sentinella 09:13 e
  21:13; palestra la domenica 11:13; recuperi 13:17 e 18:17; recupero forex 15:41; ricerca
  la domenica 16:23; sera 20:41; revisione il 2 del mese 10:23; promemoria fusione il 14/12.
- **Per ripubblicare la pagina:** `url`, la pagina, e nella mappa `files` solo i file
  cambiati; le capacità restano
  `{"db":{"rules":[{"path":"","read":"view","write":"owner"}]},"sample":{}}`.
- **Rete del container:** `cdnjs.cloudflare.com` e `jsdelivr` sono bloccati (le prove della
  pagina usano le librerie di `npm`); `open-api.bingx.com` e `www.federalreserve.gov`
  rispondono.

## Aggiornamento della notte tra il 28 e il 29/11 (leggi anche questo)

**Ultimo commit:** d45a272 feat(research): exam E12, the London breakout on gold, does not pass

- **Le corse della sera del 28/11 sono riuscite:** controllo della sera (per la prima volta,
  nessun allarme) e sentinella delle 21:13.
- **Open interest:** la sera era a −25% dalla mattina con BTC fermo (BTC da 693 a 455 milioni
  di dollari, TRX +167%). Non si sa ancora se è il fine settimana o rumore del dato di
  BingX: lo dirà il salvataggio orario del PC dell'ufficio. Se si ripete ogni sera, la
  soglia del −15% della «cascata» in `school.py` va rivista.
- **Sfida fuori registro del 28/11:** in `crypto-school/sfide/2026-11-28.json`. Sette
  agenti, due giri, circa 1,3 milioni di token. Promemoria il 7/12 alle 09:30 per la
  classifica sulla chiusura di BTC del 6/12.
- **Esame E12 (rottura di Londra sull'oro): non passa.** 1.020 operazioni dal 2020, −0,038 R
  a operazione, batte il 53% dei versi a caso. Codice in `trading-desk/research/london.py`
  (11 prove), esito in biblioteca e nelle note del Tecnico (`fx-school/allievi/tecnico.md`).
  L'oro si muove di più tra le 12 e le 16 UTC, non all'apertura di Londra.
- **Quanto pesa davvero una riunione** (misurato sul recupero del 28/11, sessione
  cse_01WVrQuMQC4AvUXkZFFGieBC): 4,10 dollari a prezzo di listino. Il 75% è la sessione
  principale (il Preside), che gira su Opus e fa 59 giri rileggendo ogni volta il contesto
  (5,3 milioni di token riletti). I 7 agenti su Sonnet sono il 25%. Quindi «agenti più
  leggeri» aiuta poco: le leve vere sono il modello delle attività programmate e il numero
  di giri del Preside.
- **Il modello delle attività programmate non si cambia senza una richiesta esplicita
  dell'utente:** gli è stato chiesto, in attesa di risposta.
- **Hook di sicurezza: non fatto, di proposito.** Il desk ha già un doppio blocco nel codice
  (servono sia `DESK_MODE=live` sia `--live`, `trading-desk/desk/cli.py`). Un file di
  impostazioni nuovo nel repository potrebbe chiedere un'approvazione alle sessioni
  programmate e fermare la scuola: va provato di giorno, prima su un'attività innocua.
- **Twelve Data:** 8 richieste al minuto. La chiave la mette il proxy: non passare `apikey`.

## Aggiornamento delle 01:30 del 29/11

- **E13 (inversione dopo la spazzata) e E14 (continuazione del trend) sull'oro: non passano.**
  Con E12 sono tre schemi su tre bocciati, 3.188 operazioni in tutto: nessuno batte il verso
  a caso (53%, 49%, 37%). Codice in `trading-desk/research/{london,sweep,continuation}.py`,
  23 prove; esiti in biblioteca e nelle note del Tecnico.
- **Oro e dollaro:** correlazione -0,32 nello stesso giorno, -0,001 dal giorno prima.
  Scritto in biblioteca e nelle note del Macro.
- **Procedura della riunione:** dal 29/11 chiede al Preside di raggruppare le operazioni
  indipendenti. Nessun modello è stato cambiato (l'utente non era sicuro). Il controllo delle
  17:30 misura se i giri scendono rispetto ai 59 del 28/11.
- **Non fatto:** il calendario di inflazione e lavoro americani. Il sito `www.bls.gov`
  risponde 403 dal container: serve una fonte delle date, o il permesso di rete.
- **Le candele dell'oro a 15 minuti** si riscaricano in circa 25 minuti (8 richieste al
  minuto): `uv run --frozen python research/london.py out.json cache.json`.

## Aggiornamento delle 01:35 del 29/11: esame E15, i quattro portafogli sugli anni mai visti

- **Codice:** `trading-desk/research/unseen.py` (4 prove). Dati: perpetui di Binance dal sito
  pubblico `data.binance.vision`, 2020-2026, funding completo. Si riscarica in 2 minuti.
- **Falco: passa.** 10.000 -> 45.493 dal 2021 a ottobre 2026; periodo mai visto (2021 -
  9/2023) +66,7% con calo massimo 14,7%; positivo in ogni anno solare.
- **Spazzino (E10): non passa. Ragioniere (E08): non passa** (il carry è vero, 40% del lordo
  viene dal funding, ma quasi tutto il guadagno è del 2021). **Tartaruga:** passa il criterio
  ma rende +8% in sei anni.
- **ATTENZIONE, punto più importante della notte:** il Falco dipende dall'exchange dei dati.
  Stesso periodo (28/11/2024 - 31/10/2026): su Binance +101%, su BingX +6%; solo 67
  operazioni su circa 250 coincidono. La regola usa i picchi di volume, e i volumi sono
  diversi. La scuola legge BingX; il desk dei perpetui sul PC legge Bybit, mai misurato.
- **Reti dal container:** `fapi.binance.com` non raggiungibile, `api.bybit.com` 403;
  `data.binance.vision` sì (file giornalieri con circa un giorno di ritardo).
- **Prossimo passo proposto all'utente, non ancora deciso:** far leggere i segnali del Falco
  da Binance (serve aprire `fapi.binance.com` nell'ambiente, oppure usare i file giornalieri
  con un giorno di ritardo) e misurare la regola sui dati di Bybit dal PC dell'ufficio.
  Tocca i segnali di un portafoglio a regole: va spiegato all'utente prima di cambiare.

## Aggiornamento delle 02:10 del 29/11: il Falco della scuola legge Binance

- **Fatto, con il sì dell'utente:** dal commit 9ec41d3 il portafoglio a regole del Falco legge
  candele e volumi a 4 ore da Binance (`crypto-school/binance.py`,
  `data-api.binance.vision`, aggiunto agli indirizzi permessi dell'ambiente «argo»). Funding,
  portafogli a giudizio e prezzi della riunione restano su BingX. Se Binance non risponde il
  conto del giorno dà errore, senza tornare a BingX.
- **Provato dal vero:** `mark` e `day` completi in una cartella di prova, 94 secondi, 36
  monete, Falco a 10.000 con 0 operazioni dal 26/11 anche su Binance. 68 prove passano.
- **Da verificare al controllo delle 17:30:** che la riunione del 29/11 abbia `regole.json`
  con `fonte_falco` che cita Binance e nessun errore del motore.
- **Il desk dei perpetui sul PC legge ancora Bybit:** va deciso con l'utente se passarlo a
  Binance (`perps_exchange`, valore `binanceusdm`), e la regola va misurata sui dati di Bybit.
- **Post «Claude Code + TradingView» inviato dall'utente:** provare migliaia di varianti e
  tenere la migliore è il modo più sicuro di ingannarsi; da noi le varianti servono solo a
  controllare che i vicini di una regola già scelta reggano. Il resto (analisi all'IA,
  il grilletto all'uomo; un computer sempre acceso) lo facciamo già.

## Aggiornamento delle 07:45 del 29/11

- **La riunione del 29/11 è riuscita** (06:47-06:58), la prima con il Falco su Binance.
- **Esame E07-A (forza relativa come filtro sul Falco): non passa, per poco.** Su tutto il
  periodo batte il 96,9% degli scarti a caso, ma nel periodo mai visto l'89,1%. Le operazioni
  scartate fanno comunque +0,10 R: come filtro secco toglie guadagno. Ipotesi rimasta: usare
  la classifica per la dimensione. Codice `trading-desk/research/relative.py`, 6 prove.
- **I vicini dello stop del Falco:** 10% -> 47.520, 12% -> 45.493, 14% -> 41.708; tutti
  positivi in ogni anno. Il risultato non dipende dal valore esatto.
- **Proposta dell'Esaminatore** in `crypto-school/ESAMINATORE.md`: non attiva, da decidere.
- **Ricerca sul web** di regole con prove pubblicate: `trading-desk/research/ricerca-2026-11-29.md`.
- **Sfida del proprietario** scritta in `proposte/p-20261129-053000-gara` (gara, leva fino a
  10, scade il 6/12 alle 20:00 UTC, 1.000 punti a chi raddoppia). Il motore accetta UNA
  sola operazione per agente e i portafogli della gara sono da 10.000.
- **Pagina, versione 8:** sezioni nuove «La sfida» (la gara in corso) e «La tua prova
  sull'oro». La procedura ora rifà ogni mattina i conti delle gare aperte.
- **Prova personale sull'oro:** 2 lotti long XAU/USD su 10.000 finti, leva 1:100 ipotizzata;
  `fx-school/prova.py` (6 prove), documento `prova/oro`, attività «Prova personale sull'oro ·
  aggiornamento» (trig_01GrjP7UXMoAxrMBi99D5922) alle 08:37, 14:37 e 21:37 dal lunedì al
  sabato; si spegne da sola alla chiusura o dopo il 13/12. Si apre alla riapertura del
  mercato (29/11 alle 23:00 UTC). Sul passato dal 2023: chiusa dal broker entro 1 giorno nel
  33% dei casi, entro 5 nel 63%.
- **Persone cercate su richiesta:** Gianluigi Ventre (solo articoli promozionali, nessun
  rendiconto indipendente) e Harry Gunter (nessun risultato). Proposto all'utente di esportare
  il canale Telegram per contare i segnali.

## Aggiornamento delle 17:10 del 29/11: resoconto della domenica

- **Riunione del 29/11:** riuscita, 43 giri contro i 59 del 28/11 e 2,1 milioni di token
  riletti contro 5,3: raggruppare le operazioni ha funzionato. Ma è costata 5,70 dollari
  contro 4,10, perché le attività programmate ora girano con il modello Fable 5.2 (prima
  Opus 5.5), che costa di più a token. Cambiare il modello delle attività richiede una
  richiesta esplicita dell'utente.
- **Prima ricerca della domenica:** completa in circa 4 minuti, 3,64 dollari. Limite serio:
  molte pagine non si aprono dalla rete dell'ambiente, quindi quattro agenti su sei hanno
  letto solo i riassunti dei risultati di ricerca. Lo Scettico ha dato «non verificabile»
  al numero del Ragioniere.
- **Palestra del 29/11: fallita alle 11:13 per colpa della correzione sul funding** (il
  lettore severo si fermava su un buco di tre mesi nella storia vecchia di BingX). Corretto
  nel commit 1200799: la palestra tiene il tratto completo più recente di ogni moneta.
  Rilanciata a mano alle 17:03 (sessione cse_01WVrQuKNssnaPQVVeSiNoVF): da verificare.
- **Gara a leva del proprietario:** accettata, aperta fino al 6/12 alle 20:00 UTC. Tutti e
  quattro gli agenti hanno scelto di NON entrare (+10,3% per raddoppiare contro −9,5% per
  essere liquidati).
- **Prime 2 previsioni verificate, 2 giuste** (Spazzino al 72%, Cronista al 75%).
- **Prova personale sull'oro:** aperta alle 16:00 del 29/11 su richiesta dell'utente, a
  3.658,62 (prezzo indicativo: il mercato vero riapre a mezzanotte). Stop-out a 3.627,31.
- **Il promemoria delle 17:30 è stato cancellato:** il resoconto è stato fatto alle 17:10.

## Aggiornamento delle 19:00 del 29/11: la ricerca deve leggere le pagine

Il proprietario ha visto che nella prima ricerca gli agenti avevano letto quasi solo i
riassunti del motore di ricerca. Due cambi:

- **Rete dell'ambiente «argo».** Aggiunti 20 siti (approvati dal proprietario):
  quantpedia.com, www.ssrn.com, www.mdpi.com, www.cambridge.org, www.sciencedirect.com,
  onlinelibrary.wiley.com, link.springer.com, www.tandfonline.com, academic.oup.com,
  ideas.repec.org, www.cesifo.org, shura.shu.ac.uk, www.riksbank.se, acfr.aut.ac.nz,
  www.theblock.co, www.coindesk.com, cointelegraph.com, blog.bitmex.com, k33.com,
  en.wikipedia.org. Provati subito: rispondono quantpedia, cointelegraph, k33,
  cambridge, springer, repec, cesifo, shura, riksbank, wikipedia (più arxiv e nber, già
  aperti). Rifiutano i lettori automatici, anche con la rete aperta: ssrn, sciencedirect,
  wiley, tandfonline, oup, mdpi, theblock, acfr; coindesk risponde 429. Non chiesti:
  ssrn.com, www.bitmex.com, www.kaiko.com, research.birmingham.ac.uk.
- **`crypto-school/RICERCA.md`.** Ogni agente apre almeno 2 fonti (una studio o dati),
  ogni fonte ha `letta` e `prova` (una frase copiata dalla pagina), un numero preso da
  un riassunto va dichiarato e non regge un'ipotesi; limite salito da 2 a 5 pagine a
  testa, lo Scettico da 2 a 3 e deve aprire la pagina. La pagina mostra accanto a ogni
  fonte «letta alla fonte» o «solo il riassunto».

Vale dalla ricerca di domenica 6/12 (16:23). Costo stimato, non misurato: tra una volta
e mezza e il doppio dei 3,64 dollari della prima. Da misurare dopo il 6/12.

La palestra del 29/11, rilanciata a mano dopo la correzione del funding, è `completo`.

## Aggiornamento delle 19:15 del 29/11: ricerca rifatta leggendo le pagine

Il proprietario ha scritto «rifalla». Com'è andata:

- **Primo lancio a vuoto (0,80 $).** Il lancio a mano con una nota allegata non ha
  funzionato: la sessione si è fermata perché la ricerca era «completo» e non ha seguito
  la nota. Per questo `RICERCA.md` ha ora «Quando la ricerca si rifà»: si rifà solo se
  `ricerca/<oggi>` ha `rifare: true`, messo dalla chat del proprietario.
- **Secondo lancio riuscito (4,79 $, circa 5 minuti).** `ricerca/2026-11-29` è alla
  versione 3, `completo`, senza `rifare`. 9 fonti lette alla pagina con la prova: Falco 2,
  Ragioniere 2, Guardiano 2, Cronista 2, Spazzino 1, Tartaruga 0. Scettico: la ricerca
  del Ragioniere «regge» (fonti riaperte). Ipotesi rimaste: Guardiano («Normale a 7
  giorni: frequenza reale delle soglie»), Ragioniere, Falco; il Cronista l'ha ritirata.
- **Altri 6 siti aperti** dopo la ricerca (approvati): www.abfer.org,
  www.schaeffersresearch.com, idp.springer.com, www.fxstreet.com, cryptoslate.com,
  www.notebookcheck.net. Rispondono i primi due; fxstreet, cryptoslate e notebookcheck
  rifiutano i lettori automatici. Gli agenti ora scrivono in `siti_chiusi` i siti che la
  rete non lascia aprire.
- Copia della ricerca del pomeriggio (può sparire):
  /tmp/claude-0/-home-user-Argo/42b83bdd-6021-5dae-a5de-ca816b70bbda/scratchpad/rifatta/prima.json

Da fare: dopo il 6/12 guardare il costo della ricerca; se Tartaruga e Spazzino restano
senza pagine lette, far riaprire i siti segnati in `siti_chiusi`.

## Aggiornamento delle 19:35 del 29/11: paginetta dell'oro a portata di mano

Il proprietario vuole la sua prova sull'oro sempre a portata di mano («secondo me l'oro
schizza a 3800»). Fatta una pagina a parte, piccola, stile terminale di trading:

- Pagina: https://claude.ai/artifact/BEG2ykr9cKmzfmS4CRdQhK («Prova sull'Oro», privata,
  fissata nella barra laterale). Sorgente: `fx-school/pagina-oro/prova-oro.html`.
  Database suo, documento `prova/oro`, uguale a quello della pagina della scuola più il
  campo `obiettivo: 3800`.
- L'attività «Prova personale sull'oro · aggiornamento» (trig_01GrjP7UXMoAxrMBi99D5922)
  ora aggiorna `prova/oro` in tutte e due le pagine e non tocca `storico` e `obiettivo`.
- L'operazione resta di 2 lotti (il proprietario ha scritto «lotto 1»: gli ho detto che
  sono 2 e non ho cambiato niente). Alle 19:27: prezzo 3.659,68, profitto +132,45 $.
  A 3.800 sarebbero +28.196 $; chiusura forzata a 3.627,31 (perdita circa 6.341 $).
- Nel ramo c'è anche il «terminale forex» fatto da un'altra chat
  (https://claude.ai/artifact/PjmsDNtCGKFRLuk6Bu6oVb, `fx-school/terminale*`): unito, non
  toccato. La proposta A/B di quella chat sul rischio del forex è ancora aperta.

## Aggiornamento delle 21:30 del 29/11: tre esami per l'ala forex, nessuno passa

Il proprietario ha chiesto se fare una scuola forex con tattiche diverse e poi «parti
approfonditamente». Schede scritte e salvate prima dei risultati (commit f5e0f4c), codice
`trading-desk/research/valute.py`, prove `tests/test_research_valute.py` (35).

- **E16 carry sui tassi** (8 valute, 2002-2026, ricarico del broker 1%): +9,4% in 24 anni,
  Sharpe 0,09, calo 39,3%, dal 2011 -16,8%. Non passa (6 criteri su 8 mancati).
- **E17 contro gli speculatori agli estremi** (CFTC, 7 valute e oro): -11,1%, batte il
  34,7% del caso, anche il contrario fa +1,1%. Non passa.
- **E18 trend a 12 mesi** (9 mercati; seconda e ultima prova della famiglia dopo E11):
  -1,3%, dal 2011 -26,6%. Non passa. Famiglia chiusa.
- Oro, senza voto: la regola del trend fa +42,8% dal 2008, restare sempre long con gli
  stessi pesi +80,8%.

Sei esami su valute e oro (E11-E14, E16-E18), nessuno promosso: l'ala forex entra il 5/1
senza portafoglio a regole. Avevo proposto il «trend lento» senza ricordare che E11
l'aveva già bocciato il 25/11: detto al proprietario.

Dati: cambi H.10 e tassi a 3 mesi da FRED, rapporti CFTC `deacot`, oro e SLV da Twelve
Data. I file scaricati stanno in `trading-desk/research/data/valute/` (non in git).
Seconda ondata possibile, solo se il proprietario la chiede: valore (cambio reale),
giorni delle banche centrali, effetti d'orario sui dati a 15 minuti.

## Aggiornamento delle 23:00 del 29/11: il Falco regge sullo spot di Binance; nasce l'agenda

**E19 (passa in tutte e tre le prove).** Scheda scritta prima (commit 9e346ba), codice
`trading-desk/research/dal_vivo.py`. Il Falco, senza cambiare la regola, dal 2021 a
ottobre 2026: perpetui di Binance 45.493 (riferimento E15); tutto spot 44.252; prezzi dei
perpetui con volumi dello spot 48.447; prezzi di BingX con volumi dello spot di Binance
19.152 contro 10.461 con i volumi di BingX. Conta da dove si leggono i volumi. Limiti: negli
anni mai visti calo del 25% (tetto 30%), 2021 negativo, molto del finale viene dal 2026.
- Il Falco della scuola (legge lo spot di Binance) è quindi la regola promossa.
- **Passo dopo, non ancora fatto:** far leggere al desk dell'ufficio i volumi dello spot di
  Binance, in paper, come opzione spenta finché il proprietario non la accende. Tocca i
  segnali del desk: va spiegato al proprietario prima del commit, con le prove.
- Cache (possono sparire): `binance-spot.pkl`, `binance.pkl`, `storia.json.pkl` nella
  cartella di lavoro della sessione.

**L'agenda.** Il proprietario: «più che guardare il passato dobbiamo apprendere dal
futuro... decidi tu». Fatto:
- `crypto-school/agenda.json`: riunioni di Fed (9/12, 27/1, 17/3), BCE (17/12, 4/2, 18/3),
  Banca d'Inghilterra (17/12, 4/2, 18/3), Banca del Giappone (18/12, 22/1) e PIL/PCE
  americani del 23/12, lette il 29/11 dalle pagine ufficiali. Mancano CPI e lavoro
  (www.bls.gov rifiuta i lettori automatici): le cerca il Cronista.
- `crypto-school/agenda.py` e `test_agenda.py`; `judgment.calibration` tiene a parte le
  previsioni con il campo `evento` (`eventi` e `senza_evento`).
- `PROCEDURA.md`: punto 3.10 (l'agenda), il Cronista scrive «Prima dell'evento» e «Dopo
  l'evento», ogni agente fa una previsione sull'evento di peso alto entro 3 giorni.
- Prima previsione sugli eventi attesa dal 6/12 (Fed del 9/12). Da controllare quel
  giorno che il verbale abbia il campo `agenda` e le previsioni il campo `evento`.
- Quando `da_aggiornare` diventa vero (a metà febbraio) l'agenda va riletta alle fonti.

## Aggiornamento delle 23:45 del 29/11: il desk può leggere i volumi dallo spot di Binance

Il proprietario ha scritto «ok desk» dopo la spiegazione. Fatto, con le prove scritte prima:
- `desk/market.py`: `binance_spot_klines` (solo il sito dei dati, data-api.binance.vision)
  e `SpotVolumePerps`, il mercato dei perpetui con il volume di ogni candela preso dallo
  spot di Binance. Cambia solo `candles`, quindi il picco di volume dello Scout. Prezzi,
  funding, open interest, uscite, dimensione, leva, stop e controlli di rischio: uguali.
- `desk/config.py`: `perps_volume_source`, `exchange` (di partenza) oppure `binance_spot`.
  Nel `.env` è `DESK_PERPS_VOLUME_SOURCE`. Un valore sbagliato ferma il desk all'avvio.
- Sicurezze: se a Binance manca l'ultima candela chiusa o non risponde, il desk aspetta
  e non apre; un volume impossibile ferma quella moneta; una moneta senza spot su Binance
  non dà segnali.
- `tests/test_spot_volume.py` (32 prove). Tutta la suite passa. Dal cloud il sito dei
  dati risponde e ha tutte le 34 monete del desk provate (HYPE, XMR, TAO, QNT, ENA, TON).
- **Non verificato:** se dal PC dell'ufficio quel sito si apre (il README dice «dal PC
  Binance non risponde», ma parlava dell'API normale e dei future). Il proprietario deve
  provare l'indirizzo del ping nel browser, aggiornare il codice e mettere la riga nel
  `.env`. Il desk resta in paper.
- Limiti: le 34 monete del desk non sono le 36 della scuola su cui è stato fatto E19; su
  Bybit la regola non è misurata.

## Aggiornamento delle 21:50 del 29/11 (ora italiana): dal PC Binance non si apre; esame E20 su Bybit

Nota sugli orari: gli aggiornamenti qui sopra segnati «23:00» e «23:45» portano l'ora
dell'orologio della macchina cloud, che è avanti di circa un'ora e mezza. L'ordine è giusto.

- Il proprietario ha aperto una sessione sul PC («Vai», session_01WVrQuNtywUNWEDMECPEeui,
  cartella Desktop\argo-1\argo-desk, non è un clone git) e ha dato il permesso a questa
  chat di scrivere alle sue sessioni sul PC (permesso definitivo: la chat ora funziona
  solo dai suoi dispositivi fidati).
- **Esito dal PC:** data-api.binance.vision non risponde (timeout nell'handshake TLS, come
  tutto Binance dal 18/11); Bybit risponde. L'opzione `DESK_PERPS_VOLUME_SOURCE` sul PC
  non si può accendere. Nessuna modifica fatta sul PC. Desk spot e perpetui accesi dal
  27/11, 0 posizioni aperte.
- **E20** (scheda nel commit 5143dad, prima dei risultati): il Falco sui dati di Bybit.
  (y) tutto Bybit = il desk com'è; (z) prezzi e funding di Bybit con i volumi dello spot
  di Binance (file `trading-desk/research/volumi_spot_binance.json.gz`, 3,3 MB). Codice
  `research/bybit_esame.py`, prove `tests/test_research_bybit_esame.py`. Collaudo nel
  cloud con i perpetui di Binance al posto di Bybit: ridà 45.493 e 48.447, i numeri noti.
- Mandato alla sessione «Vai» l'incarico di lanciarlo dal PC in una cartella temporanea e
  di rimandare il riassunto. **In attesa della risposta.** Poi: scrivere l'esito di E20 in
  `biblioteca.md`. Se (y) passa il PC resta com'è; se passa solo (z) serve portare i
  volumi di Binance al PC per un'altra strada, da decidere con il proprietario.
- Un promemoria programmato (trig_01SYf9KJJzjkzDroJ6SE5qHD, una volta sola) non si è
  potuto cancellare: quando arriva non c'è niente da fare.

## Aggiornamento delle 22:05 del 29/11 (ora italiana): E20 passa, il PC resta com'è

- **E20, lanciato dal PC** (sessione «Vai», cartella temporanea %TEMP%\argo-esame, commit
  05ae632, programma non modificato): (y) tutto Bybit 31.191 (mai visto +2,5% calo 27,7%;
  già usato +204,4%); (z) prezzi di Bybit con volumi dello spot di Binance 33.354 (mai
  visto +17,5% calo 29,2%; già usato +184,0%). Passano tutte e due, negli anni mai visti
  di misura. Esito scritto in `trading-desk/research/biblioteca.md`.
- **Decisione secondo la scheda:** sul PC non si cambia niente; niente «ponte» per i
  volumi di Binance. L'opzione resta nel codice, spenta.
- I messaggi dalla sessione sul PC verso questa chat vengono rifiutati: l'esito l'ho letto
  dai suoi eventi con list_events. La copia in %TEMP%\argo-esame si può cancellare.
- Limiti dei dati Bybit: candele di ETH, SOL e UNI che partono nel 2021; MATIC, RNDR e FTM
  solo dal nome nuovo (2024-2025).

**Prossimi appuntamenti:** riunione di domattina 06:47 (prima con l'agenda); 6/12 prime
previsioni sull'evento Fed del 9/12 e seconda ricerca della domenica con la lettura alla
fonte; 7/12 verifica della sfida del 28/11; aggiornamenti dell'oro alle 8:37, 14:37, 21:37.

## Aggiornamento delle 22:30 del 29/11 (ora italiana): il patto per i soldi veri

Il proprietario ha scelto «patto». File: `trading-desk/PATTO-SOLDI-VERI.md`. Le sue scelte:
500 € di partenza; 3 mesi e 50 operazioni chiuse in paper (non prima del 27/2/2027); stop
totale a -35% (325 €); Bybit, se il suo conto lo permette. Il patto elenca 7 condizioni
per partire e cosa manca oggi: il controllo «desk contro regola», la verifica del conto e
delle chiavi (la fa lui), l'esecuzione vera dei perpetui (oggi il desk sa solo simulare),
il commercialista. Nessun codice toccato. Il passaggio al vero resta possibile solo su
sua richiesta esplicita in chat, e il comando lo lancia lui.

## Aggiornamento delle 23:35 del 29/11 (ora italiana): l'oro con le taglie più piccole

- Il proprietario ha chiesto la prova in tempo reale e la mia analisi dell'oro. Risposte
  date: la pagina non può leggere prezzi da sola e l'aggiornamento ogni ora peserebbe
  troppo sul limite d'uso; per il tempo reale gli ho consigliato un conto demo di
  MetaTrader 5. Analisi sui dati: oro in discesa (massimo 5.595 il 29/1/2026, ora 3.655,
  sotto le medie a 20, 50 e 200 giorni), escursione di 80-100 $ al giorno contro una
  chiusura forzata a 31 $; negli ultimi 7 mesi una posizione così è stata chiusa prima
  dell'obiettivo l'89% delle volte entro 20 giorni, contro il 14% con 0,2 lotti.
- Su sua richiesta («aggiungilo») la prova segue anche 0,5 e 0,2 lotti: campo `confronti`
  in `fx-school/prove/oro-2026-11-29.json`, funzione `comparisons` in `fx-school/prova.py`
  (4 prove nuove), sezione «La stessa idea, con un'altra taglia» nella paginetta
  (versione 2). L'attività programmata dell'oro scrive anche `confronti` e si spegne solo
  quando tutte le taglie sono chiuse o dopo il 13/12.
- Alle 23:30: 2 lotti -880 $, 0,5 lotti -220 $, 0,2 lotti -88 $; prezzo 3.654,62.

## Aggiornamento delle 02:10 del 30/11 (ora italiana): l'oro di notte, la diretta e le uscite

- Alla riapertura l'oro è sceso a 3.647 (a 20 $ dalla chiusura forzata dei 2 lotti) e poi
  è salito fino a 3.704; alle 02:02 l'operazione era a +6.998 $.
- **Diretta ogni minuto:** provata con una sessione leggera a parte (modello piccolo,
  session_01WVrQuNeczhzd2rch1sKUnb). Ha fatto 5 aggiornamenti (01:56-02:00) e poi si è
  fermata; la sessione non è più raggiungibile da qui e non so perché. Le sue scritture
  nella pagina chiedevano un permesso al proprietario. Costo non misurato.
- **Le uscite scelte dal proprietario** (02:06): chiude in guadagno a 3.750, protezione a
  3.680, valide dalle 02:10 e controllate sulle candele da 5 minuti; se una candela le
  tocca tutte e due vale la protezione. Campo `uscite` in
  `fx-school/prove/oro-2026-11-29.json`, logica in `prova.mark`, `prova.series`
  (9 prove nuove). Le taglie di confronto restano senza uscite. Paginetta alla versione 3.
- I promemoria verso questa chat: quello di prova delle 01:53 non è arrivato. Dopo il
  permesso del 29/11 sera sembrano non funzionare più; la verifica della sfida del 7/12
  (trig_019hfHsWgqt1jpFTD6aPTm79) va fatta su richiesta del proprietario o rifatta come
  attività autonoma.

## Aggiornamento delle 03:20 del 2/12 (ora italiana): il colpo di convinzione

Il proprietario vuole che gli agenti calcolino la leva e alzino il rischio quando se la
sentono, anche per intuizione o per notizie: «devono avere la percezione di poter e dovere
rischiare». Spiegato prima del commit; ha risposto «colpo di convinzione» (preso come ok).
- `crypto-school/judgment.py`: un ordine con `"convinzione": {"perche", "leva_calcolata"}`
  può rischiare fino al 5% (costanti `CONVICTION_*`) con le posizioni fino a 5 volte il
  capitale; il motore registra `leva_calcolata` e `leva_vera`. Limiti: una aperta alla
  volta, 2 in 7 giorni, mai nei giorni di allarme o con il limite abbassato dal Preside,
  persa sotto 8.500 USDT. `conviction_status` va nel contesto di ogni agente
  (`portafoglio_a_giudizio.convinzione`). Ordini normali invariati (1-2%, 3 volte).
- `PROCEDURA.md`: regole, esempio d'ordine, voto («il coraggio conta»), riga del lunedì per
  chi non la usa. Prove: `crypto-school/test_convinzione.py` (16); tutte 103 passano.
- Da guardare nei prossimi verbali: chi la usa, `leva_calcolata` contro `leva_vera`, esiti.

Altro emerso stanotte: il proprietario ha API da collegare (spiegato cosa comporta ogni
tipo, in attesa di sapere quali) e canali Telegram di segnali sull'oro da esportare in
JSON con Telegram Desktop e allegare in chat, per misurarli sui prezzi veri.

## Aggiornamento delle 07:00 del 2/12 (ora italiana): lo studente delle memecoin; pg_cron fermo

Il proprietario vuole uno studente con 10.000 $ finti e libero arbitrio totale sulle
memecoin, con un approccio diverso dal vecchio desk. Deve anche sapere, in profitto, quando e
quanto vendere e quando lasciar correre «fino alla luna». Ha dato il permesso di procedere da
solo («Consenti a priori e basta!»).
- Cartella nuova `memecoin-desk/studente/`, con tabelle e funzioni `studente_*` sue, isolate
  dal vecchio desk:
  - il **corpo** è SQL: `studente_apply_orders` ogni minuto, `studente_exits` ogni 15
    secondi;
  - il **cervello** è una sessione Claude tre volte al giorno, «la Volpe»
    (`PROCEDURA.md`).
- Ogni acquisto porta il suo piano: stop, gradini di vendita parziale (% del lotto
  iniziale), trailing, luna (niente tempo) o `max_hold_h`.
- Il motore è prudente sui prezzi:
  - un salto di 5 volte in 15 secondi vale solo dopo 4 controlli di fila;
  - se DexScreener non risponde, si salta il giro;
  - se risponde senza la moneta per circa 30 minuti (120 controlli), la posizione vale zero;
  - con liquidità zero, l'incasso è zero.
- Limiti del motore: 12 posizioni, 40% del capitale e 10% della liquidità per acquisto,
  `max_price`, scadenza degli ordini a 30 minuti, bocciato sotto 2.000 $.
- Prove: `piano.test.mjs` (43) e `prova-sql.sh` (64, su un PostgreSQL 16 usa e getta con un
  DexScreener finto; le prove fallite apposta vengono prese). Supabase usa PostgreSQL 17.11:
  le funzioni non vi sono ancora state provate.
- **Non acceso:** l'MCP Supabase di questa sessione è in sola lettura (controllato alle
  05:42 e alle 06:50). Servono un connettore in scrittura, oppure le migrazioni incollate
  nell'editor SQL di Supabase. I passi sono in `memecoin-desk/studente/README.md`. Anche il
  cervello ha bisogno di scrivere gli ordini.
- **Guasto trovato:** pg_cron è fermo dalle 23:10 dell'1/12.
  - Non ci sono esecuzioni in `cron.job_run_details` da allora e nessun processo cron in
    `pg_stat_activity`.
  - Il database è acceso dal 15/11 e i 5 lavori risultano attivi.
  - Il vecchio desk è fermo: niente monete nuove, niente uscite.
  - Rimedio per il proprietario: riavviare il progetto dal pannello di Supabase, poi
    verificare che ci siano esecuzioni nuove.
- Ombra al 2/12: 94.258,16 $ su 100.000, 1.387 operazioni chiuse.

## Aggiornamento delle 07:45 del 2/12: la camera del campus e la grafica sul telefono

- **La richiesta del proprietario:** una grafica molto più realistica, in stile simulazione di
  vita ma originale (non copiamo The Sims), con:
  - personaggi veri e immagini nitide;
  - le inquadrature giuste;
  - niente blocchi e la rotazione col dito corretta.
  
  Ha chiesto anche di cercare le skill per la grafica.
- **Le cause trovate:**
  - in regia il dito non muoveva la camera;
  - in Libera OrbitControls girava troppo veloce;
  - sul telefono la grafica partiva bassa: senza ombre, a 1 pixel per punto o meno (0,75 se
    lenta);
  - ogni cambio di livello ricompilava tutti i materiali, cioè un blocco di secondi;
  - dopo un contesto WebGL perso, le ombre non tornavano.
- **Fatto, provato e pubblicato:** versione 10 della pagina, commit bb8512f.
  - In `campus/render.js` c'è una camera "in mano" nuova:
    - un dito gira, e tutta la larghezza vale 180°;
    - due dita fanno zoom e spostano;
    - di lato in regia si passa a Libera senza salti; su e giù scorre la pagina.
  - La qualità parte media ovunque, e la nitidezza arriva fino a 2 pixel per punto.
  - La risoluzione segue gli fps; il livello cambia al massimo una volta, verso il basso.
  - L'altezza della scena è in `svh`.
  - Prove: `crypto-school/prove-pagina/grafica.js`, 23 su 23.
  - Il contratto `CONTRATTO.md` è aggiornato.
- **Le skill:** nell'account non c'è nessuna skill per la grafica. Ho proposto due plugin:
  - `parallax-threejs`, per il debug di Three.js;
  - `audit-suite`.

  Per i corpi 3D veri c'è già Higgsfield (Meshy).
- **Prossimi passi proposti,** fuori dagli orari delle scuole indicati in `MONDO.md`:
  - A: luce e materiali;
  - B: la regia;
  - C: i personaggi Meshy dopo il rinnovo del 6/12, circa 380 crediti per 8 personaggi,
    partendo da uno di prova;
  - D: le animazioni.
- **La chiave Supabase:** i passi per crearla sono spiegati. Si aspetta il «fatto» del
  proprietario.

## Aggiornamento delle 23:15 del 2/12: fase A della grafica (luce e materiali)

- **La richiesta:** il proprietario ha detto «vai» alla fase A e ha chiesto un parere sul lavoro
  dell'altra chat (`MONDO.md` e i caratteri, commit d953425, pagina versione 11). Unito il suo
  commit senza conflitti.
- **Fatto, provato e pubblicato:** versione 12 della pagina (solo `campus/render.js` e
  `campus/world.js` cambiati; la pagina e gli altri file sono quelli della versione 11).
  - **I muri hanno una finitura per stanza**, disegnata dallo shader senza immagini da scaricare
    (`WALLFIN` e `WALLPAT` in `world.js`):
    - in alto: intonaco, carta a righe o damascata; fuori e sotto il portico, l'intonaco romano
      color ocra;
    - in basso: boiserie di legno con le scanalature, piastrelle in mensa, blocchi di pietra
      fuori;
    - ogni muro scurisce un poco vicino al pavimento.
  - **I riflessi del cielo:** un piccolo cubo con i colori dell'ora (`scene.environment`), ridisegnato
    solo quando il cielo cambia. Vetri, fontana, scacchiera della mensa, terrazzo e parquet
    riflettono il cielo. Spento in qualità bassa, insieme alle ombre.
  - **I pavimenti hanno una lucidità per tipo** (`FLOOR_ROUGH`); il prato ha le strisce del
    taglio e chiazze più secche.
  - **La luce del giorno:** sole più forte e caldo (2,6), cielo di riempimento più blu e più
    debole (0,66), così le ombre si leggono. La foschia parte dopo la scuola; i campi lontani
    sono più verdi.
  - **Il costo:** sul simulatore software circa +20% di tempo per fotogramma, quasi tutto per i
    riflessi; su una GPU vera dovrebbe pesare meno. Se un telefono rallenta, la risoluzione
    scende da sola.
  - **Le prove:** `grafica.js` 23 su 23 (corretta la prova del pizzico: la camera si ferma a
    90 m); contesto WebGL perso e ripreso con i riflessi di nuovo attivi; nessun errore.
  - `CONTRATTO.md` è aggiornato.
- **Il parere sul mondo, da decidere con il proprietario:** la sezione «Il tuo carattere» sta
  nei file che gli agenti leggono anche quando scrivono gli ordini a giudizio
  (`crypto-school/PROCEDURA.md` §5). Lì scelgono `risk_pct`, stop e convinzione, e il testo
  invita il carattere a vedersi «nelle scelte». Proposta: per gli ordini il carattere non va
  letto, così il confronto regola-giudizio resta pulito.
- **Il proprietario ha detto sì (23:20).** Fatto prima della riunione delle 06:30:
  - le 11 sezioni «Il tuo carattere» sono spostate in `CARATTERI.md`, nella radice, con le
    regole su quando si legge: solo per la vita del campus e per parlare, a ordini chiusi;
  - i file di lavoro (`crypto-school/preside.md`, `crypto-school/agenti/*.md`,
    `fx-school/allievi/macro.md` e `tecnico.md`, `memecoin-desk/studente/PROCEDURA.md`) sono
    tornati identici a prima del commit d953425;
  - in `crypto-school/PROCEDURA.md` §5 c'è una riga di guardia: il carattere lì non si legge;
  - `MONDO.md` è aggiornato. `ANIMA` in `gioco.js` resta com'è: è solo la scheda mostrata nel
    campus.
- **Nota tecnica:** i file del campus superano già i budget di dimensione del contratto
  (totale circa 940 KB contro un tetto di 900 KB): era così anche prima della fase A.
- **Prossimi passi:** fase B (la regia), poi i personaggi Meshy dopo il 6/12, partendo da uno di
  prova.

## Aggiornamento delle 23:55 del 2/12: la rotta per i soldi e il conto Bybit

- **La domanda del proprietario:** cosa cambierei per arrivare ai soldi veri, al gioco come
  sistema reale e al reddito passivo. Risposta data in chat, in sei punti:
  1. ogni lavoro passa una domanda: ci avvicina ai soldi veri o a qualcuno che paga?
  2. i pezzi mancanti del patto adesso, non a febbraio: desk contro regola, conto, esecuzione
     vera (lo stop sta sull'exchange; all'avvio il desk confronta le sue posizioni con il
     conto), commercialista;
  3. un «battito» del desk con un avviso sul telefono se si ferma;
  4. un solo tabellone, contro BTC comprato e tenuto e contro la regola rifatta;
  5. lo studio come primo motore di soldi, con il campus come vetrina (dati finti, niente
     segnali);
  6. il gioco come finestra sul sistema vero: la laurea è il passaggio ai soldi veri.
  - I conti onesti: per 1.000 € al mese netti servono 90.000-120.000 € di capitale.
- **Il conto Bybit:** scritto nel registro di `trading-desk/PATTO-SOLDI-VERI.md`. Oggi il conto
  vede i perpetui, ma il 29/6/2026 Bybit ha annunciato che toglierà poco alla volta i servizi
  globali ai residenti europei, e bybit.eu non ha i perpetui.
- **In attesa del sì del proprietario, per domani dopo le 9:30:**
  - il controllo «desk contro regola», con le prove;
  - il battito con l'avviso;
  - il file della rotta accanto a `MONDO.md`;
  - un piano B per l'exchange.

## Aggiornamento delle 00:50 del 3/12: la scuola rischia di più

- **La richiesta del proprietario:** «ognuno opera con la leva che vuole in base al rischio
  che vuole correre», «al massimo leva x20», «ognuno di loro ha un capitale da 10.000 euro:
  dobbiamo agire con la sicurezza di avere 10.000 euro». Riguarda i portafogli a giudizio
  della scuola (soldi finti), non il patto dei soldi veri. Ha scelto 5% e 10%.
- **Cosa è cambiato nel motore (`crypto-school/judgment.py`):**
  - rischio fino al 5% per operazione (prima 2%), 10% con la convinzione (prima 5%);
  - nei giorni di allarme del Guardiano il massimo è la metà: 2,5% (prima 1%);
  - tutte le posizioni insieme fino a 20 volte il capitale (prima 3, 5 con la convinzione);
  - la liquidazione, come su un exchange a margine incrociato: all'1% di quello che è
    aperto si chiude tutto, e il portafoglio non va mai sotto zero; un portafoglio a zero
    non apre più niente. Nei conti (`school.accounts`) c'è la voce `liquidazione`;
  - il limite del Preside sta in `limite_preside`. I portafogli salvati prima con
    `max_risk_pct` a 2,0 prendono il 5%; un valore più basso resta una decisione del Preside;
  - allo scrutinio il Preside assegna 1%, 2,5% o 5% (prima 0,5%, 1% o 2%).
- **Le regole scritte:** `PROCEDURA.md`, `README.md`, `preside.md`, `agenti/guardiano.md`
  (l'allarme LEVA scatta oltre 15 volte).
- **La pagina:** versione 13, con i nuovi limiti.
- **Le prove:** 108 su 108 nella scuola; ruff pulito; la pagina si carica senza errori.
- **Non cambiati:** i portafogli a regole, che sono il metro di confronto, e il patto dei
  soldi veri (500 €, Falco, rischio 1,5%, leva al massimo 3).
- **Da tenere d'occhio:** l'allarme CORRELATO (oltre il 3% sugli stop di un lato, esame E05)
  scatterà più spesso: è un allarme, non un divieto.

## Aggiornamento di notte, 3/12: il battito e il controllo «desk contro regola»

- **Il sì del proprietario** («per me è sì») ai tre lavori: il battito, il controllo
  «desk contro regola», il piano B per l'exchange.
- **Il battito** (commit 04dc893, `trading-desk/desk/heartbeat.py`):
  - dopo ogni giro che ha letto il prezzo di tutte le posizioni aperte, al massimo ogni
    5 minuti, il desk chiama un indirizzo segreto (per esempio healthchecks.io). Se la
    chiamata smette di arrivare, il servizio avvisa il telefono;
  - `DESK_PERPS_HEARTBEAT_URL` per i perpetui e `DESK_HEARTBEAT_URL` per lo spot: un desk
    non copre l'altro. Vuoti: spento. Solo nel `.env` del PC;
  - il desk segna in `priced_at` quando ha letto tutti i prezzi (in `Desk._pulse`);
  - un errore del servizio si scrive una volta nel diario e non ferma mai il desk;
  - impostazioni consigliate sul sito: Period 5 minuti, Grace 30 minuti;
  - 13 prove nuove (`tests/test_heartbeat.py`).
- **Il controllo «desk contro regola»** (commit 5a89073,
  `trading-desk/research/desk_contro_regola.py`):
  - rifà `research/perps.py` con le impostazioni del desk sugli stessi giorni, sui dati
    pubblici di Bybit: candele a 4 ore, funding e open interest orario per la regola C;
  - abbina per moneta, lato e candela d'entrata, poi per ogni differenza dà il motivo:
    lo stato (già dentro, pausa dopo una perdita, 5 posizioni), il diario del desk, o i
    dati a quella chiusura. Senza motivo: «da guardare»;
  - il comando sul PC: `uv run --frozen python research/desk_contro_regola.py`. Il
    resoconto va in `data/desk-contro-regola.md`;
  - 15 prove. Con il desk che segue la regola, su 900 candele finte, zero differenze;
    provato anche tutto il comando con un exchange finto (32 operazioni su 32 uguali);
  - il replay ora restituisce anche `entry` ed `exit` di ogni operazione chiusa.
- **Il patto:** la condizione 3 ora dice che il controllo c'è; nel registro c'è la riga
  del 3/12.
- **Da notare:** il Falco degli esami (E15, E19, E20: `rules.falco` della scuola) non è
  identico al desk dei perpetui. Il desk ha il filtro sull'open interest (regola C) e un
  rischio fisso dell'1,5%. Il Falco degli esami non ha il filtro e usa un rischio dell'1%
  scalato con la volatilità. Il controllo confronta il desk con le sue regole.
- **Prove:** 462 nel desk, 108 nella scuola; ruff pulito.

## Aggiornamento di notte, 3/12: il piano B per l'exchange

- **La nota:** `trading-desk/PIANO-B-EXCHANGE.md`, linkata dalla condizione 4 del patto e
  dal suo registro. Oggi non cambia niente: il desk resta in paper su Bybit.
- **Prima scelta Kraken** (MiFID II, Cipro, perpetui per l'Europa dal 20/5/2025). È l'unico
  exchange autorizzato con anni di storia sugli stessi contratti, alcuni dal 22/3/2022.
  Almeno 22 monete del desk su 34. **Seconda OKX Europa** (X-Perps a 5 anni dal 15/4/2026,
  18 monete confermate, poca storia).
- **Le regole europee:**
  - l'ESMA (24/2/2026) mette i perpetui veri sotto le regole sui CFD, quindi in Italia la
    leva per i privati può scendere a 2;
  - con il codice del desk, al massimo 5 posizioni piene tengono fermo il 55% del capitale
    a leva 3 e l'82,5% a leva 2: stesse operazioni; sotto circa 1,7 non basta più;
  - l'USDT esce dall'Europa entro l'8/1/2027.
- **Da adattare se si passa:**
  - `PERPS_QUOTE` e i nomi `BTC/USDT:USDT`;
  - la regola C (ccxt non legge lo storico dell'open interest di Kraken);
  - il funding orario (il desk conta 8 ore fuori da Bybit);
  - `bybit_esame.py` e `desk_contro_regola.py`.
- **Non verificato:** quanta storia dà l'API di Kraken; la leva per un cliente italiano.
  Dal cloud Kraken non risponde (ccxt: NetworkError; il recupero delle pagine: host non
  trovato). Va provato dal PC.
- **Proposta aperta al proprietario:** un secondo desk dei perpetui in paper su Kraken,
  accanto a quello su Bybit, per non perdere tempo se arriva il preavviso.

## Mattina del 3/12: le tre regole fisse delle memecoin

- **La richiesta:** il proprietario ha mandato le «regole fondamentali per le memecoin
  Solana» (un post di @ElioWIF): mint authority revocata, freeze authority revocata,
  primi 10 portafogli sotto il 30% circa.
- **Il desk delle memecoin** (`memecoin-desk/edge-function/v2/logic.ts`):
  - scarta già sempre le monete con mint o freeze authority attive;
  - nella modalità `argo56`, se RugCheck non dice niente su una delle due, la moneta può
    passare lo stesso, purché la pool o i primi 10 siano noti;
  - il limite sui primi 10 vale solo dove la strategia lo imposta (`max_top10_pct`,
    `gate_top10_max_pct`).
  - Non toccato: è un esperimento in corso, e serve il sì del proprietario.
- **Lo studente (la Volpe):** in `studente/PROCEDURA.md` c'è la sezione nuova «Le tre
  regole fisse». Le tre regole devono essere vere tutte e tre; se una non si può
  verificare, non si compra. È stato tolto il vecchio «30-40%».
- **Proposta aperta:** farle diventare un limite del motore (`studente_apply_orders`, che
  chiamerebbe RugCheck prima di comprare). Le migrazioni non sono ancora applicate, quindi
  è il momento giusto. Lavoro medio, da fare dopo le 9:30.

## 3/12, ore 13: controllo delle operazioni su tutto l'ecosistema (solo lettura)

- **Le attività programmate falliscono dal mattino del 2/12** per
  `ROUTINE_RUN_FAILURE_REASON_USAGE_LIMIT_REACHED`. Sono ferme la Scuola Cripto (ultima
  riunione 1/12), la Mini Scuola Forex (ultimo diario 1/12), la prova sull'oro (1/12 sera),
  la sentinella e la revisione del 2/12.
- **Scuola Cripto:**
  - i 4 portafogli a giudizio non hanno mai operato (10.000 ciascuno);
  - a regole: Falco 0 operazioni; Spazzino +8,92; Ragioniere 8 posizioni aperte; Tartaruga
    RUNE aperta;
  - gli stop delle posizioni aperte non sono controllati dal 1/12.
- **Desk del PC:**
  - lo spot è a 991,27 con 2 operazioni (stop il 18/11);
  - i perpetui sono a 1.000, senza operazioni dal 27/11;
  - alle 13:00 un forte calo (27 monete su 33 con volume, in discesa), ma lo short su ETH è
    stato bloccato: il login di Claude Code sul PC è scaduto, gli analisti non rispondono e
    senza lo Skeptic il Chief non apre;
  - il desk dei perpetui mostra lo stop massimo all'8% e il fermo al 15%, i valori di prima
    del 24/11: codice vecchio sul PC, o il `.env` li rimette.
- **Desk delle memecoin:**
  - è fermo dalle 21:14 UTC del 2/12 (pg_cron); il riavvio aspetta il PAT;
  - le 12 strategie da 1.000 sono spente e insieme valgono 6.622,88;
  - l'ombra è a 94.017,37 su 100.000.

## 3/12, ore 17: aggiornare il PC e ricollegare Claude Code

- Richiesta: «Aggiorniamo tutto e colleghiamo Claude code al pc».
- Da qui il PC non si raggiunge. A questa chat non è collegata nessuna cartella del PC e
  tra gli ambienti non ce n'è uno del PC. La sessione «Vai» ha perso il suo collegamento
  al PC: alle 16:49 risulta «environment deleted».
- Stato dal vivo alle 16:56 (`pcdesk_live`): i due desk girano in paper.
  - Perpetui: 0 operazioni. Fermo al 15% e stop massimo all'8%, non il 25% e il 12% del
    codice e del patto: sul PC il codice è vecchio. La cartella del PC
    (`Desktop\argo-1\argo-desk`) non è un clone git, quindi lì `git pull` non funziona.
  - Gli analisti dei perpetui sono fermi: il login di Claude Code sul PC è scaduto.
  - Spot (Kraken): 991,27, nessun errore degli analisti segnato.
- Il login: sul PC serve `claude auth login`. `claude setup-token` non basta, perché il desk
  toglie apposta le variabili `CLAUDE*` e `ANTHROPIC_*` prima di avviare Claude Code
  (`clean_env` in `desk/agents/claude_code.py` e `autostart.ps1`).
- Al proprietario ho dato un messaggio da incollare in una sessione Claude sul PC:
  1. copia di sicurezza;
  2. copia dei file del ramo senza toccare `.env`, `data` e `.venv`;
  3. `uv sync` e le prove;
  4. riavvio con le icone FERMA/AVVIA;
  5. controllo dei limiti 25% e 12%;
  6. prima prova di `research/desk_contro_regola.py`.
- Da fare dopo il suo «fatto»: controllare da qui `pcdesk_live`, cioè `max_drawdown_pct` 25
  per i perpetui e nessun `analysts_error`.

## 4/12, ore 23: scuole ferme per il limite di Fable, Opus di riserva

- **Il PC.** Alle 23:11 era ancora come prima: perpetui con fermo al 15% e analisti con il
  login scaduto.
  - Proposto il riquadro «Aggiorna il desk ARGO sul PC» (task_8e24997e), da avviare con un
    clic dall'app Claude sul PC. Contiene tutto il lavoro: copia di sicurezza, codice nuovo
    copiato senza toccare `.env`, `data` e `.venv`, prove, login, riavvio e controllo
    «desk contro regola». Non è ancora stato avviato.
  - Remote Control: il PC WS-11 ha la cartella argo-desk nell'elenco, ma non la offre alle
    sessioni nel cloud («not_available», senza motivo). Di solito serve aggiornare l'app
    Claude sul PC.
- **Le scuole.** Dal 2/12 tutte le loro attività programmate falliscono con
  USAGE_LIMIT_REACHED. Il motivo, letto nella sessione fallita: «You've hit your Fable
  limit · resets Dec 5, 11am (UTC)». Le attività senza modello indicato usano Fable, che ha
  un limite settimanale suo. Questa chat usa Opus 5.5 e funziona.
- **Scelta del proprietario: «Opus di riserva».**
  - Restano su Fable: le riunioni del mattino (Scuola Cripto alle 06:47, Mini Scuola Forex
    alle 08:23), la palestra, la ricerca e la revisione.
  - Passano a Opus 5.5 (`claude-opus-5-5`):
    - Scuola Cripto · recupero (13:17);
    - Scuola Cripto · recupero della sera (18:17);
    - Mini Scuola Forex · recupero (15:41);
    - Scuola Cripto · sera (20:41);
    - Sentinella delle scuole (09:13 e 21:13);
    - Prova personale sull'oro · aggiornamento.
  - Quando Fable finisce, i recuperi fanno le riunioni con Opus.
- **Prova.** Alle 23:14 ho lanciato a mano l'aggiornamento dell'oro: parte con Opus 5.5.

## 5/12, ore 00:45: quando Fable non riesce, parte Opus da solo

- **La richiesta.** «Quando non riesce con FABLE deve attivarsi Opus 5.5».
- **Cinque «riserve Opus»**, tutte con il modello `claude-opus-5-5`. Lavorano solo quando
  serve, altrimenti si fermano dopo una lettura del database:

  | Riserva | Quando | Lavora solo se |
  | --- | --- | --- |
  | Scuola Cripto · riserva Opus (trig_01W2stSiYMc3QJKHSBm7iGuV) | ogni giorno 07:03 | `riunione/<oggi>` non c'è e `live/ora` non ha la data di oggi |
  | Mini Scuola Forex · riserva Opus (trig_01Jkvu3BaxPxUoCWrHXfDLDg) | ogni giorno 08:41 | `diario/<oggi>` non c'è e il `live/ora` forex non ha la data di oggi |
  | Scuola Cripto · palestra · riserva Opus (trig_01KhNYscRcht2mnUdfKd8oqc) | domenica 14:29 | `palestra/<oggi>` non è completo |
  | Scuola Cripto · ricerca · riserva Opus (trig_01PL53Q3poqD7gftfxNKPLdP) | domenica 19:09 | `ricerca/<oggi>` non è completo, o ha `rifare` |
  | Scuola Cripto · revisione · riserva Opus (trig_01NDyNXaTsLSyudkceRGKauG) | il 2 del mese, 14:39 | `revisione/<mese>` non è completo |

- **La prova che ha cambiato il piano.** La prima versione guardava con `list_triggers` se
  la corsa con Fable era fallita. Alle 00:39 ho lanciato a mano la riserva forex: la
  sessione ha risposto che non aveva né `get_trigger` né `list_triggers`. Le sessioni
  avviate dalle attività programmate non hanno gli strumenti delle attività. Quindi:
  - le riserve guardano il database della scuola: la diretta `live/ora`, che la riunione e
    la giornata forex riscrivono appena cominciano, oppure il documento del giorno;
  - quelle sessioni non possono nemmeno spegnere le attività: i README dicono di nuovo
    «vanno spente a mano»;
  - l'aggiornamento dell'oro non può spegnersi da solo dopo il 13/12: ho aggiunto la riga
    al promemoria del 14/12.
- **Altre modifiche.**
  - «Scuola Cripto»: le quattro riserve cripto sono nell'elenco da spegnere a fine
    trimestre.
  - «Promemoria · fusione delle scuole» (14/12) passa a Opus, con la riga sull'oro.
  - «Spegnere la Mini Scuola Forex» (trig_019gdGagbzXX2AUrLBhV7tAV) non si può modificare
    da questa chat, perché scrive nella sessione session_01WVrQuMeJss5jp4rb7ivoVt. Spegne
    solo la Mini Scuola Forex: recupero e riserva forex vanno spenti a mano o dalla chat
    della fusione (FUSIONE.md, punto 5).
  - Aggiornati PROCEDURA.md §11, i README della scuola cripto e della forex e FUSIONE.md.
- **La prova vera è stamattina, 5/12.** Il limite di Fable torna alle 12:00 italiane, quindi
  le corse delle 06:47 e delle 08:23 dovrebbero fallire. Le riserve delle 07:03 e delle
  08:41 dovrebbero fare riunione e giornata. La Sentinella delle 09:13 lo dice sul telefono.
- **I promemoria in questa chat non arrivano.** «Prova dei promemoria»
  (trig_01WV5R8n5iroLLwXUDCSuiJB) fallisce ogni notte con ACCESS_DENIED. Probabilmente
  anche «Verifica della sfida del 28/11» del 7/12 non partirà: se quel giorno non arriva
  niente, basta scrivere «verifica la sfida».

## 6/12 sera: riserve verificate, Falco 3D di prova, revisione del codice, notte e regia del campus

- **Riserve Opus:** il 5/12 hanno fatto loro riunione cripto (07:03) e giornata forex (08:41); il 6/12
  Fable è tornato e le riserve si sono fermate da sole. Mancano i giorni 2, 3 e 4/12.
- **Higgsfield:** rinnovato, 600 crediti. Il Falco 3D di prova (Meshy v7, 15.000 triangoli, scheletro a
  24 ossa, 44 crediti) è il job `ae3384f5-3e65-49df-8864-093d2756bb9d`. Provato in una copia locale del
  campus: rende bene, ma stacca dallo stile degli altri, pesa 10 MB e non ha movimenti. Non è nella
  pagina. Il proprietario per ora non vuole altri personaggi né altri crediti.
- **Analisi dei risultati:** 37 previsioni verificate, 28 giuste; «sotto» 17 su 17, «sopra» 11 su 20.
  Palestra: direzione giusta 79 su 160. Nessuna prova di bravura: il mercato è sceso del 29%.
- **Revisione del codice (solo lettura, niente corretto):**
  - desk: un ordine live non confermato resta senza traccia; le entrate di prova usano la chiusura
    dell'ultima candela anche se vecchia; lo stop per drawdown non resta bloccato fino a `desk resume`;
    una liquidazione in un buco si perde se la lettura fallisce; il filtro open interest lascia passare
    quando la lettura fallisce; `DESK_CAPITAL` cambiato dopo il primo avvio non ha effetto; apertura e
    chiusura non sono atomiche; «non può più perdere» non è vero; due numeri sbagliati nel README.
  - scuole: il testo degli allarmi PANICO e FRAGILE dice 1% ma il motore applica 2,5%
    (`picture.py` 270-275 e 16-17); forex esegue a prezzi vecchi fino a 3 ore; stop non controllato
    nella candela d'entrata (cripto, forex, SLV); `prova.py` cambia la sua storia quando le candele
    non arrivano più all'apertura (da fine dicembre); prezzi a zero o mancanti non controllati nella
    scuola cripto; il tetto del panico salta se `giorno` non è girato; il semaforo parte dalla fine
    del primo giorno; lista operazioni di Spazzino e Ragioniere con P&L sbagliato.
  - Le prove: desk 462 passate; `pytest crypto-school` 108, `pytest fx-school` 71 (insieme no: due
    `school.py`).
- **Campus, versione 14 pubblicata:** notte più chiara (`HEMI_NIGHT`, `MOON_NIGHT`, `EXPO_NIGHT` in
  `render.js`); la regia a riposo inquadra il gruppetto più vicino (`huddle`) invece della stanza
  intera, tiene la vista del campus 3 secondi, e di notte mostra due dormienti per ogni vista larga.
  La prova «non salta quando si prende la camera» ora misura il salto tra l'ultimo fotogramma in regia
  e il primo in libera. `grafica.js`: 23 su 23.

## 6/12 notte: quattro correzioni alle scuole

Dalla revisione del codice, corretti i quattro punti scelti con l'utente, con le prove scritte prima:

- **Allarme PANICO e FRAGILE** (`crypto-school/picture.py`): il testo diceva «l'1%», il motore applica
  `judgment.CAUTIOUS_RISK_PCT` (2,5%). Ora il testo legge il numero dal motore.
- **Prezzi impossibili** (`crypto-school/data.py`): un prezzo a zero, negativo o non numero non passa più.
  Una candela così ferma tutto con `DataError`, una moneta così esce dal listino del giorno.
- **Semaforo** (`crypto-school/school.py`): la curva delle regole parte dal capitale iniziale del giorno
  prima, così conta anche la perdita del primo giorno.
- **Prova dell'oro** (`fx-school/prova.py`): se le candele non arrivano più al giorno dell'apertura, la
  prova si ferma con un messaggio chiaro invece di riscrivere la sua storia.

Prove: scuola cripto 112 passate, scuola forex 73 passate, ruff pulito. Bigdata: host `mcp.bigdata.com`
aggiunto all'ambiente, ma il collegamento va fatto dall'utente e vale dalla prossima chat.

Restano dalla revisione: i difetti del desk (da spiegare uno a uno prima di toccarli) e gli altri delle scuole
(prezzi forex fino a 3 ore vecchi, stop ignorato nella candela d'ingresso, tetto del panico saltato se
`giorno` non gira, conti sbagliati nella lista operazioni di Spazzino e Ragioniere).

## 6/12 notte: Bigdata.com e il Cronista

- In questa chat Bigdata.com funziona (strumenti `mcp__Bigdata_com__*`), provato con una ricerca vera.
- `PROCEDURA.md` punto 4 e `agenti/cronista.md`: prima del Cronista la riunione cerca lo strumento
  `bigdata_search`; se c'è fa al massimo 3 ricerche e salva `LAVORO/bigdata.json`; se non c'è salta
  il passo e il Cronista lavora col web come prima.
- **Provato: le sessioni programmate oggi NON vedono Bigdata.** Una sessione di prova lanciata da
  un'attività programmata ha risposto «BIGDATA NO». Le attività create da qui non possono portare
  connettori (`mcp_connections` vuoto, parametro `connectors` rifiutato per questa organizzazione).
  Serve che l'utente aggiunga il connettore alle attività «Scuola Cripto», le sue riserve e i recuperi
  dalla pagina delle attività programmate su claude.ai, se la pagina lo permette. L'attività di prova
  è stata cancellata.

## 6/12 notte: Bigdata.com automatico con la chiave API

- L'utente ha salvato la chiave come segreto di rete dell'ambiente «argo» (host `mcp.bigdata.com`,
  intestazione `x-api-key`): il proxy la aggiunge da solo, nel codice non c'è.
- `crypto-school/bigdata.py` (con `test_bigdata.py`): una ricerca al mattino, 4 pezzi di testo,
  salva `LAVORO/bigdata.json`; sotto 100 crediti non cerca; ogni errore = niente file e il Cronista
  usa il web. `PROCEDURA.md` punto 4 lancia questo comando al posto della ricerca dello strumento.
- Costi misurati: 24 crediti la prima ricerca (6 pezzi, con pagine web), 8 la seconda (4 pezzi).
  Saldo 797 -> 765. Il saldo si aggiorna con qualche secondo di ritardo, quindi `crediti_dopo`
  nel file può essere ancora quello di prima.
- Da fare: controllare la riunione del 7/12 (file creato, notizie nel briefing, crediti spesi).

## 6-7/12 notte: desk, gruppo 1 dei difetti (commit 71ea4e2)

Spiegato all'utente e approvato («Ok salva»). Tutto resta paper; sul PC arriva solo con la scheda
«Aggiorna il desk ARGO sul PC».

- **Blocco per drawdown che resta**: oltre il limite, giudicato una volta per candela alla chiusura e
  solo con prezzi freschi (`Desk._halt_on_drawdown`, chiamato da `cycle()`), il desk scrive `halted`
  e resta fermo fino a `desk resume` (perps: `desk resume --market perps`, scritto nel diario).
  `book()` non blocca più: un calo dentro la candela blocca le entrate solo finché dura.
- **`desk resume`**: scrive prima il picco e poi toglie il fermo; non cambia niente se il desk non
  era fermo né oltre il limite; dice quale desk. `roll_book` legge `halted` prima del picco e alza il
  picco solo se sale; un blocco che si incrocia con un resume viene ritirato.
- **Open interest**: lettura fallita = niente entrata; storico corto (None) entra come la regola C.
- **Prezzo di adesso**: ogni entrata (anche senza analisti) è ricalcolata sul prezzo live; salta se
  illeggibile, non valido o oltre 1R. I perps ridimensionano dopo il ricalcolo.
- **Prezzi assurdi**: NaN/inf/zero/negativi da `CcxtMarket.price` sono errore; `risk.sized` rifiuta
  una size non calcolabile.
- **Backtest**: `Result.halted_at` dice quando il desk vero si sarebbe fermato; i numeri della
  ricerca non cambiano.
- Due revisioni avversarie (21 + 11 agenti): 8 + 5 punti confermati, tutti corretti con test.
  Test del desk: 501 passati.

Restano:
- **Gruppo 2** (da fare): liquidazione persa se la lettura del buco fallisce (`_liquidated_in_gap`,
  ombra `_liquidate`); budget/login degli analisti che cade in silenzio sulle sole regole; cambio di
  `DESK_CAPITAL` ignorato dopo il primo avvio; frase «non può più perdere» da correggere; numeri
  del README (1% contro 1,5%, 15% contro 25%: README riga 718 dice 15% per i perps, config 25%).
  Anche `_market_falling`: un `MarketError` generico salta il filtro BTC (scelta voluta e testata,
  da rivedere con l'utente).
- **Gruppo 3** (solo dopo spiegazione e via libera): ordine live non confermato trattato come non
  aperto (andrebbe scritto `halted`); prezzo di riempimento live non controllato (NaN); tasso di
  funding NaN che avvelena il conto perps; minimo zero dopo un buco che liquida un long perps.
- `research/riskier.py` ha `HALT = 15.0` mentre i perps oggi usano 25%: è un vecchio studio, lasciato.

## 7/12: Bigdata nella riunione, ritocchi del gruppo 2, desk aggiornato sul PC

Fatto (commit 213ef05, 6e75b70 e quello di questa sezione):
- **Scuola**: il Cronista deve usare le notizie di `LAVORO/bigdata.json` (o dire perché no) e
  l'avviso del verbale dice quante e i crediti. Riunione del 7/12: completa, 4 notizie su 4.
  L'avviso dice «crediti 765 prima, 765 dopo», ma il saldo letto alle 14:40 era 754: la ricerca
  costa circa 11 crediti e il saldo «dopo» viene letto troppo presto. **Da correggere.**
- **Gruppo 2, fatti**: frase del pareggio onesta; avviso quando `DESK_CAPITAL` non è quello con
  cui il desk è partito; numeri del README; **avviso quando gli analisti erano accesi ma non sono
  partiti** (`cli._without_analysts`: diario con `kind="config"` e `analysts_error` con agente
  `DESK`, quindi anche dashboard e pagina; un avvio successivo lo cancella, l'errore di un
  analista vero resta finché uno risponde). Test del desk: 509 passati, 2 saltati.
- **PC**: codice 6e75b70 installato dalla chat «Aggiorna il desk ARGO su questo PC»
  (session_01WVrQuLrFvvAbvbDS2noSt2). Letto dal vivo su Supabase alle 14:41: spot 991,27 e
  perpetui 1.000, tutti e due in paper, nessuna posizione, nessun blocco, limite perps al 25%.
  Sul desk dei perpetui `analysts_error` mostra ancora il vecchio «login scaduto»: resta finché
  un analista risponde.

Cose scoperte:
- **I promemoria di questa chat non funzionano** (`send_later`, attività legate a questa
  sessione): falliscono con ACCESS_DENIED. Il 7/12 sono saltati il controllo delle 9:35, la
  «Verifica della sfida del 28/11» e la «Prova dei promemoria». Vanno fatti a mano.
- **`send_message` verso la chat del PC è rifiutato** (dispositivo non fidato): i messaggi per
  il PC li deve incollare Andrea.
- **Sul PC l'attività «ARGO salva open interest» non esiste**: il salvataggio orario
  dell'open interest di BingX è fermo. Andrea ha il messaggio da incollare nella chat del PC
  (cercare `SALVA-OI.bat`, provarlo, creare l'attività con `schtasks`, dire quante ore mancano).
- Il 7/12 mattina il limite d'uso ha fatto saltare la Mini Scuola Forex (8:23 e riserva 8:41)
  e la Sentinella delle 9:13, dopo le due revisioni grosse della notte. Niente lavori con molti
  agenti nelle ore prima delle scuole.

Restano:
- **Gruppo 2**: liquidazione persa se la lettura del buco fallisce (`_liquidated_in_gap`, ombra
  `_liquidate`): da spiegare ad Andrea prima del commit. `_market_falling` da rivedere con lui.
- **Gruppo 3**: come sopra, solo dopo spiegazione e via libera.
- Saldo Bigdata letto troppo presto nel verbale; verifica della sfida del 28/11 a mano;
  Andrea deve cancellare la vecchia chiave su platform.bigdata.com.

## 10/12: Opus 5.5 sulle attività e liquidazione persa (gruppo 2, punto 4)

- Su richiesta di Andrea («cambiare solo quello che facevamo con Fable con Opus») le 5 attività
  senza modello (Scuola Cripto, Mini Scuola Forex, palestra, ricerca, revisione) ora hanno
  `claude-opus-5-5`. Gli analisti del desk sul PC restano su Sonnet (Andrea non li vuole cambiare).
- **Buco non letto**: se dopo un periodo senza controlli il prezzo peggiore non si legge, il desk
  non dà più il periodo per controllato. `Desk.unread_gaps` (in memoria) tiene l'inizio del buco e
  il giro dopo lo rilegge; il diario lo dice una volta per mercato. Vale per i perpetui
  (`pos.checked` resta all'inizio del buco) e per le leve simulate dello spot (ogni livello legge
  il suo). Un buco rimasto da una posizione chiusa non vale per la nuova. Test: 512 passati.
- Scuola al giorno 15: 0 ordini «giudizio» in 15 giorni; «regole» Falco +2,7%, Ragioniere +2,3%.
