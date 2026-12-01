#!/usr/bin/env bash
# MoMa - instala o actualiza el panel de la red privada en el VPS, desde tu laptop:
#   ./remoto/panel/instalar.sh root@IP_DEL_VPS
# Queda en /opt/moma-panel como servicio (moma-panel) y solo se abre por WireGuard: http://10.8.0.1:8080
set -euo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DESTINO="${1:-}"
[ -n "$DESTINO" ] || { echo "Uso: ./remoto/panel/instalar.sh root@IP_DEL_VPS"; exit 1; }

ssh "$DESTINO" 'mkdir -p /opt/moma-panel'
scp -q "$AQUI/panel.py" "$AQUI/panel.html" "$DESTINO:/opt/moma-panel/"
scp -q "$AQUI/moma-panel.service" "$DESTINO:/etc/systemd/system/moma-panel.service"
ssh "$DESTINO" 'set -e
    chmod 755 /opt/moma-panel; chmod 644 /opt/moma-panel/*
    ufw allow in on wg0 to any port 8080 proto tcp comment "Panel MoMa" >/dev/null
    systemctl daemon-reload
    systemctl enable moma-panel >/dev/null 2>&1
    systemctl restart moma-panel
    sleep 2
    systemctl is-active moma-panel'
echo "Panel listo: http://10.8.0.1:8080 (con WireGuard activo)"
