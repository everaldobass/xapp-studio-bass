#!/bin/bash
# instalacao de links para rodar do repositorio sem .deb (Fase 0)
set -e

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOCAL_BIN="$HOME/.local/bin"
LOCAL_LIB="$HOME/.local/lib/xapp-studio-bass"

mkdir -p "$LOCAL_BIN" "$LOCAL_LIB"

# Link do lancador GUI
cat > "$LOCAL_BIN/xapp-studio-bass" <<EOF
#!/usr/bin/python3
import sys
sys.path.insert(0, "$REPO_DIR/usr/lib/xapp-studio-bass")
from xapp_studio_bass.main import run
if __name__ == "__main__":
    sys.exit(run(sys.argv))
EOF
chmod +x "$LOCAL_BIN/xapp-studio-bass"

# Link do lancador CLI
cat > "$LOCAL_BIN/xapp-studio-bass-cli" <<EOF
#!/usr/bin/python3
import sys
sys.path.insert(0, "$REPO_DIR/usr/lib/xapp-studio-bass")
from xapp_studio_bass.cli import main
if __name__ == "__main__":
    sys.exit(main(sys.argv))
EOF
chmod +x "$LOCAL_BIN/xapp-studio-bass-cli"

# Compilar schemas localmente
if command -v glib-compile-schemas >/dev/null 2>&1; then
    glib-compile-schemas "$REPO_DIR/usr/share/glib-2.0/schemas" || true
fi

echo "Links criados em $LOCAL_BIN"
echo "Adicione $LOCAL_BIN ao PATH se necessario."
