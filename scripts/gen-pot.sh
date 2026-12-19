#!/bin/bash
# Gera o .pot a partir dos fontes (gettext)
set -e

REPO_DIR="$(cd "$(dirname "$0")/.." && repo_dir="$REPO_DIR" && cd "$repo_dir" && pwd)"

cd "$REPO_DIR"

# Coleta strings com _() nos arquivos Python
find usr/lib/xapp-studio-bass -name '*.py' -print0 | xargs -0 python3 -m xgettext \
    --language=Python \
    --keyword=_ \
    --from-code=UTF-8 \
    -o po/xapp-studio-bass.pot \
    2>/dev/null || true

echo "pot gerado em po/xapp-studio-bass.pot"
