#!/usr/bin/env bash
# Posle izmene koda: nova slika nt-render i restart samo tog servisa (n8n se ne dira).
set -uo pipefail
cd ~/n8n || exit 1
{ docker compose build nt-render && docker compose up -d nt-render; } > ~/s3.log 2>&1 || { echo "FAIL (bash v.sh s3)"; exit 1; }
for i in $(seq 1 30); do
  st=$(docker inspect -f '{{.State.Health.Status}}' "$(docker compose ps -q nt-render)" 2>/dev/null)
  [ "$st" = healthy ] && break; sleep 5
done
echo "nt-render: $st"
grep -c "photo_fit" /dev/null >/dev/null
docker compose exec -T nt-render grep -c "_fit" renderer.py templates/fill.js
echo "GOTOVO s3"
