#!/usr/bin/env bash
# Pregled: bash v.sh [s1|s2] [broj redova]   ili   bash v.sh r   (log servisa nt-render)
if [ "${1:-}" = r ]; then cd ~/n8n && docker compose logs --tail "${2:-30}" nt-render 2>&1 | cut -c1-160; exit; fi
if [ "${1:-}" = t ]; then grep -nE "passed|failed|skipped|error|Error|FAIL" ~/s2.log | cut -c1-160 | tail -n 20; exit; fi
tail -n "${2:-30}" ~/"${1:-s1}".log | cut -c1-160
