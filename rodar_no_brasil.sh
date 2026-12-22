#!/usr/bin/env bash
# ============================================================
#  Gera a lista M3U do CineMax a partir do SEU computador
#  (Linux / macOS).
#
#  Uso:
#    chmod +x rodar_no_brasil.sh   # (só na primeira vez)
#    ./rodar_no_brasil.sh          # gera a lista
#    ./rodar_no_brasil.sh --push   # gera e envia pro GitHub
# ============================================================
set -euo pipefail
cd "$(dirname "$0")"

# --- localizar o Python 3 ---
if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "[ERRO] Python 3 não encontrado. Instale o Python 3 e tente de novo." >&2
  exit 1
fi

echo "============================================================"
echo " Gerando a lista CineMax (canais ao vivo)..."
echo " Fonte: addon Stremio CineMax"
echo "============================================================"
"$PY" gerar_cinemax.py

echo
echo "============================================================"
echo " Pronto! Lista gerada em: playlists/cinemax.m3u"
echo "============================================================"

# --- envio opcional para o GitHub ---
if [ "${1:-}" = "--push" ]; then
  if ! command -v git >/dev/null 2>&1; then
    echo "[ERRO] Git não encontrado. Instale o git para usar --push." >&2
    exit 1
  fi
  mkdir -p playlists
  git add playlists/cinemax.m3u
  if git diff --staged --quiet; then
    echo "Nenhuma mudança na lista; nada para enviar."
  else
    git commit -m "Atualização da lista CineMax"
    git pull --rebase --autostash origin main || true
    git push origin HEAD:main
    echo "Enviado para o GitHub."
  fi
fi
