-- Ambiente finto per provare lo studente senza Supabase (lo usa prova-sql.sh): i ruoli di
-- Supabase, desk_state e un DexScreener finto che risponde con i prezzi della tabella prova_dex.
-- MAI da applicare su Supabase.

create role anon;
create role authenticated;
create role service_role;

create table public.desk_state (id int primary key, paused boolean not null default false);
insert into public.desk_state values (1, false);

create schema extensions;
create type extensions.http_response as (status int, content_type text, headers jsonb, content text);

-- i prezzi che il DexScreener finto restituisce (testo, per provare anche valori strani)
create table public.prova_dex (mint text primary key, price text, liq text);
-- come risponde: lo stato HTTP e, se si vuole, un corpo scritto a mano
create table public.prova_api (id int primary key default 1, status int not null default 200, body text);
insert into public.prova_api default values;

create function extensions.http_set_curlopt(text, text) returns boolean language sql as $$ select true $$;

create function extensions.http_get(url text) returns extensions.http_response language plpgsql as $$
declare
  a public.prova_api;
  v_body text;
begin
  select * into a from public.prova_api where id = 1;
  v_body := a.body;
  if v_body is null then
    select coalesce(jsonb_agg(jsonb_build_object(
             'baseToken', jsonb_build_object('address', d.mint),
             'priceUsd', d.price,
             'liquidity', case when d.liq is null then null else jsonb_build_object('usd', d.liq) end)),
           '[]'::jsonb)::text
      into v_body
    from public.prova_dex d
    where d.mint = any(string_to_array(split_part(url, '/solana/', 2), ','));
  end if;
  return row(a.status, 'application/json', '{}'::jsonb, v_body)::extensions.http_response;
end $$;
