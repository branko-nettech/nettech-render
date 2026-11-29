#!/usr/bin/env bash
# Preuzima OFL fontove (Asap, Ubuntu) iz google/fonts repozitorijuma u templates/fonts/.
# Pokreće se jednom na mašini sa pristupom internetu (npr. na VPS-u pri postavljanju).
#
# Na serveru: bash render/fetch_fonts.sh, pa REQUIRE_BRAND_FONTS=1 pytest render/tests
# (sa REQUIRE_BRAND_FONTS=1 testovi limita padaju umesto da se preskoče kad fontova nema;
# bez fontova je provera max_chars samo "fallback sanity" i limiti nisu potvrđeni).
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)/templates/fonts"
BASE="https://raw.githubusercontent.com/google/fonts/main/ofl"
BASE_U="https://raw.githubusercontent.com/google/fonts/main/ufl"  # Ubuntu je pod UFL licencom
mkdir -p "$DIR"
get() { # url, odredišni fajl
  echo "-> $2"
  curl -fsSL --retry 3 -o "$DIR/$2" "$1"
}
get "$BASE/asap/Asap%5Bwdth%2Cwght%5D.ttf" Asap-Variable.ttf
get "$BASE_U/ubuntu/Ubuntu-Regular.ttf" Ubuntu-Regular.ttf
get "$BASE_U/ubuntu/Ubuntu-Medium.ttf" Ubuntu-Medium.ttf
get "$BASE_U/ubuntu/Ubuntu-Bold.ttf" Ubuntu-Bold.ttf
echo "Gotovo: $(ls "$DIR" | tr '\n' ' ')"
