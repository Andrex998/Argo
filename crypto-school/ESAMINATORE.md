# L'Esaminatore: una proposta, non ancora attiva

Scritta il 29/11/2026 su richiesta del proprietario. **Niente di quello che c'è qui è
acceso:** serve a decidere se farlo.

## Perché

La scuola produce ipotesi più in fretta di quanto le provi. Arrivano dal Cronista, dalla
ricerca della domenica e dal consiglio del lunedì, ma gli esami li fa Claude in chat, quando
il proprietario lo chiede. Nella notte del 29/11 ne sono stati fatti sette in poche ore
(E07-A, E12-E15 e due misure): è il lavoro che fa avanzare il progetto, e oggi dipende da una
chat aperta.

## Cosa farebbe

Una volta a settimana, il martedì, un'attività programmata prende **una** ipotesi tra quelle
accettate dal consiglio del lunedì e la mette sotto esame. Non è un personaggio del campus:
è una sessione che scrive codice e conti.

## Lo schema fisso

L'Esaminatore non lavora a mano libera. Ogni esame segue gli stessi passi, quelli degli
esami E12-E15 (`trading-desk/research/london.py` è il modello):

1. **La scheda prima dei dati.** Scrive in biblioteca le regole esatte e i criteri per
   passare, e li salva su git **prima** di lanciare qualunque conto.
2. **Le prove prima del codice.** Ogni regola ha prove senza rete che ne fissano il
   comportamento.
3. **I dati.** Solo quelli già usati dalla scuola: perpetui di Binance dal sito pubblico
   (`research/unseen.py`), Twelve Data per oro e valute.
4. **I quattro criteri.** Sempre gli stessi: risultato dopo i costi sopra zero in due
   periodi, uno dei quali mai visto; meglio del 95% delle prove a caso; guadagno che non
   viene da un solo verso o da poche operazioni; abbastanza casi.
5. **L'esito in biblioteca**, con i numeri, anche quando non passa.

## I limiti

- **Non cambia mai una regola.** Un esame passato diventa una riga nel verbale del consiglio
  successivo. Decidere se una regola entra in un portafoglio resta al proprietario.
- **Un esame a settimana**, e solo ipotesi con una regola programmabile. Le altre le rimanda
  al consiglio con il motivo.
- **Il rischio vero:** un errore nel codice produce numeri sbagliati che sembrano veri. Per
  questo ogni esito porta la dicitura «esame automatico, da rivedere», e una volta al mese
  il proprietario chiede a Claude in chat di rifarne uno a campione.
- **Deve poter scrivere su git.** Le altre attività della scuola non fanno commit. Questa
  sì, su un ramo suo (`esami/<data>`), mai su quello che la scuola legge ogni mattina: così
  un esame sbagliato non può rompere la riunione.

## Quanto peserebbe

Non misurato. Un esame fatto in chat è costato tra 6 e 12 passaggi di lavoro; una sessione
dedicata, senza la storia di una chat lunga, dovrebbe pesare circa quanto una riunione del
mattino. Una volta a settimana.

## Cosa serve per accenderlo

1. Il sì del proprietario.
2. Una prima corsa di prova guardata passo per passo, su un'ipotesi di cui si conosce già
   l'esito (per esempio E12), per vedere se arriva allo stesso numero.
3. Il permesso di scrivere sul ramo degli esami.
