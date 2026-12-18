#!/usr/bin/env bash
# Script de lancement de Kouman AI avec URL publique Cloudflare
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$DIR/backend"

echo "=========================================================="
echo "🚀 Démarrage de Kouman AI en mode public..."
echo "=========================================================="

# 1. Vérifier si uvicorn tourne déjà
if ! pgrep -f "app.main:app" > /dev/null; then
    echo "▶️ Lancement du serveur local Uvicorn..."
    /usr/local/bin/python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --ssl-keyfile=key.pem --ssl-certfile=cert.pem &
    sleep 5
fi

# 2. Lancer le tunnel Cloudflare (sans proxy ni SSL_CERT_FILE temporaire qui bloquent Go x509)
echo "🌐 Création du tunnel public HTTPS sécurisé..."
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY SSL_CERT_FILE CURL_CA_BUNDLE REQUESTS_CA_BUNDLE
"$DIR/bin/cloudflared" tunnel --url https://localhost:8000 --no-tls-verify
