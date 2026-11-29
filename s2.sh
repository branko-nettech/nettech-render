#!/usr/bin/env bash
# Testovi servisa sa pravim fontovima i provera svih 17 šablona preko Docker mreže.
set -uo pipefail
LOG=~/s2.log
R="$(cd "$(dirname "$0")" && pwd)/render"
{
echo "== pytest"
docker run --rm -v "$R":/app/render -w /app/render nt-render:local \
  bash -c "pip install -q pytest && bash fetch_fonts.sh && REQUIRE_BRAND_FONTS=1 python -m pytest tests -q" 2>&1
echo "== proveri_servis"
docker run --rm --network n8n_default -v "$R":/app/render -w /app/render nt-render:local \
  python proveri_servis.py http://nt-render:8088 2>&1
echo "== n8n health iz n8n kontejnera"
cd ~/n8n && docker compose exec -T n8n wget -qO- http://nt-render:8088/health 2>&1
echo
} > "$LOG" 2>&1
grep -E "passed|failed|skipped|error|REZULTAT|ok" "$LOG" | tail -8
echo "GOTOVO s2 (detalji: less ~/s2.log)"
