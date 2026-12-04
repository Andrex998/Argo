# Il mondo di ARGO

Il proprietario vuole un mondo vivo, che in futuro diventi un gioco vero: ogni personaggio
è un «sim» indipendente. Ha il suo carattere, il suo segno zodiacale, i suoi pregi e i suoi
difetti, un umore che cambia con com'è andata la giornata. Vive con naturalezza, sempre al
centro del progetto comune: imparare il trading, laurearsi e fare soldi insieme.

Questo file è la rotta. Ogni chat lo legge prima di lavorare sul mondo, insieme all'ultimo
file in `.claude/sessioni/`. Scritta il 2/12/2026; il proprietario ha approvato i segni lo
stesso giorno.

## Le due regole d'oro

1. **Il mondo e il banco sono separati.**
   - **Il mondo:** carattere, segno, umore e giornata decidono come un personaggio vive e
     parla, con chi va d'accordo, che cosa propone e come reagisce.
   - **Il banco:** dimensione delle posizioni, leva, stop e limiti di rischio non dipendono
     mai dal mondo. Li decidono le regole e il motore. Anche la «convinzione» della Scuola
     Cripto resta dentro i limiti che il motore controlla.
   - **In pratica:** il carattere sta in `CARATTERI.md` e non si legge mai quando un
     personaggio scrive ordini, previsioni, voti o limiti di rischio. Nel portafoglio a
     giudizio è l'agente a scegliere rischio e stop, dentro i limiti del motore: lì il
     carattere non deve entrare. Lo ha deciso il proprietario il 2/12/2026.
   - **Il perché:** lo scopo è arrivare ai soldi veri con il patto in
     `trading-desk/PATTO-SOLDI-VERI.md`. Il segno zodiacale non prevede i mercati: è
     carattere, non segnale. Se entrasse nei numeri, i risultati sarebbero rumore e un anno
     di registro sigillato non varrebbe niente.
2. **Il mondo costa poco.**
   - **Nel browser, gratis:** i personaggi vivono nel campus (`campus/life.js`) senza
     consumare l'abbonamento.
   - **Il modello pensa solo quando serve:** la riunione del mattino, che già c'è, scrive
     anche la giornata di ognuno; «Fateli parlare» parte solo su richiesta.
   - **Prima di un lavoro pesante si dice quanto pesa.** Il 27/11 un lavoro con 14 agenti
     ha esaurito il limite d'uso e ha fatto saltare le riunioni.

## Chi abita il mondo

I segni, approvati dal proprietario il 2/12/2026, somigliano al mestiere di ognuno. Il
compleanno di ciascuno cade nel periodo del suo segno: ogni compleanno è un evento nel campus.

| Personaggio | Dove | Segno | Pregi | Difetti |
| --- | --- | --- | --- | --- |
| Preside | Scuola Cripto | Leone | guida, calma, ironia | orgoglio, vuole avere l'ultima parola |
| Falco | Scuola Cripto | Ariete | rapido, deciso, coraggioso | impulsivo: nella gara ha rischiato più di tutti contro la sua regola |
| Tartaruga | Scuola Cripto | Toro | paziente, costante, umile | testarda, lenta a cambiare idea |
| Spazzino | Scuola Cripto | Scorpione | freddo nel panico, intuito | sospettoso, rancoroso |
| Ragioniere | Scuola Cripto | Vergine | preciso, onesto con i conti | pignolo, si perde nei dettagli |
| Guardiano | Scuola Cripto | Cancro | protettivo, leale | ansioso, vede pericoli ovunque |
| Cronista | Scuola Cripto | Gemelli | curioso, brillante a raccontare | dispersivo, parla troppo |
| Scettico | Scuola Cripto | Acquario | indipendente, smaschera gli errori | bastian contrario, freddo |
| Macro | Forex, poi Cripto dal 5/1 | Sagittario | visione larga, entusiasmo | si innamora delle sue storie |
| Tecnico | Forex, poi Cripto dal 5/1 | Capricorno | metodo, disciplina | rigido, poco elastico |
| La Volpe, lo studente delle memecoin | Desk memecoin | Pesci | istinto, fantasia | si lascia trascinare dalle mode |

Sagittario, Capricorno e Acquario cadono durante l'anno di scuola: i compleanni del
Macro (dicembre), del Tecnico (gennaio) e dello Scettico (febbraio) si festeggiano nel
campus.

## La scheda dell'anima

Ogni personaggio ha una scheda, accanto al quaderno che esiste già (`memoria/<chi>`).

**Dove sta oggi la parte fissa:**
- `CARATTERI.md`, una sezione per personaggio, con le regole su quando si legge;
- `ANIMA` in `crypto-school/pagina/campus/gioco.js`, che la mostra nella scheda «I
  personaggi» del campus.

Il 2/12/2026 la parte fissa era nata dentro i file di lavoro dei personaggi
(`crypto-school/preside.md`, `crypto-school/agenti/*.md`, `fx-school/allievi/*.md`,
`memecoin-desk/studente/PROCEDURA.md`). Quei file si leggono anche quando si scrivono gli
ordini, quindi la sera stessa il proprietario ha deciso di spostarla in `CARATTERI.md`.

I compleanni: Preside 8/8, Falco 3/4, Tartaruga 12/5, Spazzino 9/11, Ragioniere 7/9,
Guardiano 1/7, Cronista 2/6, Scettico 13/2, Macro 18/12, Tecnico 9/1, Volpe 1/3. Se un
carattere cambia, va cambiato in tutti e due i posti.

- **Ciò che non cambia:**
  - segno e compleanno;
  - tre pregi e tre difetti;
  - che cosa lo rende felice e che cosa lo innervosisce;
  - le abitudini (orari, caffè, posti preferiti del campus).
- **Ciò che cambia ogni giorno, sempre dai fatti veri:**
  - **l'umore:** lo calcola già il campus dai risultati, dagli allarmi e dai voti;
  - **l'energia:** sonno, orari, giornate pesanti;
  - **la fiducia:** viene dalla sua calibrazione (chi prevede bene è più sicuro di sé);
  - **lo stress:** perdite, allarmi, voti bassi;
  - **«Com'è andata la giornata»:** due righe scritte dalla riunione del mattino, con i fatti
    del giorno prima.
- **I rapporti:** una tabella di simpatie che si muove con i fatti: chi ha avuto ragione su
  chi, chi ha difeso chi in riunione, le liti e le paci.
- **Gli episodi:** piccoli ricordi di vita accanto alle lezioni. Una lite sul funding, un
  compleanno, una previsione azzeccata.

## Come si vede nel campus

- **Le scelte:** `life.js` sceglie attività, incontri e battute anche in base a segno, umore,
  energia e rapporti. Oggi usa solo il mestiere e i dati. Così un Ariete stanco e in
  perdita si comporta diversamente da un Toro riposato.
- **Le battute:** i modelli già scritti, le battute del giorno scritte dalla riunione e
  «Fateli parlare».
- **Gli eventi:**
  - compleanni;
  - scadenze di mercato, dall'agenda della Scuola Cripto;
  - palestra, pagelle, fusione, laurea.
- **Più avanti:**
  - corpi 3D veri, con Meshy, dalle figure intere in `crypto-school/pagina/arte/`, dopo il
    rinnovo Higgsfield di dicembre;
  - voci (la capacità `tts` delle pagine) e musica.

## Le fasi

**Fase 1, fino alla laurea del 21/2/2027: il mondo privato, completo.**
1. ~~Il proprietario conferma o cambia i segni.~~ Fatto il 2/12/2026.
2. ~~Le schede dell'anima, visibili nella scheda «I personaggi» del campus.~~ Fatto il
   2/12/2026, in `CARATTERI.md` e nel campus (versione 11 della pagina).
3. La riunione del mattino scrive anche la giornata e i rapporti di ognuno: poche righe in
   più nella sessione che già gira, a ordini chiusi, leggendo `CARATTERI.md`.
4. `life.js` usa segno, umore, energia e rapporti.
5. Il 5/1 il Macro e il Tecnico entrano nel campus (`crypto-school/FUSIONE.md`), con i loro
   dormitori e i loro stemmi.
6. Compleanni ed eventi; la laurea con la tesi comune.

**Fase 2, primavera 2027: il mondo si mostra.**
- Corpi 3D veri, voci e musica.
- Una vetrina pubblica su Argo Studio, con storie e repliche delle riunioni in ritardo e
  senza segnali. Al pubblico non si danno consigli d'investimento.

**Fase 3, dopo almeno un anno di numeri sigillati: il gioco per altri.**
- **Il personaggio del giocatore:** ognuno crea il suo nello stesso mondo, con la sua
  scheda dell'anima.
- **Chi paga i pensieri:** da verificare che ogni personaggio possa «pensare» con il Claude
  del suo giocatore (la capacità `sample` delle pagine), così il costo non ricade su un solo
  abbonamento.
- **Il mondo condiviso:** con le capacità `db` e `room`. Se cresce, serve un backend vero
  (Supabase c'è già).
- **Prima di aprire:** le regole sulla consulenza finanziaria e sulla privacy, e un budget.

**Sempre, in parallelo:** il patto per i soldi veri segue le sue regole e non dipende dal
gioco.

## Come lavorano le chat

- Una chat alla volta sul ramo `claude/beautiful-feynman-6mv3m5`; le altre restano ferme
  (ferme non consumano).
- Una cosa per volta: si fa, si prova, si salva su GitHub, si aggiorna il file di sessione.
- Niente lavori pesanti nelle ore delle scuole:
  - 06:30-09:30 (riunione cripto e lezione forex);
  - 13:00-13:30, 15:30-16:00 e 18:00-18:30 (recuperi);
  - 20:30-21:30 (controllo della sera).

## Il prossimo passo

Fase 1, punto 3: la riunione del mattino scrive anche la giornata di ognuno (due righe con
i fatti veri), l'energia e i rapporti. Va in `crypto-school/PROCEDURA.md`, come poche righe in
più dopo che gli ordini sono chiusi (è l'unico passo che legge `CARATTERI.md`), in un documento
nuovo del database (per esempio `vita/<data>`). Poi il campus lo
mostra. È un lavoro leggero: farlo fuori dagli orari delle scuole.
