#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf build/lambda
mkdir -p build/lambda/pricewatch build/lambda/config
cp src/pricewatch/*.py build/lambda/pricewatch/
cp config/watchlist.json build/lambda/config/
