#!/bin/bash
# Replica entrypoint: runs pg_basebackup on first start, then acts as hot standby.
set -e

PRIMARY_HOST="${PRIMARY_HOST:-postgres-primary}"
PRIMARY_PORT="${PRIMARY_PORT:-5432}"
REPL_USER="${REPL_USER:-replicator}"
REPL_PASSWORD="${REPL_PASSWORD:-replicator_pw}"

echo "[replica] Waiting for primary at $PRIMARY_HOST:$PRIMARY_PORT..."
until pg_isready -h "$PRIMARY_HOST" -p "$PRIMARY_PORT" -U postgres -q; do
    sleep 2
done
echo "[replica] Primary is ready."

if [ -z "$(ls -A "$PGDATA")" ]; then
    echo "[replica] PGDATA is empty — running pg_basebackup..."
    PGPASSWORD="$REPL_PASSWORD" pg_basebackup \
        -h "$PRIMARY_HOST" \
        -p "$PRIMARY_PORT" \
        -U "$REPL_USER" \
        -D "$PGDATA" \
        -Fp -Xs -R -P

    # Append replica-specific overrides
    cat >> "$PGDATA/postgresql.auto.conf" <<EOF
primary_conninfo = 'host=$PRIMARY_HOST port=$PRIMARY_PORT user=$REPL_USER password=$REPL_PASSWORD application_name=replica1'
hot_standby = on
hot_standby_feedback = on
recovery_target_timeline = 'latest'
EOF

    touch "$PGDATA/standby.signal"
    echo "[replica] Base backup complete. Starting as hot standby."
else
    echo "[replica] PGDATA already initialized. Starting."
fi

exec docker-entrypoint.sh postgres
