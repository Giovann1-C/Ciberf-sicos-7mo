#!/usr/bin/env bash
# MoMa - genera las claves y las 3 configuraciones de WireGuard (VPS, NUC, laptop) en remoto/claves/.
#   ./generar_wg.sh IP_O_DOMINIO_DEL_VPS [PUERTO_UDP]      (puerto por defecto 443: el WiFi del Tec suele
#                                                          bloquear el 51820)
# Correrlo UNA vez en cualquier computadora con WireGuard (sudo apt install wireguard-tools).
# remoto/claves/ tiene llaves privadas: NO se sube al repositorio (.gitignore) ni se manda por chat.
#
#   10.8.0.1  VPS     (IP publica, recibe a los otros dos)
#   10.8.0.2  NUC     (se conecta sola al VPS y mantiene el tunel con keepalive)
#   10.8.0.3  laptop
set -euo pipefail
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SALIDA="$AQUI/claves"
VPS="${1:-}"; PUERTO="${2:-443}"

[ -n "$VPS" ] || { echo "Uso: ./generar_wg.sh IP_O_DOMINIO_DEL_VPS [PUERTO_UDP]"; exit 1; }
command -v wg >/dev/null || { echo "Falta WireGuard: sudo apt install wireguard-tools"; exit 1; }
[ ! -e "$SALIDA" ] || { echo "Ya existe $SALIDA. Borrala a mano si de verdad quieres claves nuevas."; exit 1; }

umask 077
mkdir -p "$SALIDA"
for n in vps nuc laptop; do
    wg genkey > "$SALIDA/$n.key"
    wg pubkey < "$SALIDA/$n.key" > "$SALIDA/$n.pub"
done
priv() { cat "$SALIDA/$1.key"; }
pub()  { cat "$SALIDA/$1.pub"; }

# VPS: reenvia entre laptop y NUC (ip_forward + FORWARD solo dentro de wg0).
cat > "$SALIDA/vps-wg0.conf" <<EOF
# VPS -> /etc/wireguard/wg0.conf
[Interface]
Address = 10.8.0.1/24
ListenPort = $PUERTO
PrivateKey = $(priv vps)
PostUp = sysctl -w net.ipv4.ip_forward=1; iptables -A FORWARD -i wg0 -o wg0 -j ACCEPT
PostDown = iptables -D FORWARD -i wg0 -o wg0 -j ACCEPT

[Peer]
# NUC del MoMa
PublicKey = $(pub nuc)
AllowedIPs = 10.8.0.2/32

[Peer]
# laptop
PublicKey = $(pub laptop)
AllowedIPs = 10.8.0.3/32
EOF

# Clientes: solo 10.8.0.0/24 va por el tunel; internet sigue saliendo normal.
cliente() {
    cat > "$SALIDA/$1-wg0.conf" <<EOF
# $1 -> /etc/wireguard/wg0.conf
[Interface]
Address = $2/24
PrivateKey = $(priv "$1")

[Peer]
# VPS
PublicKey = $(pub vps)
Endpoint = $VPS:$PUERTO
AllowedIPs = 10.8.0.0/24
PersistentKeepalive = 25
EOF
}
cliente nuc 10.8.0.2
cliente laptop 10.8.0.3

echo "Listo en $SALIDA:"
echo "  vps-wg0.conf     -> VPS:    /etc/wireguard/wg0.conf   (abrir UDP $PUERTO en su firewall)"
echo "  nuc-wg0.conf     -> NUC:    /etc/wireguard/wg0.conf"
echo "  laptop-wg0.conf  -> laptop: /etc/wireguard/wg0.conf"
echo "En cada una: sudo systemctl enable --now wg-quick@wg0"
