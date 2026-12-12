-- Sezione memecoin · studente con 10.000 $ FINTI e libero arbitrio. Tabelle isolate: nessun
-- oggetto esistente del desk viene toccato. Solo paper trading, nessun ordine reale.
-- Si applica una volta sola (migrazione studente_memecoin_tabelle).

create table if not exists public.studente_stato (
  id int primary key default 1,
  starting_cash numeric not null default 10000,
  cash numeric not null default 10000,
  equity numeric not null default 10000,
  realized_pnl numeric not null default 0,
  costs_paid numeric not null default 0,
  trades_opened int not null default 0,
  trades_closed int not null default 0,
  partial_sells int not null default 0,
  wins int not null default 0,
  losses int not null default 0,
  bocciato boolean not null default false,
  halt_equity numeric not null default 2000,   -- sotto questo: bocciato, si ferma
  params jsonb not null default
    '{"costs":{"fee_pct_per_side":2.25,"fixed_usd_per_tx":0.15},"max_open":12,"max_pct_per_trade":40,"max_pct_of_liq":10}'::jsonb,
  updated_at timestamptz not null default now(),
  constraint studente_stato_singleton check (id = 1)
);

create table if not exists public.studente_posizioni (
  id bigint generated always as identity primary key,
  mint text not null,
  symbol text,
  pair_address text,
  status text not null default 'open',          -- open | closed
  opened_at timestamptz not null default now(),
  reason text,
  decided_at timestamptz,
  entry_price numeric not null,
  orig_qty numeric not null,
  qty numeric not null,
  cost_usd numeric not null,
  entry_costs_usd numeric not null default 0,
  entry_liq_usd numeric,
  plan jsonb not null default '{}'::jsonb,       -- stop_pct, trail_activate_pct, trail_pct, max_hold_h, moon, targets[]
  next_target int not null default 0,
  sold_qty numeric not null default 0,
  realized_usd numeric not null default 0,
  last_price numeric,
  last_liq_usd numeric,
  last_value_usd numeric,
  last_mark_at timestamptz,
  peak_price numeric,
  stop_price numeric,
  trailing_active boolean not null default false,
  missing_ticks int not null default 0,          -- controlli in cui DexScreener non ha dato la moneta
  anomaly_ticks int not null default 0,          -- controlli di fila con un salto sospetto di prezzo
  closed_at timestamptz,
  exit_price numeric,
  proceeds_usd numeric,
  exit_costs_usd numeric,
  pnl_usd numeric,
  pnl_pct numeric,
  exit_reason text
);
create index if not exists studente_posizioni_status_idx on public.studente_posizioni (status);
create unique index if not exists studente_posizioni_open_mint_idx
  on public.studente_posizioni (mint) where status = 'open';

create table if not exists public.studente_ordini (
  id bigint generated always as identity primary key,
  kind text not null,                            -- buy | sell | close | adjust
  mint text,
  symbol text,
  pair_address text,
  usd numeric,                                   -- buy: dollari da spendere
  max_price numeric,                             -- buy: non comprare se il prezzo e' salito sopra questo
  sell_pct numeric,                              -- sell: % di quello che resta da vendere
  plan jsonb,
  reason text,
  position_id bigint,
  status text not null default 'pending',        -- pending | done | rejected
  note text,
  created_at timestamptz not null default now(),
  applied_at timestamptz
);
create index if not exists studente_ordini_pending_idx on public.studente_ordini (status) where status = 'pending';

create table if not exists public.studente_equity (
  ts timestamptz not null,
  cash numeric not null,
  positions_value numeric not null,
  equity numeric not null,
  open_positions int not null,
  primary key (ts)
);

create table if not exists public.studente_eventi (
  id bigint generated always as identity primary key,
  ts timestamptz not null default now(),
  kind text not null,
  mint text,
  symbol text,
  reason text,
  data jsonb
);
create index if not exists studente_eventi_ts_idx on public.studente_eventi (ts desc);

alter table public.studente_stato enable row level security;
alter table public.studente_posizioni enable row level security;
alter table public.studente_ordini enable row level security;
alter table public.studente_equity enable row level security;
alter table public.studente_eventi enable row level security;

insert into public.studente_stato (id) values (1) on conflict (id) do nothing;
