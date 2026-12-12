# Il patto per i soldi veri

Scritto il 29/11/2026 con il proprietario, a mente fredda. Dice a quali condizioni il
Falco (la regola delle rotture sui perpetui, l'unica promossa agli esami) passa dai soldi
finti a una cifra piccola vera, e quando si spegne. Serve a non decidere sull'onda di una
vincita o di una perdita.

Il patto non promette guadagni. Gli esami dicono che la regola ha retto sul passato, non
che reggerà domani: negli anni mai visti, sui dati di Bybit, ha fatto +2,5% con un calo del
27,7% (esame E20 in `research/biblioteca.md`).

## Le quattro scelte del proprietario

| Scelta | Valore |
| --- | --- |
| Cifra di partenza | **500 €**, una cifra che può perdere tutta senza problemi |
| Attesa in paper | **3 mesi e 50 operazioni chiuse**, tutte e due: non prima del 27/2/2027 |
| Stop totale | **-35%**: a 325 € si chiude tutto e si torna al paper |
| Exchange | **Bybit**, se il suo conto lo permette |

## Quando si può partire

Servono **tutte** queste condizioni. Ne manca una: si resta in paper.

1. **Il tempo.** Il desk dei perpetui è in paper dal 27/11/2026. Devono passare 3 mesi e
   devono esserci almeno 50 operazioni chiuse. Se al 27/2/2027 le operazioni sono meno di
   50, si aspetta.
2. **Il risultato in paper.** Sta dentro quello che gli esami fanno aspettare, con il
   metodo del protocollo d'esame (punto 9): il rendimento è sopra il 5° percentile di
   quello che la regola ha fatto sullo stesso numero di operazioni, e il desk non ha mai
   toccato il suo fermo del 25% di calo. Il conto si fa quel giorno e si scrive qui.
3. **Il desk fa quello che dice la regola.** Le operazioni fatte dal desk in paper
   coincidono con quelle che la regola rifatta avrebbe fatto negli stessi giorni, salvo
   differenze spiegate una per una. Il controllo c'è dal 3/12/2026
   (`research/desk_contro_regola.py`): gira sul PC e scrive ogni differenza con il suo
   motivo.
4. **Il conto.** Va verificato che dal conto italiano del proprietario su Bybit si possano
   usare i contratti perpetui. Se non si può, il patto resta fermo finché non si sceglie
   un altro exchange, e su quello la regola va misurata di nuovo. Il piano B è in
   `PIANO-B-EXCHANGE.md`: prima Kraken, poi OKX Europa.
5. **Le chiavi.** Solo di trading, con i prelievi disattivati. Stanno solo nel file `.env`
   del PC.
6. **L'esecuzione vera.** Oggi il desk dei perpetui sa solo simulare. La parte che manda
   ordini veri va scritta, provata con le sue prove e poi con un ordine della dimensione
   minima, prima di usare i 500 €.
7. **La richiesta.** Il proprietario lo chiede in chiaro in chat, quel giorno. Il comando
   lo lancia lui dal suo PC: Claude lo propone e non lo esegue.

## Come si parte

- Con 500 € e con le stesse regole del paper, senza cambiarne nessuna nel passaggio:
  rischio dell'1,5% a operazione (circa 7,50 €), stop al massimo al 12%, leva al massimo
  3, una posizione al massimo il 33% del capitale e tutte insieme il 150%.
- I fermi del desk restano accesi: niente entrate nuove dopo un -3% in un giorno, fermo al
  -25% dal massimo.
- Il desk in paper continua a girare accanto, per confronto.

## Quando si spegne

Basta **una** di queste. Si chiudono le posizioni e si torna al solo paper.

- **Il capitale scende a 325 €** (-35% dei 500 €). Non si rimettono soldi per «recuperare».
- **Un errore tecnico:** un ordine diverso da quello deciso, una posizione senza stop, un
  prezzo o una quantità sbagliati. Ci si ferma subito, anche se si sta guadagnando.
- **Il desk vero si allontana dalla regola:** fa operazioni che la regola rifatta non
  avrebbe fatto, senza una spiegazione.
- **Il proprietario lo chiede**, per qualsiasi motivo.

## Cosa non si fa mai

- Aggiungere soldi, alzare il rischio o la leva prima di 3 mesi e 50 operazioni vere.
- Fare operazioni a mano sullo stesso conto: renderebbero i conti illeggibili.
- Cambiare una regola dopo una perdita senza un esame scritto prima.
- Usare chiavi che possono prelevare.

## Dopo 3 mesi e 50 operazioni vere

Si confronta il risultato vero con il paper e con gli esami, e il proprietario sceglie:
continuare così, raddoppiare al massimo la cifra, oppure fermarsi. La scelta si scrive qui.

## Cosa manca oggi, in ordine

1. Far girare sul PC il controllo «desk contro regola» (condizione 3): la prima volta
   adesso, poi ogni settimana, leggendo le differenze.
2. La verifica del conto Bybit e delle chiavi (condizioni 4 e 5): la fa il proprietario.
3. L'esecuzione vera dei perpetui, con le sue prove (condizione 6).
4. Un consiglio del commercialista su come si dichiarano i guadagni e le perdite.

## Registro

- 29/11/2026: patto scritto. Il desk è in paper dal 27/11, 0 posizioni aperte. Esami della
  regola: E15 (perpetui di Binance), E19 (spot di Binance), E20 (Bybit).
- 2/12/2026, condizione 4, prima verifica dalle foto dell'app (23:46). Il conto sembra sulla
  piattaforma globale di Bybit: ci sono Futures, Options e TradFi, e la leva arriva a 100x.
  I contratti perpetui si vedono e il modulo d'ordine è attivo; il saldo è zero, quindi
  nessun ordine è stato provato. Il rischio: il 29/6/2026 Bybit ha annunciato che toglierà
  poco alla volta i servizi globali ai residenti dei 29 paesi europei, Italia compresa, con
  un preavviso; il sito europeo, bybit.eu, oggi non ha i perpetui. Se arriva il preavviso,
  la condizione 4 cade e vale quello che dice: un altro exchange, e la regola si misura di
  nuovo sui suoi dati. Da fare: aprire un perpetuo cripto (BTCUSDT) e cercare nelle email
  di Bybit un avviso sul passaggio a Bybit EU.
- 3/12/2026: costruiti il controllo «desk contro regola» (`research/desk_contro_regola.py`,
  condizione 3) e il battito con l'avviso sul telefono (`DESK_PERPS_HEARTBEAT_URL`, vedi il
  README). Su dati finti, con il desk che segue la regola, il controllo trova zero
  differenze. Sui dati veri va lanciato dal PC: il cloud non raggiunge Bybit.
- 3/12/2026: scritto il piano B per l'exchange (`PIANO-B-EXCHANGE.md`), per il caso che
  Bybit tolga i perpetui. Prima scelta Kraken, seconda OKX Europa. Se le regole europee
  portano la leva massima a 2, al desk basta: fa le stesse operazioni con più margine
  fermo. Su qualsiasi exchange europeo il desk va adattato (USD o USDC invece di USDT,
  open interest per la regola C, funding) e la regola va misurata di nuovo sui suoi dati.
  Oggi non cambia niente.
