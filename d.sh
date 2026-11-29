#!/usr/bin/env bash
# Dijagnostika servera: samo čita, ništa ne menja. Vrednosti promenljivih okruženja se maskiraju.
OUT=~/diag.txt
{
echo "== host"; uname -r; free -h | head -2; df -h / | tail -1
echo "== docker"; docker --version; docker compose version
echo "== home"; ls -la ~
echo "== n8n dir"; ls -la ~/n8n 2>&1
cd ~/n8n 2>/dev/null || true
echo "== ps"; docker compose ps --format 'table {{.Service}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}' 2>&1
echo "== n8n version"; docker compose exec -T n8n n8n --version 2>&1 | tail -1
echo "== compose (maskirano)"
for f in docker-compose.yml docker-compose.yaml compose.yml compose.yaml docker-compose.override.yml; do
  [ -f "$f" ] && { echo "-- $f"; sed -E 's/^([[:space:]]*-[[:space:]]*"?[A-Za-z0-9_]+=).*/\1***/; s/^([[:space:]]+[A-Z0-9_]{3,}:[[:space:]]).*/\1***/' "$f"; }
done
[ -f .env ] && { echo "-- .env kljucevi (bez vrednosti)"; cut -d= -f1 .env; }
echo "== caddy na hostu"; command -v caddy; systemctl is-active caddy 2>&1
for c in /etc/caddy/Caddyfile ~/n8n/Caddyfile ~/n8n/caddy/Caddyfile ~/caddy/Caddyfile; do
  [ -f "$c" ] && { echo "-- $c"; sed -E 's/(basicauth|basic_auth)(.*)/\1 ***/I; s/\$2[aby]\$[^ ]*/***/g' "$c"; }
done
echo "== volumes"; docker volume ls --format '{{.Name}}'
echo "== networks"; docker network ls --format '{{.Name}}'
echo "== crontab"; crontab -l 2>&1 | grep -v '^#'
echo "== kraj"
} > "$OUT" 2>&1
echo "Upisano u $OUT ($(wc -l < "$OUT") redova)"
