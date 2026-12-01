#!/usr/bin/env bash
# MoMa - firewall de la NUC (ufw). Correr UNA vez en la NUC: sudo ./remoto/firewall_nuc.sh
#   Entrada bloqueada por defecto, salvo:
#   - SSH (22) por cualquier red, para no quedarte fuera si WireGuard falla
#   - foxglove_bridge (8765) e interfaz web (8090) solo por wg0
#   Salida libre (WireGuard, apt, etc.). Lo de ROS dentro de la NUC (localhost) no lo toca ufw.
# Deshacer: sudo ufw disable
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Correr con sudo"; exit 1; }
command -v ufw >/dev/null || { echo "Falta ufw: sudo apt install ufw"; exit 1; }

echo "Se va a activar ufw: entrada bloqueada salvo SSH (22), 8765 y 8090 por wg0."
read -r -p "Escribe SI para continuar: " R
[ "$R" = "SI" ] || { echo "Cancelado."; exit 1; }

ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp comment 'SSH'
ufw allow in on wg0 to any port 8765 proto tcp comment 'foxglove_bridge MoMa'
ufw allow in on wg0 to any port 8090 proto tcp comment 'interfaz web MoMa'
ufw --force enable
ufw status verbose
