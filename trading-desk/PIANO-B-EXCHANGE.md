# Piano B per l'exchange

Scritto il 3/12/2026. Dice cosa fare se Bybit toglie i contratti perpetui a chi vive in
Italia: quale exchange usare al suo posto, cosa cambia nel desk e cosa vuol dire per il
patto (`PATTO-SOLDI-VERI.md`, condizione 4). Oggi non cambia niente: il desk dei perpetui
resta in paper sui dati di Bybit.

Dove c'è scritto **non confermato**, l'informazione viene da articoli o da estratti di
ricerca, non dalla pagina ufficiale: va verificata prima di usarla.

## In breve

- **Prima scelta: Kraken.** È autorizzato in Europa, vende perpetui ai clienti europei e
  ha anni di storia sugli stessi contratti: si può rifare l'esame della regola sui suoi
  dati.
- **Seconda scelta: OKX Europa.** Ha più monete del desk, ma i suoi contratti esistono
  solo da aprile 2026.
- **Una leva massima di 2 basta al desk.** Le regole europee potrebbero imporla. Con leva
  2 il desk fa le stesse operazioni.
- **Per qualsiasi piano B il desk va adattato.** Oggi legge solo contratti in USDT, e in
  Europa l'USDT sta uscendo.
- **Sul nuovo exchange la regola va misurata di nuovo**, come dice il patto, prima di
  usare soldi veri.

## Perché serve

- Il 29/6/2026 Bybit ha annunciato che limiterà poco alla volta i servizi della sua
  piattaforma globale per chi vive in 29 paesi europei, Italia compresa [1].
  - Prima di ogni passo darà un preavviso con le scadenze, e i fondi restano accessibili.
  - Quali servizi chiudono, e quando, l'avviso non lo dice.
  - Il 2/12 il conto del proprietario vedeva ancora i perpetui: è la prima verifica nel
    registro del patto.
- Il sito europeo, bybit.eu, ha una licenza MiCA austriaca, ma offre solo spot e margine,
  senza perpetui [2]. In ccxt `bybiteu` non ha contratti.
- A settembre il capo di Bybit diceva che la licenza europea per i derivati (MiFID)
  sarebbe arrivata «in circa due mesi» [3]. Non risulta ancora arrivata (non confermato).
  Se arriva e bybit.eu offre i perpetui, si guarda per primo.

## Tre regole europee che valgono per ogni exchange

### 1. La leva può scendere a 2, e al desk basta

- Il 24/2/2026 l'ESMA, l'autorità europea dei mercati, ha scritto che i derivati venduti
  come «perpetual futures» possono rientrare nelle regole sui CFD. Conta come funziona il
  contratto, non il nome [4][5].
- In Italia, per i CFD sulle cripto, la CONSOB fissa una leva massima di 2 per i clienti
  al dettaglio (Delibera 20976) [6].
- Quindi, su un perpetuo vero venduto da un exchange europeo, il proprietario potrebbe
  avere al massimo leva 2. Dipende dall'exchange e dall'autorità del suo paese.
- **Per il desk va bene.** Il patto dice «leva al massimo 3». Il desk tiene al massimo
  5 posizioni: ognuna arriva al massimo al 33% del capitale, tutte insieme al 150%.
  - Con leva 3 il margine bloccato arriva al massimo a circa il 55% del capitale.
  - Con leva 2 arriva al massimo a circa l'83%.
  - Sotto circa 1,7 il margine non basterebbe più per 5 posizioni piene.
- Con leva 2, quindi, il desk fa le stesse operazioni: cambia solo quanto margine resta
  fermo.
  - Il rischio di ogni operazione non cambia: 1,5% allo stop.
  - La liquidazione resta molto più lontana dello stop: circa il 49% contro uno stop
    massimo del 12%.
  - Il calcolo viene dal codice del desk (`desk/perps.py`, `margin_for` ed `evaluate`).
  - L'impostazione sarebbe `DESK_PERPS_MAX_LEVERAGE=2`. Si cambia solo il giorno che
    serve, e prima si spiega.

### 2. L'USDT esce dall'Europa

- L'8/10/2026 l'ESMA ha chiesto agli operatori autorizzati di chiudere, entro l'8/1/2027,
  i servizi sulle stablecoin non conformi a MiCA [7][8].
  - L'USDT è il caso più citato. L'USDC è conforme.
  - Sono fonti di stampa: il testo dell'ESMA non l'ho letto.
- I perpetui degli exchange europei sono quindi in dollari (USD) o in USDC.
- Il desk invece legge solo contratti in USDT. Lo dicono:
  - `PERPS_QUOTE = "USDT"` in `desk/config.py`;
  - il contratto guida `BTC/USDT:USDT` in `desk/perps.py`;
  - gli stessi nomi nelle ricerche.
- Per qualsiasi piano B va cambiato, con le sue prove.

### 3. Le tasse

- Dal 2026 le plusvalenze sulle cripto pagano il 33%. Per i derivati sulle cripto le
  fonti dicono 26% o 33% [9]. Lo decide il commercialista: è già il punto 4 di «Cosa
  manca oggi» nel patto.
- Con un exchange estero nessuno trattiene le imposte al posto del proprietario [9].
  - I guadagni vanno nella dichiarazione, nel quadro RT.
  - Le cripto e i conti esteri vanno nel quadro RW, con un'imposta dello 0,2% sulle
    cripto.
- Gli exchange europei autorizzati mandano anche i dati dei clienti al Fisco (DAC8). Il
  primo invio è entro il 30/6/2027 [10].

## I candidati

### 1. Kraken: la prima scelta

| | |
| --- | --- |
| Chi | Payward Europe Digital Solutions (CY) Ltd, licenza MiFID II di Cipro. Vende perpetui ai clienti europei dal 20/5/2025 [11][12] |
| Contratti | Gli stessi della piattaforma globale (per esempio PF_XBTUSD), in dollari. Sette monete del desk (BTC ETH XRP ADA BCH LINK FIL) si scambiano dal 22/3/2022 [13] |
| Leva | Fino a 10 secondo Kraken [11]. Sono perpetui veri, quindi per i clienti al dettaglio può scendere a 2 |
| Commissioni | 0,02% per chi aspetta nel libro, 0,05% per chi prende subito [14]. Bybit: 0,055% |
| Funding | Ogni ora. Su Bybit di solito ogni 8 ore |
| Monete del desk | Almeno 22 su 34 [13]: BTC ETH XRP BNB ADA LINK LTC BCH XMR ZEC ETC HBAR ICP INJ TAO ENA FIL HYPE QNT AAVE UNI TON. BNB, XMR, TAO e ZEC sono solo in una versione precedente della pagina. Le altre 12 sono da verificare |
| ccxt | `krakenfutures` legge le candele (anche a 4 ore) e lo storico del funding, ma non lo storico dell'open interest |

**Perché è la prima scelta:**
- è l'unico exchange autorizzato in Europa con anni di storia sugli stessi contratti, che
  basta per rifare l'esame della regola come E20 su Bybit;
- il suo modulo in ccxt è maturo;
- il desk spot è già scritto per Kraken, che è il suo exchange di partenza.

**Da verificare prima di sceglierlo:**
- **Quanta storia dà davvero la sua API.** Le date dei contratti sono nelle pagine di
  Kraken, ma quante candele restituisca l'API non è documentato. Dal cloud Kraken non
  risponde: va provato dal PC.
- **La leva che vede un cliente italiano.** Kraken ha una pagina «Modifiche alle offerte
  di Derivatives per i clienti EEA» [15]: da qui non si legge, va letta.
- **Le chiavi API.** In Europa i derivati stanno in un sotto-conto con le sue chiavi
  [16]. Non è confermato che ccxt funzioni così senza modifiche.

### 2. OKX Europa: la seconda scelta

| | |
| --- | --- |
| Chi | OKX Europe Markets Ltd, licenza MiFID di Malta. Vende gli «X-Perps» dal 15/4/2026 nei 30 paesi del SEE, ma non ovunque dallo stesso giorno. Serve un test di adeguatezza [17] |
| Contratti | Futures con scadenza a 5 anni: non sono perpetui veri, quindi per ora restano fuori dalle regole sui CFD, e la leva fino a 10 è più al sicuro [17] |
| Commissioni | 0,02% e 0,05%, come Kraken [18] |
| Funding | Ogni 4 o 8 ore |
| Monete del desk | 18 confermate [19]: BTC ETH SOL XRP ADA LTC SUI BNB TRX LINK TAO HYPE AVAX BCH ZEC TON NEAR ENA. Forse fino a 32 (non confermato). QNT e XMR non ci sono |
| ccxt | `myokx` (eea.okx.com) legge anche l'open interest, ma gli X-Perps vanno attivati a mano nelle sue opzioni (non provato) |

**Contro:** i contratti esistono solo da aprile 2026, e l'API dà il funding solo degli
ultimi 3 mesi [20]. Per un esame su più anni servono i dati di OKX globale, o quelli di
Bybit, come approssimazione.

### Gli altri, e perché no

- **Coinbase Europa:** futures a 5 anni da marzo 2026, ma solo 3 monete del desk
  confermate (BTC ETH SOL). In ccxt non ha le candele a 4 ore, e l'accesso via API non è
  documentato.
- **Bitstamp:** perpetui da aprile 2026, 9 monete al lancio. In ccxt legge i contratti ma
  non gestisce le posizioni. L'Italia non è confermata.
- **Binance:** nessuna licenza MiCA. Dal 1/7/2026 ha limitato i servizi agli utenti
  italiani.
- **Bitget e Deribit:** nessuna licenza europea trovata.
- **Bybit EU, Bitvavo e Gate EU:** solo spot e margine.
- **Bitpanda:** il suo prodotto con leva è un CFD (leva 2) e non è in ccxt.
- **Crypto.com:** ha una licenza MiFID, ma nessun perpetuo trovato per l'Europa (non
  confermato).
- **One Trading:** solo BTC, ETH e XRP, in euro. Per i privati è confermato solo in
  Germania, Paesi Bassi e Austria.
- **Exchange decentralizzati (Hyperliquid, dYdX):** nessuna autorizzazione europea,
  quindi nessuna tutela per il cliente.

## Cosa cambia nel desk con Kraken

Nessuna di queste modifiche è fatta. Si fanno solo se si passa al piano B, ognuna con le
sue prove.

1. **La valuta.** Da USDT a USD: in ccxt i contratti si chiamano `BTC/USD:USD`.
2. **La regola C.** Il desk entra solo se l'open interest della moneta è cresciuto nelle
   ultime 24 ore. Lo legge con ccxt (`open_interest_growth` in `desk/market.py`), che per
   Kraken non ha lo storico. Ci sono due strade:
   - il desk registra da sé l'open interest ogni ora, e dopo un giorno ha il confronto;
   - lo legge dall'API di Kraken, se ha lo storico (non verificato).

   Spegnere la regola C vorrebbe dire cambiare una regola: serve prima un esame scritto.
3. **Il funding ogni ora.** Il desk legge l'intervallo dal contratto solo su Bybit;
   altrove conta il funding ogni 8 ore (`funding_interval` in `desk/market.py`). Con
   Kraken va contato ogni ora, o il paper paga meno funding del vero.
4. **Commissioni e leva.** Sono impostazioni del `.env`: `DESK_PERPS_FEE_RATE=0.0005` e,
   se serve, `DESK_PERPS_MAX_LEVERAGE=2`.
5. **I controlli.** Anche l'esame E20 (`research/bybit_esame.py`) e il controllo «desk
   contro regola» (`research/desk_contro_regola.py`) leggono Bybit con i nomi in USDT:
   vanno adattati.
6. **Meno monete.** Con 22 monete invece di 34 il desk fa meno operazioni. Lo misura il
   nuovo esame.

## Cosa vuol dire per il patto

- **Oggi niente.** Bybit resta l'exchange del patto finché il conto permette i perpetui.
- **Se arriva il preavviso di Bybit**, la condizione 4 cade, e si procede così:
  1. si sceglie l'exchange: Kraken, oppure OKX se Kraken non va bene dall'Italia o non
     dà abbastanza storia;
  2. si adatta il desk (sezione sopra), con le sue prove;
  3. si misura di nuovo la regola sui dati del nuovo exchange. Le regole dell'esame si
     scrivono prima di guardare i risultati, come per E20;
  4. il desk gira in paper sul nuovo exchange;
  5. solo dopo il patto riparte. Il proprietario decide se il tempo già fatto in paper
     su Bybit vale, in tutto o in parte, e la scelta si scrive nel registro del patto.
- **Un modo per non perdere tempo** (da decidere): fare subito i passi 2 e 3 e far
  girare un secondo desk dei perpetui in paper su Kraken, accanto a quello su Bybit.
  - Così, se il preavviso arriva, il nuovo exchange ha già mesi di paper.
  - Costa lavoro adesso, e il PC fa girare un desk in più.

## Cosa può fare il proprietario adesso, senza depositare niente

- Cercare nelle email di Bybit un avviso sul passaggio a Bybit EU. È già nel registro
  del patto.
- Se ha un conto Kraken, o lo apre: guardare nell'app se i Futures sono disponibili
  dall'Italia, e quale leva massima mostra per BTC. Nessun deposito, nessun ordine.

## Limiti di questa ricerca

- La rete del cloud blocca gli exchange e i siti delle autorità.
  - Molte informazioni vengono da articoli e da estratti di ricerca, non dalle pagine
    ufficiali.
  - Le API di Bybit rispondono 403, un blocco per paese. Kraken non risponde.
- Le funzioni di ccxt le ho controllate sulla versione installata nel desk (4.5.92).
  Nessuna chiamata a Kraken o a OKX è riuscita da qui.
- Le offerte degli exchange cambiano: vanno ricontrollate il giorno in cui si sceglie.

## Fonti

1. Bybit, avviso per gli utenti del SEE (29/6/2026):
   https://announcements.bybit.com/en/article/important-notice-for-users-in-the-european-economic-area-eea--blt4135ab861456d7bf/
2. CoinDesk (26/4/2026):
   https://www.coindesk.com/policy/2026/04/26/mica-s-not-enough-bybit-ceo-says-firms-need-other-licenses-to-turn-a-profit-in-europe
3. CoinDesk (10/9/2026):
   https://www.coindesk.com/business/2026/09/10/crypto-exchange-giant-bybit-to-offer-european-super-app-with-stocks-derivatives
4. ESMA, dichiarazione del 24/2/2026 (ESMA35-243228190-8024):
   - pagina: https://www.esma.europa.eu/node/228326
   - testo: https://www.dirittobancario.it/wp-content/uploads/2026/02/Dichiarazione-ESMA-24-febbraio-2026-ESMA35-243228190-8024.pdf
5. Finance Magnates (24/2/2026):
   https://www.financemagnates.com/forex/regulation/esma-tells-firms-perpetual-futures-fall-under-eu-cfd-rules/
6. CONSOB, Delibera 20976 (2019): https://www.consob.it/documents/1912911/1937993/d20976.pdf
7. CoinDesk (8/10/2026):
   https://www.coindesk.com/policy/2026/10/08/eu-securities-regulator-gives-crypto-platforms-3-months-to-remove-unauthorized-stablecoins
8. Capmad:
   https://www.capmad.com/post/esmas-8-october-2026-opinion-gives-three-months-to-exit-nonmica-stablecoins-putting-usdt-in-the-spotlight
9. Tasse:
   - https://www.studiomesina.it/news-insights/tassazione-delle-criptovalute-in-italia
   - https://www.tassetrading.it/criptovalute/
10. Agenzia delle Entrate, DAC8:
    https://www.agenziaentrate.gov.it/portale/web/english/crypto-assets-operator-dac8-
11. Kraken, il lancio in Europa (20/5/2025):
    https://www.businesswire.com/news/home/20250520169459/en/Kraken-Launches-Europes-Largest-Regulated-Futures-Offering-Strengthening-Market-Leading-Position-in-the-Region
12. CoinDesk (20/5/2025):
    https://www.coindesk.com/business/2025/05/20/kraken-rolls-out-regulated-crypto-derivatives-in-europe
13. Kraken, i contratti per i clienti del SEE:
    https://support.kraken.com/articles/perpetual-contract-specifications-for-clients-in-the-eea
14. Kraken, le commissioni dei derivati nel SEE:
    https://support.kraken.com/articles/fees-for-derivatives-trading-eea
15. Kraken, le modifiche alle offerte per i clienti del SEE:
    https://support.kraken.com/it/articles/derivatives-offerings-for-eea-clients
16. Kraken, i sotto-conti dei derivati nel SEE:
    https://support.kraken.com/articles/understanding-derivatives-subaccounts-eea
17. OKX, il lancio degli X-Perps (15/4/2026):
    https://www.businesswire.com/news/home/20260415510125/en/OKX-Launches-X-Perps-in-Europe-MiFID-Regulated-Crypto-Derivatives-with-up-to-10x-Leverage
18. OKX, le commissioni degli X-Perps:
    https://www.okx.com/en-eu/help/okx-x-perps-eea-fees-overview
19. OKX, le nuove coppie (maggio e giugno 2026):
    - https://www.okx.com/en-eu/learn/x-perps-new-pairs-tao-bnb-hype-link-trx-may-2026
    - https://www.okx.com/en-us/learn/x-perps-avax-bch-zec-ton-eea
    - https://www.okx.com/en-us/help/okx-to-list-wldusd-nearusd-and-enausd-expiry-perps-x-perp
20. OKX, la documentazione dell'API v5: https://www.okx.com/docs-v5/en/
