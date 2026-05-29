#!/bin/bash
# OpenROAD PPA Dashboard demo

set -euo pipefail

echo "OpenROAD PPA Dashboard demo"
echo "==========================="
echo ""

if [[ -f .venv/bin/activate ]]; then
  source .venv/bin/activate
fi

echo "Generating dashboard from examples/gcd..."
orpt html examples/gcd --out examples/gcd/dashboard.html
echo ""
echo "Done: examples/gcd/dashboard.html"
echo "Open it in a browser to explore Overview, Timing Paths, and path diagnosis."
