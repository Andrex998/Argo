-- Sezione memecoin · lo studente: il "corpo" che esegue. Legge DexScreener dal lato database
-- (come desk_fast_exits), non dalla sessione Claude. Solo paper trading, nessun ordine reale.
-- La matematica (acquisto, vendita con impatto e costi, stop/obiettivi/trailing/tempo/luna,
-- salti sospetti) e' quella di piano.mjs (piano.test.mjs); prova-sql.sh la prova qui.

-- Prezzi di DexScreener per una lista di mint (al piu' 30): per ogni mint la pair con piu'
-- liquidita', come mappa { mint: { price, liq } }. Una moneta che DexScreener non da' non c'e'
-- nella mappa. Se DexScreener non risponde torna NULL: chi chiama salta il giro, non inventa.
create or replace function public.studente_prezzi(p_mints text[])
returns jsonb
language plpgsql
security definer
set search_path to 'public','extensions','pg_temp'
as $fn$
declare
  c_num constant text := '^[0-9]+([.][0-9]+)?(e[-+]?[0-9]+)?$';
  v_resp extensions.http_response;
  v_pairs jsonb;
  v_out jsonb;
begin
  if p_mints is null or array_length(p_mints,1) is null then return '{}'::jsonb; end if;
  perform extensions.http_set_curlopt('CURLOPT_TIMEOUT','5');
  v_resp := extensions.http_get('https://api.dexscreener.com/tokens/v1/solana/' || array_to_string(p_mints, ','));
  if v_resp.status <> 200 then
    raise warning 'studente_prezzi: DexScreener ha risposto %', v_resp.status;
    return null;
  end if;
  v_pairs := v_resp.content::jsonb;
  if jsonb_typeof(v_pairs) <> 'array' then
    raise warning 'studente_prezzi: la risposta non e'' una lista';
    return null;
  end if;
  select coalesce(jsonb_object_agg(mint, jsonb_build_object('price', price, 'liq', liq)), '{}'::jsonb)
    into v_out
  from (
    select distinct on (x.mint) x.mint, x.price, x.liq
    from (
      select e->'baseToken'->>'address' as mint,
             case when (e->>'priceUsd') ~* c_num then (e->>'priceUsd')::numeric end as price,
             case when (e->'liquidity'->>'usd') ~* c_num then (e->'liquidity'->>'usd')::numeric end as liq
      from jsonb_array_elements(v_pairs) e
      where jsonb_typeof(e) = 'object'
    ) x
    where x.mint = any(p_mints) and x.price is not null
    order by x.mint, coalesce(x.liq, -1) desc
  ) best;
  return v_out;
exception when others then
  raise warning 'studente_prezzi: %', sqlerrm;
  return null;
end;
$fn$;

-- piccolo aiuto: incasso simulato di una vendita (impatto da pool + commissione + costo fisso).
-- Con liquidita' zero l'incasso e' zero.
create or replace function public.studente_incasso(p_qty numeric, p_price numeric, p_liq numeric, p_fee numeric, p_fix numeric)
returns numeric language sql immutable set search_path = '' as $fn$
  select case when p_qty is null or p_price is null or p_qty*p_price <= 0 then 0
    else greatest(0,
      (p_qty*p_price) / (1 + (p_qty*p_price) / (nullif(p_liq,0)/2))
      - (p_qty*p_price) / (1 + (p_qty*p_price) / (nullif(p_liq,0)/2)) * p_fee/100
      - p_fix) end;
$fn$;

-- un numero JSON, oppure NULL (il testo "35" non e' un numero)
create or replace function public.studente_num(j jsonb)
returns numeric language sql immutable set search_path = '' as $fn$
  select case when jsonb_typeof(j) = 'number' then (j #>> '{}')::numeric end;
$fn$;

-- Controlla un piano prima di usarlo: NULL se va bene, altrimenti cosa non va.
-- Le stesse regole di planError in piano.mjs. Le chiavi sconosciute si ignorano.
create or replace function public.studente_piano_errore(p jsonb)
returns text language plpgsql immutable set search_path = '' as $fn$
declare
  t jsonb; v numeric;
begin
  if p is null or jsonb_typeof(p) = 'null' then return null; end if;
  if jsonb_typeof(p) <> 'object' then return 'il piano deve essere un oggetto'; end if;
  if p ? 'stop_pct' then
    v := public.studente_num(p->'stop_pct');
    if v is null or v <= 0 or v >= 100 then return 'stop_pct: un numero tra 0 e 100 (es. 35)'; end if;
  end if;
  if p ? 'trail_pct' then
    v := public.studente_num(p->'trail_pct');
    if v is null or v <= 0 or v >= 100 then return 'trail_pct: un numero tra 0 e 100'; end if;
  end if;
  if p ? 'trail_activate_pct' then
    v := public.studente_num(p->'trail_activate_pct');
    if v is null or v < 0 then return 'trail_activate_pct: un numero da 0 in su'; end if;
  end if;
  if (p ? 'trail_pct') <> (p ? 'trail_activate_pct') then
    return 'trail_pct e trail_activate_pct vanno insieme';
  end if;
  if p ? 'max_hold_h' then
    v := public.studente_num(p->'max_hold_h');
    if v is null or v <= 0 then return 'max_hold_h: ore, un numero sopra 0'; end if;
  end if;
  if p ? 'moon' and jsonb_typeof(p->'moon') <> 'boolean' then return 'moon: true o false'; end if;
  if p ? 'stop_price' then
    v := public.studente_num(p->'stop_price');
    if v is null or v <= 0 then return 'stop_price: un prezzo sopra 0'; end if;
  end if;
  if p ? 'targets' then
    if jsonb_typeof(p->'targets') <> 'array' then return 'targets: una lista di gradini'; end if;
    if jsonb_array_length(p->'targets') > 10 then return 'targets: al massimo 10 gradini'; end if;
    for t in select e from jsonb_array_elements(p->'targets') e loop
      v := public.studente_num(t->'gain_pct');
      if jsonb_typeof(t) <> 'object' or v is null or v <= 0 then
        return 'ogni gradino vuole gain_pct sopra 0';
      end if;
      v := public.studente_num(t->'sell_pct');
      if v is null or v <= 0 or v > 100 then return 'ogni gradino vuole sell_pct tra 0 e 100'; end if;
    end loop;
  end if;
  return null;
end;
$fn$;

-- Il capitale di adesso (cassa + quello che si incasserebbe vendendo tutto), la bocciatura sotto
-- la soglia e la fotografia del minuto. La chiamano studente_exits e studente_apply_orders.
create or replace function public.studente_fotografia()
returns void
language plpgsql
security definer
set search_path to 'public','pg_temp'
as $fn$
begin
  update public.studente_stato s set equity = s.cash + coalesce((
    select sum(coalesce(last_value_usd,0)) from public.studente_posizioni where status='open'),0), updated_at=now()
  where s.id=1;
  if (select equity <= halt_equity and not bocciato from public.studente_stato where id=1) then
    update public.studente_stato set bocciato=true where id=1;
    insert into public.studente_eventi(kind,reason,data)
    select 'bocciato','bocciato: capitale sceso a '||round(equity,2)||' $, nuovi acquisti fermati',
           jsonb_build_object('equity',round(equity,2),'halt_equity',halt_equity) from public.studente_stato where id=1;
  end if;
  insert into public.studente_equity(ts,cash,positions_value,equity,open_positions)
  select date_trunc('minute',now()), cash, equity-cash, equity,
    (select count(*) from public.studente_posizioni where status='open') from public.studente_stato where id=1
  on conflict (ts) do update set cash=excluded.cash, positions_value=excluded.positions_value,
    equity=excluded.equity, open_positions=excluded.open_positions;
end;
$fn$;

-- Controllo rapido delle uscite, ogni 15 secondi: salti sospetti, stop, obiettivi parziali,
-- trailing, tempo, luna. La stessa logica di planStep in piano.mjs.
create or replace function public.studente_exits()
returns jsonb
language plpgsql
security definer
set search_path to 'public','extensions','pg_temp'
as $fn$
declare
  c_max_missing constant int := 120;  -- ~30 minuti in cui DexScreener risponde senza la moneta: pool sparita
  c_jump constant numeric := 5;       -- 5 volte sopra o sotto l'ultimo prezzo buono: sospetto...
  c_jump_confirm constant int := 4;   -- ...finche' non si ripete 4 controlli di fila (~1 minuto)
  c_fee numeric; c_fix numeric;
  v_mints text[]; v_px jsonb; v_id bigint; pos public.studente_posizioni;
  v_entry numeric; v_qty numeric; v_orig numeric; v_peak numeric; v_stop numeric; v_last numeric;
  v_trail boolean; v_nt int; v_liq numeric; v_price numeric; v_plan jsonb; v_tg jsonb;
  v_gain numeric; v_miss int; v_jumps int;
  v_proceeds numeric; v_costs numeric; v_sellq numeric; v_code text; v_full boolean;
  v_realized numeric; v_pnl numeric;
  v_checked int := 0; v_sells int := 0; v_closed int := 0; v_wait int := 0;
begin
  if (select paused from public.desk_state where id = 1) then
    return jsonb_build_object('ok', false, 'reason', 'desk in pausa');
  end if;
  if not pg_try_advisory_xact_lock(72710199) then
    return jsonb_build_object('ok', false, 'reason', 'occupato');
  end if;
  select (params->'costs'->>'fee_pct_per_side')::numeric, (params->'costs'->>'fixed_usd_per_tx')::numeric
    into c_fee, c_fix from public.studente_stato where id = 1;
  c_fee := coalesce(c_fee,0); c_fix := coalesce(c_fix,0);

  select array_agg(mint) into v_mints from (
    select mint from public.studente_posizioni where status='open' order by last_mark_at nulls first limit 30
  ) m;
  if v_mints is null then
    perform public.studente_fotografia();  -- anche senza posizioni: la bocciatura si controlla sempre
    return jsonb_build_object('ok', true, 'checked', 0);
  end if;
  v_px := public.studente_prezzi(v_mints);
  if v_px is null then
    -- DexScreener non risponde: non si inventa niente e non si conta come moneta sparita
    if not exists (select 1 from public.studente_eventi where kind = 'errore' and mint is null
                   and ts > now() - interval '10 minutes') then
      insert into public.studente_eventi(kind, reason)
      values ('errore', 'DexScreener non risponde: controllo delle uscite saltato');
    end if;
    return jsonb_build_object('ok', false, 'reason', 'prezzi non disponibili');
  end if;
  perform set_config('lock_timeout','200ms', true);

  for v_id in select id from public.studente_posizioni where status='open' and mint = any(v_mints) order by id loop
    begin
      select * into pos from public.studente_posizioni where id=v_id and status='open' for update skip locked;
      if not found then continue; end if;
      v_checked := v_checked + 1;
      v_price := (v_px -> pos.mint ->> 'price')::numeric;
      v_liq   := (v_px -> pos.mint ->> 'liq')::numeric;
      v_entry := pos.entry_price; v_qty := pos.qty; v_orig := pos.orig_qty;
      v_plan := coalesce(pos.plan,'{}'::jsonb); v_tg := coalesce(v_plan->'targets','[]'::jsonb);
      v_nt := pos.next_target; v_trail := pos.trailing_active; v_realized := pos.realized_usd;

      -- moneta assente dalla risposta: si conta, non si inventa
      if v_price is null or v_price <= 0 then
        v_miss := coalesce(pos.missing_ticks,0) + 1;
        if v_miss >= c_max_missing then
          v_pnl := pos.realized_usd - pos.cost_usd;
          update public.studente_posizioni set status='closed', closed_at=now(), exit_price=0, qty=0,
            proceeds_usd=0, exit_costs_usd=0, last_value_usd=0, missing_ticks=v_miss,
            pnl_usd=v_pnl, pnl_pct=case when cost_usd>0 then v_pnl/cost_usd*100 end, exit_reason='DATA_LOST'
          where id=pos.id;
          update public.studente_stato set trades_closed=trades_closed+1, realized_pnl=realized_pnl+v_pnl,
            wins=wins+(case when v_pnl>0 then 1 else 0 end), losses=losses+(case when v_pnl>0 then 0 else 1 end),
            updated_at=now() where id=1;
          insert into public.studente_eventi(kind,mint,symbol,reason,data)
          values('data_lost',pos.mint,pos.symbol,'la moneta manca da '||v_miss||' controlli: la pool e'' sparita, posizione a zero',
                 jsonb_build_object('position_id',pos.id,'pnl_usd',round(v_pnl,2)));
          v_closed := v_closed+1;
        else
          update public.studente_posizioni set missing_ticks=v_miss where id=pos.id;
        end if;
        continue;
      end if;

      -- salto sospetto rispetto all'ultimo prezzo buono: si aspetta la conferma
      v_last := coalesce(pos.last_price, v_entry);
      if v_price > v_last*c_jump or v_price < v_last/c_jump then
        v_jumps := coalesce(pos.anomaly_ticks,0) + 1;
        if v_jumps < c_jump_confirm then
          update public.studente_posizioni set anomaly_ticks=v_jumps, missing_ticks=0 where id=pos.id;
          if v_jumps = 1 then
            insert into public.studente_eventi(kind,mint,symbol,reason,data)
            values('sospetto',pos.mint,pos.symbol,
              'prezzo '||round(v_price/v_last,2)||' volte l''ultimo in 15 secondi: aspetto la conferma',
              jsonb_build_object('position_id',pos.id,'price',v_price,'last_price',v_last));
          end if;
          v_wait := v_wait+1; continue;
        end if;
      end if;

      v_peak := greatest(coalesce(pos.peak_price, v_entry), v_price);
      v_stop := pos.stop_price;
      if v_stop is null and (v_plan->>'stop_pct') is not null then
        v_stop := v_entry * (1 - (v_plan->>'stop_pct')::numeric/100);
      end if;
      if (v_plan->>'trail_activate_pct') is not null and (v_plan->>'trail_pct') is not null then
        if not v_trail and v_price >= v_entry*(1+(v_plan->>'trail_activate_pct')::numeric/100) then v_trail := true; end if;
        if v_trail then v_stop := greatest(coalesce(v_stop,0), v_peak*(1-(v_plan->>'trail_pct')::numeric/100)); end if;
      end if;
      v_gain := (v_price/v_entry - 1)*100;
      v_liq := coalesce(v_liq, pos.last_liq_usd, pos.entry_liq_usd);  -- zero vale zero: niente incasso

      -- 1) stop: esce tutto il resto
      if v_stop is not null and v_price <= v_stop then
        v_proceeds := public.studente_incasso(v_qty, v_price, v_liq, c_fee, c_fix);
        v_costs := v_qty*v_price - v_proceeds; v_realized := pos.realized_usd + v_proceeds; v_pnl := v_realized - pos.cost_usd;
        v_code := case when v_trail then 'TRAIL_STOP' else 'STOP_LOSS' end;
        update public.studente_posizioni set status='closed', closed_at=now(), exit_price=v_price, last_price=v_price,
          last_liq_usd=v_liq, qty=0, sold_qty=orig_qty, realized_usd=v_realized, proceeds_usd=v_proceeds,
          exit_costs_usd=exit_costs_usd+v_costs, pnl_usd=v_pnl, pnl_pct=case when cost_usd>0 then v_pnl/cost_usd*100 end,
          exit_reason=v_code, peak_price=v_peak, stop_price=v_stop, trailing_active=v_trail, last_value_usd=0,
          missing_ticks=0, anomaly_ticks=0, last_mark_at=now()
        where id=pos.id;
        update public.studente_stato set cash=cash+v_proceeds, costs_paid=costs_paid+v_costs, trades_closed=trades_closed+1,
          realized_pnl=realized_pnl+v_pnl, wins=wins+(case when v_pnl>0 then 1 else 0 end),
          losses=losses+(case when v_pnl>0 then 0 else 1 end), updated_at=now() where id=1;
        insert into public.studente_eventi(kind,mint,symbol,reason,data)
        values(lower(v_code),pos.mint,pos.symbol,
          (case when v_trail then 'trailing stop' else 'stop' end)||': prezzo '||round(v_gain,1)||'% dall''ingresso',
          jsonb_build_object('position_id',pos.id,'price',v_price,'proceeds_usd',round(v_proceeds,2),'pnl_usd',round(v_pnl,2)));
        v_sells := v_sells+1; v_closed := v_closed+1; continue;
      end if;

      -- 2) obiettivi: vendite parziali, anche piu' gradini nello stesso controllo
      v_full := false;
      while v_nt < jsonb_array_length(v_tg) and v_qty > 0 loop
        if v_price < v_entry*(1+coalesce((v_tg->v_nt->>'gain_pct')::numeric,0)/100) then exit; end if;
        v_sellq := least(v_orig * coalesce((v_tg->v_nt->>'sell_pct')::numeric,0)/100, v_qty);
        v_nt := v_nt + 1;
        if not (v_sellq > 0) then continue; end if;
        v_proceeds := public.studente_incasso(v_sellq, v_price, v_liq, c_fee, c_fix);
        v_costs := v_sellq*v_price - v_proceeds; v_qty := v_qty - v_sellq; v_full := v_qty <= v_orig*1e-9;
        v_realized := v_realized + v_proceeds;
        if v_full then
          v_pnl := v_realized - pos.cost_usd;
          update public.studente_posizioni set status='closed', closed_at=now(), exit_price=v_price, last_price=v_price,
            last_liq_usd=v_liq, qty=0, sold_qty=orig_qty, next_target=v_nt, realized_usd=v_realized, proceeds_usd=v_proceeds,
            exit_costs_usd=exit_costs_usd+v_costs, pnl_usd=v_pnl, pnl_pct=case when cost_usd>0 then v_pnl/cost_usd*100 end,
            exit_reason='TAKE_PROFIT', peak_price=v_peak, stop_price=v_stop, trailing_active=v_trail, last_value_usd=0,
            missing_ticks=0, anomaly_ticks=0, last_mark_at=now()
          where id=pos.id;
          update public.studente_stato set cash=cash+v_proceeds, costs_paid=costs_paid+v_costs, trades_closed=trades_closed+1,
            realized_pnl=realized_pnl+v_pnl, wins=wins+(case when v_pnl>0 then 1 else 0 end),
            losses=losses+(case when v_pnl>0 then 0 else 1 end), updated_at=now() where id=1;
          v_closed := v_closed+1;
        else
          update public.studente_posizioni set qty=v_qty, sold_qty=sold_qty+v_sellq, next_target=v_nt,
            realized_usd=v_realized, exit_costs_usd=exit_costs_usd+v_costs, last_price=v_price, last_liq_usd=v_liq,
            peak_price=v_peak, stop_price=v_stop, trailing_active=v_trail, missing_ticks=0, anomaly_ticks=0,
            last_mark_at=now(), last_value_usd=public.studente_incasso(v_qty,v_price,v_liq,c_fee,c_fix)
          where id=pos.id;
          update public.studente_stato set cash=cash+v_proceeds, costs_paid=costs_paid+v_costs, partial_sells=partial_sells+1,
            updated_at=now() where id=1;
        end if;
        insert into public.studente_eventi(kind,mint,symbol,reason,data)
        values(case when v_full then 'take_profit' else 'take' end, pos.mint, pos.symbol,
          'obiettivo +'||coalesce((v_tg->(v_nt-1)->>'gain_pct'),'?')||'%: vendo '||coalesce((v_tg->(v_nt-1)->>'sell_pct'),'?')||'% del lotto a +'||round(v_gain,1)||'%',
          jsonb_build_object('position_id',pos.id,'price',v_price,'sell_qty',round(v_sellq,4),'proceeds_usd',round(v_proceeds,2)));
        v_sells := v_sells+1;
        if v_full then exit; end if;
      end loop;
      if v_full then continue; end if;

      -- 3) tempo: senza luna e senza obiettivi aperti, chiude il resto dopo max_hold_h
      if not coalesce((v_plan->>'moon')::boolean,false) and (v_plan->>'max_hold_h') is not null
         and v_nt >= jsonb_array_length(v_tg)
         and (extract(epoch from now()-pos.opened_at)/3600) >= (v_plan->>'max_hold_h')::numeric then
        v_proceeds := public.studente_incasso(v_qty, v_price, v_liq, c_fee, c_fix);
        v_costs := v_qty*v_price - v_proceeds; v_realized := v_realized + v_proceeds; v_pnl := v_realized - pos.cost_usd;
        update public.studente_posizioni set status='closed', closed_at=now(), exit_price=v_price, last_price=v_price,
          last_liq_usd=v_liq, qty=0, sold_qty=orig_qty, next_target=v_nt, realized_usd=v_realized, proceeds_usd=v_proceeds,
          exit_costs_usd=exit_costs_usd+v_costs, pnl_usd=v_pnl, pnl_pct=case when cost_usd>0 then v_pnl/cost_usd*100 end,
          exit_reason='TIME_STOP', peak_price=v_peak, stop_price=v_stop, trailing_active=v_trail, last_value_usd=0,
          missing_ticks=0, anomaly_ticks=0, last_mark_at=now()
        where id=pos.id;
        update public.studente_stato set cash=cash+v_proceeds, costs_paid=costs_paid+v_costs, trades_closed=trades_closed+1,
          realized_pnl=realized_pnl+v_pnl, wins=wins+(case when v_pnl>0 then 1 else 0 end),
          losses=losses+(case when v_pnl>0 then 0 else 1 end), updated_at=now() where id=1;
        insert into public.studente_eventi(kind,mint,symbol,reason,data)
        values('time',pos.mint,pos.symbol,'uscita a tempo dopo '||(v_plan->>'max_hold_h')||'h: prezzo '||round(v_gain,1)||'%',
          jsonb_build_object('position_id',pos.id,'price',v_price,'proceeds_usd',round(v_proceeds,2),'pnl_usd',round(v_pnl,2)));
        v_sells := v_sells+1; v_closed := v_closed+1; continue;
      end if;

      -- altrimenti: solo fotografia
      update public.studente_posizioni set last_price=v_price, last_liq_usd=v_liq,
        last_value_usd=public.studente_incasso(v_qty,v_price,v_liq,c_fee,c_fix), last_mark_at=now(),
        peak_price=v_peak, stop_price=v_stop, trailing_active=v_trail, next_target=v_nt,
        missing_ticks=0, anomaly_ticks=0
      where id=pos.id;
    exception
      when lock_not_available or deadlock_detected then
        v_wait := v_wait+1;  -- riga occupata da un altro lavoro: si riprova al prossimo giro
      when others then
        if not exists (select 1 from public.studente_eventi where kind='errore' and mint=pos.mint
                       and ts > now() - interval '10 minutes') then
          insert into public.studente_eventi(kind,mint,symbol,reason,data)
          values('errore',pos.mint,pos.symbol,'errore nel controllo della posizione: riprovo al prossimo giro',
                 jsonb_build_object('position_id',v_id,'dettaglio',left(sqlerrm,300)));
        end if;
    end;
  end loop;

  begin
    perform public.studente_fotografia();
  exception when lock_not_available or deadlock_detected then
    v_wait := v_wait+1;  -- la fotografia del capitale si rifa' al prossimo giro
  end;

  return jsonb_build_object('ok',true,'checked',v_checked,'sells',v_sells,'closed',v_closed,'waiting',v_wait);
end;
$fn$;

-- Applica gli ordini decisi dallo studente (la sessione del cervello scrive in studente_ordini).
-- Ogni minuto: acquisti, vendite chieste a mano, e cambi di piano.
create or replace function public.studente_apply_orders()
returns jsonb
language plpgsql
security definer
set search_path to 'public','extensions','pg_temp'
as $fn$
declare
  c_ttl constant interval := interval '30 minutes';  -- un ordine non eseguito entro 30 minuti scade
  c_jump constant numeric := 5;                      -- come in studente_exits
  c_fee numeric; c_fix numeric; v_maxopen int; v_maxpct numeric; v_maxliq numeric;
  v_bocc boolean; v_cash numeric; v_eq numeric;
  v_mints text[]; v_px jsonb; ord public.studente_ordini; pos public.studente_posizioni;
  v_price numeric; v_liq numeric; v_last numeric; v_open int; v_plan jsonb; v_tg jsonb; v_note text;
  v_net numeric; v_qty numeric; v_entrycost numeric;
  v_sellq numeric; v_proceeds numeric; v_costs numeric; v_realized numeric; v_pnl numeric;
  v_buys int := 0; v_sells int := 0; v_adj int := 0; v_rej int := 0; v_wait int := 0; v_newid bigint;
begin
  if (select paused from public.desk_state where id = 1) then return jsonb_build_object('ok', false, 'reason', 'desk in pausa'); end if;
  if not pg_try_advisory_xact_lock(72710198) then return jsonb_build_object('ok', false, 'reason', 'occupato'); end if;
  select (params->'costs'->>'fee_pct_per_side')::numeric, (params->'costs'->>'fixed_usd_per_tx')::numeric,
         coalesce((params->>'max_open')::int,12), coalesce((params->>'max_pct_per_trade')::numeric,40),
         coalesce((params->>'max_pct_of_liq')::numeric,10)
    into c_fee, c_fix, v_maxopen, v_maxpct, v_maxliq from public.studente_stato where id=1;
  c_fee := coalesce(c_fee,0); c_fix := coalesce(c_fix,0);

  -- gli ordini in attesa da troppo scadono: il momento deciso dallo studente e' passato
  with expired as (
    update public.studente_ordini set status='rejected', applied_at=now(),
      note='scaduto: non eseguito entro 30 minuti (prezzo non disponibile o salto sospetto)'
    where status='pending' and created_at < now() - c_ttl returning id
  ) select count(*) into v_rej from expired;

  select array_agg(m) into v_mints from (
    select distinct coalesce(o.mint, p.mint) m
    from public.studente_ordini o left join public.studente_posizioni p on p.id = o.position_id
    where o.status='pending' and o.kind in ('buy','sell','close') and coalesce(o.mint, p.mint) is not null
    limit 30
  ) z;
  v_px := public.studente_prezzi(v_mints);
  perform set_config('lock_timeout','500ms', true);

  for ord in select * from public.studente_ordini where status='pending' order by id loop
    begin
      select * into ord from public.studente_ordini where id=ord.id and status='pending' for update skip locked;
      if not found then continue; end if;
      if v_px is null and ord.kind in ('buy','sell','close') then
        v_wait := v_wait+1; continue;  -- DexScreener non risponde: l'ordine aspetta il prossimo giro
      end if;

      if ord.kind = 'buy' then
        v_price := (v_px -> ord.mint ->> 'price')::numeric;
        v_liq   := (v_px -> ord.mint ->> 'liq')::numeric;
        v_plan  := coalesce(ord.plan,'{}'::jsonb);
        select bocciato, cash, equity into v_bocc, v_cash, v_eq from public.studente_stato where id=1;
        select count(*) into v_open from public.studente_posizioni where status='open';
        v_note := case
          when v_bocc then 'bocciato: niente nuovi acquisti'
          when public.studente_piano_errore(v_plan) is not null then 'piano non valido: '||public.studente_piano_errore(v_plan)
          when v_plan ? 'stop_price' then 'all''acquisto lo stop si da'' con stop_pct; stop_price serve a spostarlo dopo (adjust)'
          when ord.mint is null then 'manca la moneta (mint)'
          when exists(select 1 from public.studente_posizioni where status='open' and mint=ord.mint)
            then 'c''e'' gia'' una posizione aperta su questa moneta'
          when v_open >= v_maxopen then 'gia'' '||v_maxopen||' posizioni aperte, il massimo'
          when ord.usd is null or ord.usd <= 0 or v_cash < ord.usd then 'cassa insufficiente'
          when ord.usd > v_eq * v_maxpct/100 then 'oltre il '||v_maxpct||'% del capitale su una moneta'
          when v_price is null or v_price <= 0 or v_liq is null or v_liq <= 0
            then 'nessun prezzo o liquidita'' da DexScreener'
          when ord.max_price is not null and v_price > ord.max_price
            then 'prezzo salito a '||v_price||', sopra il limite '||ord.max_price
          when ord.usd > v_liq * v_maxliq/100
            then 'oltre il '||v_maxliq||'% della liquidita'' della pool ('||round(v_liq)||' $)'
          when ord.usd - ord.usd*c_fee/100 - c_fix <= 0 then 'importo troppo piccolo per i costi'
        end;
        if v_note is not null then
          update public.studente_ordini set status='rejected', note=v_note, applied_at=now() where id=ord.id;
          v_rej := v_rej+1; continue;
        end if;
        v_net := ord.usd - ord.usd*c_fee/100 - c_fix;
        v_qty := v_net/v_price/(1+v_net/(v_liq/2)); v_entrycost := ord.usd - v_qty*v_price;
        v_tg := (select coalesce(jsonb_agg(t order by (t->>'gain_pct')::numeric),'[]'::jsonb)
                   from jsonb_array_elements(coalesce(v_plan->'targets','[]'::jsonb)) t);
        v_plan := jsonb_set(v_plan,'{targets}', v_tg);
        insert into public.studente_posizioni(mint,symbol,pair_address,reason,decided_at,entry_price,orig_qty,qty,
          cost_usd,entry_costs_usd,entry_liq_usd,plan,last_price,last_liq_usd,last_value_usd,last_mark_at,peak_price,stop_price)
        values(ord.mint,ord.symbol,ord.pair_address,ord.reason,coalesce(ord.created_at,now()),v_price,v_qty,v_qty,
          ord.usd,v_entrycost,v_liq,v_plan,v_price,v_liq,public.studente_incasso(v_qty,v_price,v_liq,c_fee,c_fix),now(),v_price,
          case when (v_plan->>'stop_pct') is not null then v_price*(1-(v_plan->>'stop_pct')::numeric/100) end)
        returning id into v_newid;
        update public.studente_stato set cash=cash-ord.usd, costs_paid=costs_paid+v_entrycost, trades_opened=trades_opened+1, updated_at=now() where id=1;
        insert into public.studente_eventi(kind,mint,symbol,reason,data)
        values('buy',ord.mint,ord.symbol,ord.reason,jsonb_build_object('position_id',v_newid,'usd',ord.usd,'price',v_price,
          'qty',round(v_qty,4),'liq',round(v_liq),'plan',v_plan));
        update public.studente_ordini set status='done', position_id=v_newid, applied_at=now() where id=ord.id;
        v_buys := v_buys+1;

      elsif ord.kind in ('sell','close') then
        select * into pos from public.studente_posizioni
          where status='open' and (id = ord.position_id or (ord.position_id is null and mint=ord.mint)) order by id limit 1 for update;
        if not found then
          update public.studente_ordini set status='rejected', note='posizione aperta non trovata', applied_at=now() where id=ord.id;
          v_rej := v_rej+1; continue;
        end if;
        if ord.kind = 'sell' and (ord.sell_pct is null or ord.sell_pct <= 0 or ord.sell_pct > 100) then
          update public.studente_ordini set status='rejected', note='sell_pct: la % di quello che resta, tra 0 e 100 (per tutto usa close)',
            applied_at=now() where id=ord.id;
          v_rej := v_rej+1; continue;
        end if;
        v_price := (v_px -> pos.mint ->> 'price')::numeric;
        v_liq   := (v_px -> pos.mint ->> 'liq')::numeric;
        v_last  := coalesce(pos.last_price, pos.entry_price);
        if v_price is null or v_price <= 0 or v_price > v_last*c_jump or v_price < v_last/c_jump then
          v_wait := v_wait+1; continue;  -- prezzo assente o sospetto: si riprova, al massimo per 30 minuti
        end if;
        v_liq := coalesce(v_liq, pos.last_liq_usd, pos.entry_liq_usd);
        if ord.kind='close' then v_sellq := pos.qty; else v_sellq := least(pos.qty, pos.qty * ord.sell_pct/100); end if;
        v_proceeds := public.studente_incasso(v_sellq, v_price, v_liq, c_fee, c_fix); v_costs := v_sellq*v_price - v_proceeds;
        if v_sellq >= pos.qty - pos.orig_qty*1e-9 then
          v_realized := pos.realized_usd + v_proceeds; v_pnl := v_realized - pos.cost_usd;
          update public.studente_posizioni set status='closed', closed_at=now(), exit_price=v_price, last_price=v_price,
            last_liq_usd=v_liq, qty=0, sold_qty=orig_qty, realized_usd=v_realized, proceeds_usd=v_proceeds,
            exit_costs_usd=exit_costs_usd+v_costs, pnl_usd=v_pnl, pnl_pct=case when cost_usd>0 then v_pnl/cost_usd*100 end,
            exit_reason='SOLD_BY_STUDENT', last_value_usd=0, last_mark_at=now() where id=pos.id;
          update public.studente_stato set cash=cash+v_proceeds, costs_paid=costs_paid+v_costs, trades_closed=trades_closed+1,
            realized_pnl=realized_pnl+v_pnl, wins=wins+(case when v_pnl>0 then 1 else 0 end),
            losses=losses+(case when v_pnl>0 then 0 else 1 end), updated_at=now() where id=1;
        else
          update public.studente_posizioni set qty=qty-v_sellq, sold_qty=sold_qty+v_sellq, realized_usd=realized_usd+v_proceeds,
            exit_costs_usd=exit_costs_usd+v_costs, last_price=v_price, last_liq_usd=v_liq, last_mark_at=now(),
            last_value_usd=public.studente_incasso(pos.qty-v_sellq,v_price,v_liq,c_fee,c_fix) where id=pos.id;
          update public.studente_stato set cash=cash+v_proceeds, costs_paid=costs_paid+v_costs, partial_sells=partial_sells+1, updated_at=now() where id=1;
        end if;
        insert into public.studente_eventi(kind,mint,symbol,reason,data)
        values('sell',pos.mint,pos.symbol,coalesce(ord.reason,'vendita decisa dallo studente'),
          jsonb_build_object('position_id',pos.id,'sell_qty',round(v_sellq,4),'price',v_price,'proceeds_usd',round(v_proceeds,2)));
        update public.studente_ordini set status='done', position_id=pos.id, applied_at=now() where id=ord.id;
        v_sells := v_sells+1;

      elsif ord.kind = 'adjust' then
        -- il nuovo piano si fonde con quello vecchio. Se porta gradini nuovi, il motore riparte dal
        -- primo (vanno scritti solo i gradini ancora da fare). stop_price sposta lo stop a un
        -- prezzo (es. al pareggio); stop_pct lo rimette a quella distanza dal prezzo d'ingresso.
        select * into pos from public.studente_posizioni
          where status='open' and (id=ord.position_id or (ord.position_id is null and mint=ord.mint)) order by id limit 1 for update;
        if not found then
          update public.studente_ordini set status='rejected', note='posizione da modificare non trovata', applied_at=now() where id=ord.id;
          v_rej := v_rej+1; continue;
        end if;
        v_plan := coalesce(ord.plan,'{}'::jsonb);
        v_note := public.studente_piano_errore(coalesce(pos.plan,'{}'::jsonb) || v_plan);
        if v_note is not null then
          update public.studente_ordini set status='rejected', note='piano non valido: '||v_note, applied_at=now() where id=ord.id;
          v_rej := v_rej+1; continue;
        end if;
        if v_plan ? 'targets' then
          v_tg := (select coalesce(jsonb_agg(t order by (t->>'gain_pct')::numeric),'[]'::jsonb)
                     from jsonb_array_elements(v_plan->'targets') t);
          v_plan := jsonb_set(v_plan,'{targets}', v_tg);
        end if;
        update public.studente_posizioni set plan = coalesce(plan,'{}'::jsonb) || (v_plan - 'stop_price'),
          next_target = case when v_plan ? 'targets' then 0 else next_target end,
          stop_price = coalesce(public.studente_num(v_plan->'stop_price'),
                                case when v_plan ? 'stop_pct' then entry_price*(1-(v_plan->>'stop_pct')::numeric/100) end,
                                stop_price)
          where id=pos.id;
        insert into public.studente_eventi(kind,mint,symbol,reason,data)
        values('diario',pos.mint,pos.symbol,coalesce(ord.reason,'piano modificato'),
          jsonb_build_object('position_id',pos.id,'plan',ord.plan));
        update public.studente_ordini set status='done', position_id=pos.id, applied_at=now() where id=ord.id;
        v_adj := v_adj+1;
      else
        update public.studente_ordini set status='rejected', note='tipo di ordine sconosciuto (buy, sell, close, adjust)', applied_at=now() where id=ord.id;
        v_rej := v_rej+1;
      end if;
    exception
      when lock_not_available or deadlock_detected then
        v_wait := v_wait+1;  -- riga occupata dal controllo delle uscite: l'ordine aspetta il prossimo giro
      when others then
        update public.studente_ordini set status='rejected', note=left('errore: '||sqlerrm,200), applied_at=now() where id=ord.id;
        v_rej := v_rej+1;
    end;
  end loop;

  begin
    perform public.studente_fotografia();
  exception when lock_not_available or deadlock_detected then
    v_wait := v_wait+1;  -- la fotografia del capitale si rifa' al prossimo giro
  end;

  return jsonb_build_object('ok',true,'buys',v_buys,'sells',v_sells,'adjusts',v_adj,'rejected',v_rej,'waiting',v_wait);
end;
$fn$;

-- Solo il database (pg_cron) e il ruolo di servizio usano queste funzioni: non le chiamate web.
revoke all on function public.studente_prezzi(text[]) from public, anon, authenticated;
revoke all on function public.studente_exits() from public, anon, authenticated;
revoke all on function public.studente_fotografia() from public, anon, authenticated;
revoke all on function public.studente_apply_orders() from public, anon, authenticated;
grant execute on function public.studente_prezzi(text[]) to service_role;
grant execute on function public.studente_incasso(numeric,numeric,numeric,numeric,numeric) to service_role;
grant execute on function public.studente_num(jsonb) to service_role;
grant execute on function public.studente_piano_errore(jsonb) to service_role;
grant execute on function public.studente_fotografia() to service_role;
grant execute on function public.studente_exits() to service_role;
grant execute on function public.studente_apply_orders() to service_role;
