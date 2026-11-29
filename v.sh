#!/usr/bin/env bash
# Prikaz kraja loga: bash v.sh [s1|s2] [broj redova]
tail -n "${2:-30}" ~/"${1:-s1}".log | cut -c1-160
