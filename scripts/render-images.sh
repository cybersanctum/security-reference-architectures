#!/usr/bin/env bash
# Render every architecture diagram to docs/images/<id>.png for slides, posts and the README.
# Needs Mermaid CLI:  npm install -g @mermaid-js/mermaid-cli
# GitHub renders the diagrams in docs/*.md by itself; images are optional extras.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v mmdc >/dev/null || { echo "install Mermaid CLI first: npm install -g @mermaid-js/mermaid-cli"; exit 1; }
mkdir -p docs/images
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
for f in architectures/*.yml; do
  id=$(basename "$f" .yml)
  python3 -c "import sys; from refarch.model import load_architecture; from refarch.render import mermaid; print(mermaid(load_architecture(sys.argv[1])))" "$f" > "$tmp/$id.mmd"
  mmdc ${PUPPETEER_CONFIG:+-p "$PUPPETEER_CONFIG"} -i "$tmp/$id.mmd" -o "docs/images/$id.png" -b white -s 2 >/dev/null
  echo "rendered docs/images/$id.png"
done
