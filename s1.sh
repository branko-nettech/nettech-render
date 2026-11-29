#!/usr/bin/env bash
# Postavljanje nt-render na server (varijanta B: Caddy na hostu, n8n v2).
# Pravi rezervne kopije, menja docker-compose.yml i Caddyfile, pravi sliku, podiže servise,
# podešava /srv/ig-media i noćni cron. Sve se upisuje u ~/s1.log, na ekran ide sažetak.
set -uo pipefail
LOG=~/s1.log
: > "$LOG"
REPO="$(cd "$(dirname "$0")" && pwd)"
N8N=~/n8n
CF=/etc/caddy/Caddyfile
TS=$(date +%Y%m%d-%H%M%S)
ok()   { echo "OK   $*" | tee -a "$LOG"; }
fail() { echo "FAIL $*" | tee -a "$LOG"; echo "Detalji: less ~/s1.log"; exit 1; }

cd "$N8N" || fail "nema ~/n8n"

# 1. Rezervne kopije
cp docker-compose.yml "docker-compose.yml.pre-nt-render-$TS" && cp -n docker-compose.yml docker-compose.yml.pre-nt-render \
  && cp "$CF" "$CF.pre-nt-render-$TS" && cp -n "$CF" "$CF.pre-nt-render" || fail "rezervne kopije"
ok "rezervne kopije ($TS)"

# 2. docker-compose.yml
python3 - "$REPO" >>"$LOG" 2>&1 <<'PY' || fail "izmena docker-compose.yml"
import re, sys
repo = sys.argv[1]
p = "docker-compose.yml"
s = open(p).read()
lines = s.split("\n")

def block(name):
    """Vraća (start, end) indekse bloka servisa sa 2 razmaka uvlačenja."""
    start = next(i for i, l in enumerate(lines) if l == f"  {name}:")
    end = start + 1
    while end < len(lines) and (lines[end].startswith("   ") or lines[end].strip() == ""):
        end += 1
    return start, end

# 2a. n8n: volumen i promenljiva
if "/data/ig-media" not in s:
    st, en = block("n8n")
    # volumes lista u n8n bloku
    vi = next(i for i in range(st, en) if lines[i] == "    volumes:")
    j = vi + 1
    while j < en and lines[j].startswith("      - "):
        j += 1
    lines.insert(j, "      - /srv/ig-media:/data/ig-media")
    st, en = block("n8n")
    ei = next(i for i in range(st, en) if lines[i] == "    environment:")
    j = ei + 1
    while j < en and lines[j].startswith("      "):
        j += 1
    if not lines[ei + 1].lstrip().startswith("- "):
        lines.insert(j, '      N8N_RESTRICT_FILE_ACCESS_TO: "/home/node/.n8n-files;/data/ig-media"')
    else:
        lines.insert(j, '      - N8N_RESTRICT_FILE_ACCESS_TO=/home/node/.n8n-files;/data/ig-media')
    print("n8n: dodat volumen i N8N_RESTRICT_FILE_ACCESS_TO")
else:
    print("n8n: vec podeseno")

# 2b. nt-render servis, pre odeljka volumes: na nultom uvlačenju
if not any(l == "  nt-render:" for l in lines):
    svc = f"""  nt-render:
    build: {repo}/render
    image: nt-render:local
    restart: unless-stopped
    environment:
      - PORT=8088
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8088/health', timeout=5)"]
      interval: 60s
      timeout: 10s
      retries: 3
""".rstrip("\n").split("\n")
    vi = next((i for i, l in enumerate(lines) if l == "volumes:"), len(lines))
    lines[vi:vi] = svc + [""]
    print("dodat servis nt-render")
else:
    print("nt-render: vec postoji")
open(p, "w").write("\n".join(lines))
PY
docker compose config --quiet >>"$LOG" 2>&1 || { cp "docker-compose.yml.pre-nt-render-$TS" docker-compose.yml; fail "compose config (vracena kopija)"; }
ok "docker-compose.yml"

# 3. /srv/ig-media
mkdir -p /srv/ig-media && chown 1000:1000 /srv/ig-media && chmod 755 /srv/ig-media || fail "/srv/ig-media"
ok "/srv/ig-media"

# 4. Caddyfile: handle_path za /ig-media/* u bloku n8n.nettech.rs
python3 - "$CF" >>"$LOG" 2>&1 <<'PY' || fail "izmena Caddyfile"
import sys
p = sys.argv[1]
s = open(p).read()
if "/ig-media/*" in s:
    print("Caddyfile: vec podesen"); sys.exit(0)
old = "    reverse_proxy 127.0.0.1:5678\n"
assert s.count(old) == 1, "nije nadjen tacno jedan reverse_proxy 127.0.0.1:5678"
new = """    handle_path /ig-media/* {
        root * /srv/ig-media
        file_server
        header Cache-Control "public, max-age=86400"
        header X-Robots-Tag "noindex, nofollow"
    }
    handle {
        reverse_proxy 127.0.0.1:5678
    }
"""
open(p, "w").write(s.replace(old, new))
print("Caddyfile izmenjen")
PY
caddy validate --config "$CF" --adapter caddyfile >>"$LOG" 2>&1 || { cp "$CF.pre-nt-render-$TS" "$CF"; fail "caddy validate (vracena kopija)"; }
systemctl reload caddy >>"$LOG" 2>&1 || fail "reload caddy"
ok "Caddy"

# 5. Noćna skripta i cron
cat > "$N8N/ig-media-odrzavanje.sh" <<'SH'
#!/bin/sh
# Pravi foldere za danas i naredna 3 dana i briše foldere u kojima ništa nije menjano 14 dana.
M=/srv/ig-media
for d in 0 1 2 3; do
  dir=$M/$(date -d "+$d day" +%Y-%m-%d)
  mkdir -p "$dir" && chown 1000:1000 "$dir"
done
find "$M" -mindepth 1 -maxdepth 1 -type d -mtime +14 -exec rm -rf {} +
SH
chmod +x "$N8N/ig-media-odrzavanje.sh" && "$N8N/ig-media-odrzavanje.sh" || fail "skripta odrzavanja"
if ! crontab -l 2>/dev/null | grep -q ig-media-odrzavanje; then
  (crontab -l 2>/dev/null; echo "20 3 * * * $N8N/ig-media-odrzavanje.sh >/dev/null 2>&1") | crontab - || fail "cron"
fi
ok "cron i folderi: $(ls /srv/ig-media | tr '\n' ' ')"

# 6. Slika i servisi
echo "Pravim sliku nt-render (nekoliko minuta)..."
docker compose build nt-render >>"$LOG" 2>&1 || fail "docker compose build"
ok "slika nt-render"
docker compose up -d >>"$LOG" 2>&1 || fail "docker compose up -d"
ok "servisi podignuti"
for i in $(seq 1 30); do
  st=$(docker inspect -f '{{.State.Health.Status}}' "$(docker compose ps -q nt-render)" 2>/dev/null)
  [ "$st" = healthy ] && break; sleep 5
done
[ "$st" = healthy ] && ok "nt-render healthy" || echo "WARN nt-render status: $st" | tee -a "$LOG"
for i in $(seq 1 24); do
  code=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:5678/healthz); [ "$code" = 200 ] && break; sleep 5
done
[ "$code" = 200 ] && ok "n8n odgovara" || echo "WARN n8n healthz: $code" | tee -a "$LOG"

# 7. Javni URL
docker compose exec -T n8n sh -c 'mkdir -p /data/ig-media/proba && echo radi > /data/ig-media/proba/test.txt' >>"$LOG" 2>&1 || fail "n8n ne moze da pise u /data/ig-media"
body=$(curl -s https://n8n.nettech.rs/ig-media/proba/test.txt)
dirc=$(curl -s -o /dev/null -w '%{http_code}' https://n8n.nettech.rs/ig-media/proba/)
rm -rf /srv/ig-media/proba
[ "$body" = radi ] && ok "javni URL radi (spisak foldera: $dirc)" || fail "javni URL vratio: ${body:0:60}"
docker compose ps --format 'table {{.Service}}\t{{.Status}}' | tee -a "$LOG"
echo "GOTOVO s1"
