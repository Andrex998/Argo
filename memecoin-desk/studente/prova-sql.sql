-- Prove dello studente sul database, con il DexScreener finto di prova-sql-ambiente.sql.
-- Le lancia prova-sql.sh. La prima prova che fallisce ferma tutto con "FALLITA: ...".
-- I numeri attesi di A, B e D sono quelli di piano.mjs (simBuy, simSell): stessa matematica.
\set QUIET on
set client_min_messages = error;
\o /dev/null

create table prova_esiti (n serial, nome text);
create function prova(cond boolean, nome text) returns void language plpgsql as $$
begin
  if cond is distinct from true then raise exception 'FALLITA: %', nome; end if;
  insert into prova_esiti(nome) values (nome);
end $$;
create function prezzo(m text, p text, l text default '200000') returns void language sql as $$
  insert into prova_dex values (m, p, l)
  on conflict (mint) do update set price = excluded.price, liq = excluded.liq;
$$;
create function compra(m text, usd numeric, piano jsonb, limite numeric default null)
returns bigint language sql as $$
  insert into studente_ordini(kind, mint, symbol, usd, plan, reason, max_price)
  values ('buy', m, upper(m), usd, piano, 'prova', limite) returning id;
$$;
create function ordina(k text, m text, piano jsonb default null, pct numeric default null)
returns bigint language sql as $$
  insert into studente_ordini(kind, mint, plan, sell_pct, reason)
  values (k, m, piano, pct, 'prova') returning id;
$$;
create function pos(m text) returns studente_posizioni language sql as $$
  select * from studente_posizioni where mint = m order by id desc limit 1;
$$;
create function nota(i bigint) returns text language sql as $$
  select status || ': ' || coalesce(note, '') from studente_ordini where id = i;
$$;
create function stato() returns studente_stato language sql as $$
  select * from studente_stato where id = 1;
$$;
create function eventi(k text) returns bigint language sql as $$
  select count(*) from studente_eventi where kind = k;
$$;

-- A. Acquisto con un piano completo
select prezzo('AAA', '1');
select compra('AAA', 1000, '{"stop_pct":35,"trail_activate_pct":100,"trail_pct":30,"moon":true,
  "targets":[{"gain_pct":300,"sell_pct":30},{"gain_pct":100,"sell_pct":40}]}') as o1 \gset
select studente_apply_orders();
select prova(nota(:o1) = 'done: ', 'A1 acquisto eseguito');
select prova(abs((pos('AAA')).qty - 967.8903239191759) < 1e-6, 'A2 quantita'' come simBuy');
select prova((pos('AAA')).plan->'targets'->0->>'gain_pct' = '100', 'A3 gradini in ordine di guadagno');
select prova(abs((pos('AAA')).stop_price - 0.65) < 1e-12, 'A4 stop iniziale a -35%');
select prova((stato()).cash = 9000 and (stato()).trades_opened = 1, 'A5 la cassa scende di 1.000 $');

-- B. Primo gradino: a +110% vende il 40% del lotto e il trailing si accende
select prezzo('AAA', '2.1');
select studente_exits();
select prova(abs((pos('AAA')).qty - 0.6 * 967.8903239191759) < 1e-6, 'B1 venduto il 40% del lotto');
select prova(abs((pos('AAA')).realized_usd - 788.17543942472) < 1e-6, 'B2 incasso come simSell');
select prova((pos('AAA')).trailing_active and abs((pos('AAA')).stop_price - 1.47) < 1e-12,
  'B3 trailing acceso, stop a 1,47');
select prova((pos('AAA')).next_target = 1 and (stato()).partial_sells = 1, 'B4 si passa al gradino dopo');
select prova(abs((stato()).cash - (9000 + 788.17543942472)) < 1e-6, 'B5 l''incasso entra in cassa');

-- C. Un prezzo assurdo per un attimo (14 volte l'ultimo): non si vende e non si sposta niente
select prezzo('AAA', '30');
select studente_exits();
select prova((pos('AAA')).anomaly_ticks = 1 and (pos('AAA')).peak_price = 2.1
  and (pos('AAA')).next_target = 1, 'C1 salto sospetto: si aspetta');
select prova(eventi('sospetto') = 1, 'C2 il salto e'' scritto negli eventi');
select prezzo('AAA', '2.2');
select studente_exits();
select prova((pos('AAA')).anomaly_ticks = 0 and (pos('AAA')).peak_price = 2.2,
  'C3 lettura sbagliata dimenticata');

-- D. Luna a gradini: a 5 vende il gradino del +300%, a 9 il trailing sale, a 6 chiude il resto
select prezzo('AAA', '5');
select studente_exits();
select prova(abs((pos('AAA')).qty - 0.3 * 967.8903239191759) < 1e-6, 'D1 gradino +300%: un altro 30%');
select prezzo('AAA', '9');
select studente_exits();
select prova((pos('AAA')).status = 'open' and abs((pos('AAA')).stop_price - 6.3) < 1e-12,
  'D2 luna: il resto corre, stop a 6,3');
select prezzo('AAA', '6');
select studente_exits();
select prova((pos('AAA')).status = 'closed' and (pos('AAA')).exit_reason = 'TRAIL_STOP',
  'D3 il trailing chiude il resto');
select prova(abs((pos('AAA')).pnl_usd - 2860.5767986515284) < 1e-6, 'D4 guadagno come piano.mjs');
select prova((stato()).wins = 1 and (stato()).trades_closed = 1, 'D5 conta come vincita');

-- E. Crollo vero (rug) sotto lo stop: 3 controlli di attesa, al 4o lo stop vende al prezzo vero
select prezzo('BBB', '1');
select compra('BBB', 500, '{"stop_pct":35}');
select studente_apply_orders();
select prezzo('BBB', '0.05');
select studente_exits();
select studente_exits();
select studente_exits();
select prova((pos('BBB')).status = 'open' and (pos('BBB')).anomaly_ticks = 3, 'E1 crollo: tre controlli di attesa');
select studente_exits();
select prova((pos('BBB')).exit_reason = 'STOP_LOSS' and (pos('BBB')).exit_price = 0.05,
  'E2 al 4o lo stop vende al prezzo vero');
select prova((pos('BBB')).pnl_usd < -450 and (stato()).losses = 1, 'E3 una perdita vera, contata');

-- F. DexScreener giu': niente conti inventati e niente monete date per sparite; l'acquisto aspetta
select prezzo('CCC', '1');
select compra('CCC', 300, '{"stop_pct":50}');
select studente_apply_orders();
update prova_api set status = 500;
select prova((studente_exits())->>'reason' = 'prezzi non disponibili', 'F1 controllo saltato');
select studente_exits();
select prova((pos('CCC')).missing_ticks = 0 and eventi('errore') = 1,
  'F2 nessuna moneta data per sparita, un solo avviso');
select prezzo('DDD', '1');
select compra('DDD', 300, '{"stop_pct":50}') as o4 \gset
select studente_apply_orders();
select prova(nota(:o4) = 'pending: ', 'F3 l''acquisto aspetta che DexScreener torni');
update prova_api set status = 200;
select studente_apply_orders();
select prova(nota(:o4) = 'done: ', 'F4 poi si esegue');
update prova_api set body = '{"schemaVersion":"1.0.0"}';
select prova(studente_prezzi(array['DDD']) is null, 'F5 risposta che non e'' una lista: nessun prezzo');
update prova_api set body = '[{"baseToken":{"address":"HHH"},"priceUsd":"1.0","liquidity":{"usd":5000}},
  {"baseToken":{"address":"HHH"},"priceUsd":"2.0","liquidity":{"usd":90000}},
  {"baseToken":{"address":"SOL"},"quoteToken":{"address":"HHH"},"priceUsd":"150","liquidity":{"usd":900000}},
  {"baseToken":{"address":"NEG"},"priceUsd":"-5","liquidity":{"usd":9000}}]';
select prova(studente_prezzi(array['HHH','NEG'])->'HHH'->>'price' = '2.0',
  'F6 piu'' pool: vale quella con piu'' liquidita''');
select prova(not (studente_prezzi(array['HHH','NEG']) ? 'SOL'), 'F7 si usano solo le monete chieste');
select prova(not (studente_prezzi(array['HHH','NEG']) ? 'NEG'), 'F8 prezzo negativo: ignorato');
update prova_api set body = null;

-- G. Moneta sparita dalla risposta (DexScreener risponde): si conta; al 120o controllo vale zero
delete from prova_dex where mint = 'CCC';
select studente_exits();
select prova((pos('CCC')).missing_ticks = 1 and (pos('CCC')).status = 'open',
  'G1 un controllo senza la moneta: si aspetta');
select (stato()).cash as cassa_g \gset
update studente_posizioni set missing_ticks = 119 where mint = 'CCC';
select studente_exits();
select prova((pos('CCC')).exit_reason = 'DATA_LOST' and (pos('CCC')).pnl_usd = -300,
  'G2 al 120o controllo vale zero');
select prova((stato()).cash = :cassa_g, 'G3 la cassa non riceve niente');

-- H. Acquisti respinti, ognuno con il suo motivo
select prezzo('EEE', '1', '20000');
select compra('EEE', 100, '{"stop_pct":"35"}') as h1 \gset
select compra('EEE', 100, '{"stop_price":0.8}') as h2 \gset
select compra('EEE', 100, '{"stop_pct":35}', 0.9) as h3 \gset
select compra('EEE', 6000, '{"stop_pct":35}') as h4 \gset
select compra('EEE', 2500, '{"stop_pct":35}') as h5 \gset
select compra('DDD', 100, '{"stop_pct":35}') as h6 \gset
select compra('ZZZ', 100, '{"stop_pct":35}') as h7 \gset
select compra('EEE', 100, '{"trail_pct":20}') as h8 \gset
select compra('EEE', 0.1, '{"stop_pct":35}') as h9 \gset
insert into studente_ordini(kind, mint) values ('scambia', 'EEE') returning id as h10 \gset
select studente_apply_orders();
select prova(nota(:h1) like 'rejected: piano non valido: stop_pct%', 'H1 stop scritto come testo');
select prova(nota(:h2) like 'rejected: all''acquisto lo stop%', 'H2 stop_price all''acquisto');
select prova(nota(:h3) like 'rejected: prezzo salito%', 'H3 prezzo sopra il limite');
select prova(nota(:h4) like 'rejected: oltre il 40% del capitale%', 'H4 oltre il 40% del capitale');
select prova(nota(:h5) like 'rejected: oltre il 10% della liquidita%', 'H5 pool troppo piccola');
select prova(nota(:h6) like 'rejected: c''e'' gia''%', 'H6 moneta gia'' in portafoglio');
select prova(nota(:h7) like 'rejected: nessun prezzo%', 'H7 moneta sconosciuta a DexScreener');
select prova(nota(:h8) like 'rejected: piano non valido: trail_pct e trail_activate_pct%',
  'H8 trailing senza soglia');
select prova(nota(:h9) like 'rejected: importo troppo piccolo%', 'H9 importo che non copre i costi');
select prova(nota(:h10) like 'rejected: tipo di ordine sconosciuto%', 'H10 ordine sconosciuto');
select prova(pos('EEE') is null, 'H11 nessuna posizione aperta per errore');

-- I. Cambi di piano: stop a un prezzo, poi stop in percentuale e gradini nuovi, piano sbagliato
select ordina('adjust', 'DDD', '{"stop_price":1.0}') as i1 \gset
select studente_apply_orders();
select prova(nota(:i1) = 'done: ' and (pos('DDD')).stop_price = 1.0
  and not ((pos('DDD')).plan ? 'stop_price'), 'I1 stop spostato a un prezzo');
select ordina('adjust', 'DDD',
  '{"stop_pct":20,"targets":[{"gain_pct":80,"sell_pct":50},{"gain_pct":40,"sell_pct":25}]}') as i2 \gset
select studente_apply_orders();
select prova(abs((pos('DDD')).stop_price - 0.8) < 1e-12 and (pos('DDD')).next_target = 0
  and (pos('DDD')).plan->'targets'->0->>'gain_pct' = '40', 'I2 stop_pct e gradini nuovi, in ordine');
select ordina('adjust', 'DDD', '{"trail_pct":25}') as i3 \gset
select studente_apply_orders();
select prova(nota(:i3) like 'rejected: piano non valido: trail_pct e trail_activate_pct%',
  'I3 piano sbagliato respinto');

-- J. Vendite decise dallo studente: meta' di quello che resta, poi tutto
select (pos('DDD')).orig_qty as ddd_orig \gset
select ordina('sell', 'DDD', null, 50) as j1 \gset
select studente_apply_orders();
select prova(nota(:j1) = 'done: ' and abs((pos('DDD')).qty - :ddd_orig / 2) < 1e-9, 'J1 venduta meta''');
select ordina('sell', 'DDD') as j2 \gset
select studente_apply_orders();
select prova(nota(:j2) like 'rejected: sell_pct%', 'J2 vendita senza percentuale respinta');
select prezzo('DDD', '40');
select ordina('close', 'DDD') as j3 \gset
select studente_apply_orders();
select prova(nota(:j3) = 'pending: ', 'J3 prezzo sospetto (40 volte): la vendita aspetta');
select prezzo('DDD', '1.2');
select studente_apply_orders();
select prova(nota(:j3) = 'done: ' and (pos('DDD')).exit_reason = 'SOLD_BY_STUDENT',
  'J4 poi chiude al prezzo buono');

-- K. Tempo: senza luna chiude dopo max_hold_h; con la luna no
select prezzo('FFF', '1');
select prezzo('GGG', '1');
select compra('FFF', 200, '{"stop_pct":50,"max_hold_h":6}');
select compra('GGG', 200, '{"stop_pct":50,"max_hold_h":6,"moon":true}');
select studente_apply_orders();
update studente_posizioni set opened_at = now() - interval '7 hours' where mint in ('FFF', 'GGG');
select studente_exits();
select prova((pos('FFF')).exit_reason = 'TIME_STOP', 'K1 senza luna: uscita a tempo');
select prova((pos('GGG')).status = 'open', 'K2 con la luna: resta aperta');

-- L. Pool svuotata: lo stop vende ma non incassa niente
select prezzo('GGG', '0.4', '0');
select studente_exits();
select prova((pos('GGG')).exit_reason = 'STOP_LOSS' and (pos('GGG')).proceeds_usd = 0
  and (pos('GGG')).pnl_usd = -200, 'L1 liquidita'' zero: incasso zero');

-- M. Due gradini in un colpo che svuotano la posizione: chiusa in profitto
select prezzo('RRR', '1');
select compra('RRR', 200, '{"stop_pct":50,"targets":[{"gain_pct":50,"sell_pct":50},{"gain_pct":100,"sell_pct":50}]}');
select studente_apply_orders();
select prezzo('RRR', '2.5');
select studente_exits();
select prova((pos('RRR')).exit_reason = 'TAKE_PROFIT' and (pos('RRR')).next_target = 2
  and (pos('RRR')).pnl_usd > 0, 'M1 chiusa in profitto dai gradini');

-- N. Un ordine fermo da piu' di 30 minuti scade
insert into studente_ordini(kind, mint, usd, plan, created_at)
values ('buy', 'EEE', 100, '{}', now() - interval '31 minutes') returning id as n1 \gset
select studente_apply_orders();
select prova(nota(:n1) like 'rejected: scaduto%', 'N1 ordine scaduto');

-- O. Con il desk in pausa lo studente si ferma
update desk_state set paused = true;
select prova((studente_exits())->>'reason' = 'desk in pausa', 'O1 uscite ferme col desk in pausa');
select prova((studente_apply_orders())->>'reason' = 'desk in pausa', 'O2 ordini fermi col desk in pausa');
update desk_state set paused = false;

-- P. Bocciato: sotto i 2.000 $ niente acquisti nuovi, anche senza posizioni aperte
select prova((select count(*) from studente_posizioni where status = 'open') = 0, 'P0 nessuna posizione aperta');
update studente_stato set cash = 1500;
select studente_exits();
select prova((stato()).bocciato and eventi('bocciato') = 1, 'P1 bocciato');
select compra('EEE', 100, '{"stop_pct":35}') as p2 \gset
select studente_apply_orders();
select prova(nota(:p2) like 'rejected: bocciato%', 'P2 nessun acquisto dopo la bocciatura');
select prova((select count(*) from studente_equity) >= 1
  and (select equity from studente_equity order by ts desc limit 1) = (stato()).equity,
  'P3 la curva del capitale si scrive');

-- Q. Le chiamate dal web (anon, authenticated) non possono muovere il motore
select prova(not has_function_privilege('anon', 'public.studente_apply_orders()', 'execute'),
  'Q1 anon non applica ordini');
select prova(not has_function_privilege('authenticated', 'public.studente_exits()', 'execute'),
  'Q2 authenticated non muove le uscite');
select prova(has_function_privilege('service_role', 'public.studente_exits()', 'execute'),
  'Q3 il ruolo di servizio si''');

\o
select count(*) as n from prova_esiti \gset
\echo studente/sql: :n prove superate, 0 fallite
