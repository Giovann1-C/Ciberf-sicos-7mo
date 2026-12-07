#!/usr/bin/env bash
# MoMa - firewall de la NUC (ufw). Correr UNA vez en la NUC: sudo ./remoto/firewall_nuc.sh
#   Entrada bloqueada por defecto, salvo:
#   - SSH (22) por cualquier red, para no quedarte fuera si el tunel falla
#   - foxglove_bridge (8765), interfaz web (8090) y TigerVNC (5903) solo por los tuneles: wg0 y tailscale0
#   (en el WiFi solo durante una demo: sudo ./remoto/modo_demo.sh on)
#   Salida libre (WireGuard, apt, etc.). Lo de ROS dentro de la NUC (localhost) no lo toca ufw.
# Deshacer: sudo ufw disable
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Correr con sudo"; exit 1; }
command -v ufw >/dev/null || { echo "Falta ufw: sudo apt install ufw"; exit 1; }

echo "Se va a activar ufw: entrada bloqueada salvo SSH (22), y 8765, 8090 y 5903 (VNC) por wg0 y tailscale0."
read -r -p "Escribe SI para continuar: " R
[ "$R" = "SI" ] || { echo "Cancelado."; exit 1; }

ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp comment 'SSH'
for tunel in wg0 tailscale0; do
    ufw allow in on $tunel to any port 8765 proto tcp comment 'foxglove_bridge MoMa'
    ufw allow in on $tunel to any port 8090 proto tcp comment 'interfaz web MoMa'
    ufw allow in on $tunel to any port 5903 proto tcp comment 'TigerVNC MoMa'
done
ufw --force enable
ufw status verbose
