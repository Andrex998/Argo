#!/usr/bin/env bash
# Prova le funzioni SQL dello studente su un PostgreSQL usa-e-getta, con un DexScreener finto.
# Non tocca Supabase e non usa la rete.
#   bash memecoin-desk/studente/prova-sql.sh
# Serve PostgreSQL 15 o piu' (initdb, pg_ctl, psql). Da root il database gira come "postgres".
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
bin="${PG_BIN:-$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -1)}"
if [ ! -x "$bin/initdb" ]; then
  echo "PostgreSQL non trovato: indica la cartella dei programmi con PG_BIN=..." >&2
  exit 1
fi
tmp="$(mktemp -d)"
as_pg=()
if [ "$(id -u)" = 0 ]; then
  as_pg=(runuser -u postgres --)
  chown postgres "$tmp"
fi
stop() {
  "${as_pg[@]}" "$bin/pg_ctl" -D "$tmp/db" -m immediate stop >/dev/null 2>&1 || true
  rm -rf "$tmp"
}
trap stop EXIT
"${as_pg[@]}" "$bin/initdb" -D "$tmp/db" -A trust -U postgres >/dev/null
"${as_pg[@]}" "$bin/pg_ctl" -D "$tmp/db" -o "-k $tmp -c listen_addresses=''" -l "$tmp/log" -w start >/dev/null
run() { "$bin/psql" -h "$tmp" -U postgres -d postgres -X -q -v ON_ERROR_STOP=1 -f "$1"; }
run "$here/prova-sql-ambiente.sql"
run "$here/01-schema.sql"
run "$here/02-funzioni.sql"
run "$here/prova-sql.sql"
