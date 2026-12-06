# Scuola Cripto

La scuola di trading sulle criptovalute di ARGO, come l'ha progettata la biblioteca
(`trading-desk/research/biblioteca.md`, «Il progetto della scuola di agenti»). Ci sono otto
personaggi, tutti agenti IA:

| Chi | Cosa fa | Portafogli |
| --- | --- | --- |
| **Preside** | dirige la riunione, dà i voti, a fine mese assegna il rischio | nessuno |
| **Falco** | le rotture di volume a 4 ore: il desk dei perpetui | a regole e a giudizio |
| **Tartaruga** | il trend lento, su 1-16 settimane | a regole e a giudizio |
| **Spazzino** | compra le vendite forzate: RSI a 2 periodi nel verso del trend | a regole e a giudizio |
| **Ragioniere** | il carry sul funding, neutrale in dollari | a regole e a giudizio |
| **Guardiano** | il rischio: esposizione, allarmi, riduzioni scritte prima | nessuno |
| **Cronista** | calendario, notizie, politica, biblioteca | nessuno |
| **Scettico** | il revisore: al massimo 2 domande al giorno | nessuno |

I prezzi sono quelli veri dei contratti perpetui di BingX, sulle 36 monete della ricerca
del desk, senza memecoin. I soldi sono finti: 10.000 USDT per portafoglio.

La pagina **Scuola Cripto** mostra tutto:
- l'aula in 3D, in diretta durante le riunioni e in replica il resto del giorno;
- i portafogli, regole contro giudizio;
- il rischio, i quaderni, i verbali e le monete.

È qui: https://claude.ai/artifact/WEB5jaWNy37UBRKYuscQne. Il sorgente è in
[pagina/scuola-cripto.html](pagina/scuola-cripto.html).

Dodici attività programmate fanno girare la scuola, tutte con l'ora italiana:

| Attività | Quando | Cosa fa |
| --- | --- | --- |
| Scuola Cripto | ogni giorno alle 06:47 | la riunione del mattino ([PROCEDURA.md](PROCEDURA.md)) |
| Scuola Cripto · riserva Opus | ogni giorno alle 07:03 | la riunione con Opus 5.5, solo se quella delle 06:47 con Fable non è partita (aggiunta il 4/12/2026) |
| Scuola Cripto · recupero | ogni giorno alle 13:17 | la riunione, solo se quella del mattino non c'è stata |
| Scuola Cripto · recupero della sera | ogni giorno alle 18:17 | la riunione, solo se non c'è stata né la mattina né alle 13:17 (aggiunta il 28/11/2026, dopo la riunione saltata del 27/11) |
| Scuola Cripto · palestra | la domenica alle 11:13 | la palestra ([PALESTRA.md](PALESTRA.md)) |
| Scuola Cripto · palestra · riserva Opus | la domenica alle 14:29 | la palestra con Opus 5.5, solo se quella del giorno non è completa |
| Scuola Cripto · ricerca | la domenica alle 16:23 | la ricerca: ogni agente studia una sua domanda sul web ([RICERCA.md](RICERCA.md)); accesa il 28/11/2026 |
| Scuola Cripto · ricerca · riserva Opus | la domenica alle 19:09 | la ricerca con Opus 5.5, solo se quella del giorno non è completa |
| Scuola Cripto · sera | ogni giorno alle 20:41 | il controllo della sera ([SERA.md](SERA.md)) |
| Scuola Cripto · revisione | il 2 di ogni mese alle 10:23 | il revisore esterno ([REVISIONE.md](REVISIONE.md)), con un messaggio sul telefono |
| Scuola Cripto · revisione · riserva Opus | il 2 di ogni mese alle 14:39 | la revisione con Opus 5.5, solo se quella del mese non è completa, con un messaggio sul telefono |
| Sentinella delle scuole | ogni giorno alle 09:13 e alle 21:13 | controlla che le due scuole abbiano lavorato ([SENTINELLA.md](SENTINELLA.md)), con un messaggio sul telefono |

Le quattro attività principali (la riunione delle 06:47, la palestra, la ricerca e la
revisione) usano il modello Fable, che ha un suo limite settimanale: quando è finito, la
corsa fallisce subito, senza scrivere niente. Dal 4/12/2026 tutte le altre usano Opus 5.5,
e ognuna delle quattro ha una «riserva Opus»:
- quella della riunione, alle 07:03, guarda la diretta (`live/ora`): se oggi la riunione
  non è partita, la fa lei;
- quelle della palestra, della ricerca e della revisione partono qualche ora dopo e
  lavorano solo se il lavoro del giorno non è completo, come i recuperi.

I recuperi delle 13:17 e delle 18:17 restano come ultima rete per la riunione.

Le sessioni avviate dalle attività non hanno gli strumenti per leggere o spegnere le
attività programmate: alla fine del trimestre vanno spente a mano, e la pagina lo ricorda.

## L'obiettivo comune

È una scuola di trader professionisti, e ha uno scopo solo: imparare a fare profitti con il
trading, laurearsi, e trovare insieme un modo preciso di farli.
- **Si lavora in squadra.** Conta il fondo comune degli otto portafogli, e tutto il denaro
  si divide tra tutti.
- **La laurea, il 21/2/2027.** La classe sceglie insieme una tecnica precisa, la «tesi»,
  quella con le prove migliori. Diventa la proposta della scuola al proprietario, che resta
  l'unico a decidere se e quando usare soldi veri.

## Due portafogli per agente

Ogni agente con un portafoglio ne ha due, partiti insieme il 26/11/2026 (la sera prima c'è
la riunione di accoglienza, senza ordini):
- **Il portafoglio a regole.** Segue la strategia scritta ed esaminata nella biblioteca.
  Il codice lo rifà ogni giorno dall'inizio della scuola sui dati di BingX, quindi nessuno
  lo può toccare.
- **Il portafoglio a giudizio.** L'agente decide ogni mattina con la sua testa, dentro i
  limiti del motore:
  - lo stop è obbligatorio, tra l'1% e il 25% dal prezzo;
  - si rischia al massimo il 5% a posizione, costi compresi, il 10% con la convinzione
    (dal 3/12/2026, per scelta del proprietario: prima il 2% e il 5%);
  - al massimo 4 posizioni, e tutte insieme valgono al massimo 20 volte il portafoglio;
  - se un crollo salta gli stop e il portafoglio scende all'1% di quello che ha aperto, il
    motore lo liquida come un exchange: non va mai sotto zero.

La differenza tra i due misura la consapevolezza dell'agente: se il suo giudizio aggiunge
qualcosa alla regola, o se la cosa onesta è seguirla.

## Una giornata

Alle **06:47**, ora italiana, un'attività programmata avvia una sessione di Claude nel
cloud. La sessione segue [PROCEDURA.md](PROCEDURA.md):
1. il motore aggiorna i conti (stop, target, funding sulle candele orarie della notte),
   rifà i portafogli a regole, calcola il quadro delle monete e i numeri del rischio, e
   registra l'open interest di oggi;
2. il **Cronista** porta i fatti: calendario e al massimo 5 notizie, con fonte e ora;
3. **Falco, Tartaruga, Spazzino, Ragioniere e Guardiano** scrivono la loro posizione in
   privato, nello stesso momento, senza vedersi:
   - cosa dice la regola;
   - una previsione con la sua probabilità;
   - cosa farebbe cambiare idea;
   - gli ordini a giudizio;
4. lo **Scettico** fa al massimo 2 domande, e chi è chiamato risponde;
5. il motore esegue gli ordini a giudizio, o li respinge se escono dalle regole;
6. il **Preside** chiude in 5 righe e dà i voti.

Ogni personaggio tiene un quaderno con:
- le sue regole e i suoi errori;
- le previsioni, che il motore verifica sui prezzi veri;
- la calibrazione, cioè quanto dice di essere sicuro contro quanto ci prende;
- gli autovoti accanto ai voti del Preside.

Il **lunedì** c'è il consiglio di classe:
- la settimana di ciascuno, regole contro giudizio;
- l'ora delle notizie e una lettura della biblioteca;
- al massimo 2 ipotesi nuove per la lista d'esame.

Il **primo lunedì del mese** c'è lo scrutinio, con le pagelle. Il Preside decide quanto
rischio può prendere ogni portafoglio a giudizio: 1%, 2,5% o 5%.

Alle **07:03** la «Scuola Cripto · riserva Opus» fa la riunione con Opus 5.5, ma solo se
quella delle 06:47 con Fable non è partita (aggiunta il 4/12/2026, dopo i giorni di scuola
ferma di inizio dicembre per il limite settimanale di Fable). Alle **13:17** «Scuola Cripto
· recupero» rifà la riunione solo se non c'è ancora. Alle **18:17** c'è un'ultima occasione,
«Scuola Cripto · recupero della sera». Le attività usano lo stesso abbonamento delle chat: se un lavoro
pesante consuma il limite d'uso, vengono rifiutate (è successo il 27 e il 28/11/2026).

## Perché fidarsi dei risultati

- **Il registro sigillato.** Dopo ogni riunione il motore sigilla le decisioni appena
  prese con un'impronta legata a quella della riunione precedente: ordini, esecuzioni,
  previsioni con le probabilità, capitali. Cambiare il passato romperebbe la catena. La
  pagina ricontrolla tutta la catena ogni volta che si apre (`trust.py`).
- **Il semaforo.** Ogni portafoglio ha un colore, deciso da criteri scritti prima di ogni
  risultato:
  - **grigio:** troppo presto, meno di 180 giorni e meno di 100 operazioni;
  - **rosso:** un calo oltre il 20%, o una perdita a campione completo;
  - **verde:** guadagna più dei contanti, il guadagno si distingue dal caso al 90%, cala al
    massimo del 20%, e per unità di calo rende più di BTC tenuto;
  - **giallo:** il resto.

  Solo dopo 365 giorni di verde di fila, il «veterano» della biblioteca, si può pensare a
  una piccola prova con soldi veri. Quella decisione è solo del proprietario.
- **Il giudizio contro la regola.** Per ogni agente il motore dice se il giudizio
  «aggiunge», «toglie» o se «non si sa ancora», con un intervallo al 90%.
- **Il revisore esterno.** Una volta al mese rifà tutti i conti dai dati grezzi.
- **La sentinella.** Due volte al giorno avvisa sul telefono se qualcosa non ha funzionato.

## Il controllo della sera

Ogni sera alle **20:41** il motore controlla se dalla riunione del mattino è successo
qualcosa di grosso ([SERA.md](SERA.md)). Gli allarmi sono scritti prima:
- BTC mosso del 7% o più;
- almeno 10 monete mosse del 10% o più;
- un portafoglio a giudizio giù del 4% o più;
- una cascata dell'open interest con BTC in calo.

Nelle sere tranquille la sessione scrive «tutto tranquillo» nella pagina e si ferma in
un minuto. Con un allarme c'è una riunione straordinaria breve: il bollettino del
Guardiano, cosa cambia per i quattro agenti con un portafoglio, eventuali ordini, e tre
righe del Preside.

## La palestra della domenica

Nella riunione le risposte vere arrivano piano: una previsione a 7 giorni si verifica dopo
7 giorni. Per allenarsi più in fretta, ogni **domenica alle 11:13** c'è la palestra
([PALESTRA.md](PALESTRA.md)).
- **I casi.** Falco, Tartaruga, Spazzino e Ragioniere ricevono 20 casi veri degli ultimi
  tre anni, metà del loro mestiere e metà a caso.
- **Cosa vedono.** Le ultime 30 candele e i numeri di quel giorno, senza moneta, senza
  data e con i prezzi riscalati a 100, così l'IA non può ricordarsi com'è finita.
- **Cosa decidono.** Per ogni caso: su o giù tra 7 giorni, con quale probabilità, e un
  piano con lo stop.
- **I voti.** Il motore guarda subito i 7 giorni dopo e dà i voti: la calibrazione delle
  probabilità e il risultato del piano in R. Gioca gli stessi casi anche con la regola
  scritta dell'agente, semplificata.
- **Dopo.** Ognuno legge i suoi errori e scrive una lezione, e una regola nuova solo se i
  numeri la sostengono. Lo Scettico controlla, e il consiglio del lunedì ne discute.

Nel quaderno di ogni agente ci sono due calibrazioni: quella della palestra e quella della
realtà. La palestra allena, ma l'esame vero resta il mercato di ogni giorno. Se dopo
qualche settimana la palestra non migliora le previsioni vere, si toglie.

Il primo trimestre va dal 26/11/2026 al 21/2/2027: [programma.md](programma.md).

## I file

| File | Cosa contiene |
| --- | --- |
| `data.py` | I prezzi, il funding e l'open interest di BingX, senza chiavi. |
| `binance.py` | Le candele e i volumi di Binance per la regola del Falco, senza chiavi (esame E15: la regola dipende dall'exchange di cui legge i volumi). |
| `rules.py` | I quattro portafogli a regole. |
| `judgment.py` | I quattro portafogli a giudizio, e la verifica delle previsioni. |
| `picture.py` | Il quadro delle monete e i numeri del Guardiano. |
| `gym.py` | La palestra: i casi anonimi del passato e i loro voti. |
| `school.py` | I comandi del motore. |
| `test_school.py` | Le prove del motore, senza rete. |
| `programma.md`, `programma.json` | Gli 88 giorni del trimestre, con le date. |
| `preside.md`, `agenti/*.md` | Chi sono i personaggi e come ragionano. |
| `PROCEDURA.md` | La riunione del mattino, passo per passo. |
| `PALESTRA.md` | La palestra della domenica, passo per passo. |
| `RICERCA.md` | La ricerca della domenica: ogni agente studia una sua domanda sul web. |
| `eventi.py`, `eventi.json` | Lo studio degli eventi: cosa hanno fatto i prezzi nei giorni dopo un tipo di evento (le decisioni della Fed, i crolli, le impennate), contro tutti gli altri giorni. |
| `agenda.py`, `agenda.json` | L'agenda: gli eventi futuri con una data ufficiale (banche centrali, dati americani). Ogni mattina il motore dice quelli dei prossimi 7 giorni; prima di un evento importante ogni agente scrive una previsione, e il motore tiene il conto a parte di quante ne azzecca. |
| `bigdata.py` | Le notizie di Bigdata.com per il Cronista: ogni mattina una ricerca sulle ultime 24 ore, salvata in un file che il Cronista legge per primo. La chiave non è nel codice: la aggiunge il proxy dell'ambiente. Ogni ricerca costa crediti (circa 32), quindi il comando controlla prima il saldo, non riprova dopo un errore e avvisa quando i crediti stanno per finire. |
| `pc-ufficio/` | Il salvataggio ogni ora dell'open interest dal PC dell'ufficio, senza Claude ([LEGGIMI.md](pc-ufficio/LEGGIMI.md)). |
| `storia.py` | Rifà i conti dei quattro portafogli a regole sugli anni passati. Le monete con la storia del funding incompleta restano fuori, e il risultato le elenca. |
| `SERA.md` | Il controllo della sera e la riunione straordinaria. |

## Il motore

Gira con il Python del desk, perché i portafogli a regole usano il codice della ricerca.
Da `trading-desk/`:

```
uv sync --frozen
uv run --frozen python ../crypto-school/school.py mark STATO.json OI.json
uv run --frozen python ../crypto-school/school.py giorno STATO.json OI.json CARTELLA
uv run --frozen pytest ../crypto-school/test_school.py -q
```

Le altre istruzioni sono in cima a `school.py`.

**Perché Binance per il Falco.** Dal 29/11/2026 il portafoglio a regole del Falco legge le
candele e i volumi di Binance dall'indirizzo pubblico dei soli dati di mercato
(`data-api.binance.vision`), che risponde anche dal cloud. Se Binance non risponde il conto
del giorno si ferma con un errore: non si torna in silenzio ai dati di BingX, perché su
quelli la regola è un'altra cosa.

**Perché BingX.** Bybit e Binance rifiutano le sessioni nel cloud per la loro posizione;
BingX risponde senza chiave. BingX non tiene la storia dell'open interest, quindi la
scuola la registra ogni mattina. Lo stato FRAGILE del Guardiano (esame E06) e l'idea dello
Spazzino sulle vendite forzate (esame E09) potranno usarla dopo qualche settimana.

## I limiti onesti

- **Gli agenti.** Non sono coscienti e non imparano da soli: ricordano solo quello che è
  scritto nei quaderni e nei verbali.
- **Il paper trading non è il conto vero.** Mancano lo slittamento dei crolli veri, gli
  ordini non eseguiti e il rischio dell'exchange.
- **Gli ordini a giudizio.** Si eseguono al prezzo del momento della riunione. Le posizioni
  si controllano sulle candele orarie, dalla prima ora intera dopo l'apertura.
- **L'abbonamento.** Le riunioni usano lo stesso abbonamento della scuola forex e dei desk.
  Gli agenti girano con il modello `sonnet` per consumare meno.
