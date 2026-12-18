#!/bin/sh
# First start only (empty volume): create the application database and load the schema files in order.
set -e
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d n8n -c "CREATE DATABASE sdlc;"
for f in /schema/*.sql; do
  echo "Applying $f"
  psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d sdlc -f "$f"
done
