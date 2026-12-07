#!/usr/bin/env bash
# MoMa - revisar la red de la NUC en un solo comando (no cambia nada, no necesita sudo):
#   ./remoto/probar_red.sh
# Responde: ¿por donde sale a internet?, ¿llega al servidor?, ¿esta en la red privada (Headscale)?,
# ¿la red de la celda esta arriba y se ven el UR, el Kinova y el riel?, ¿choca alguna red?
# Usa remoto/celda.conf si existe (equipos de la celda y servidor); si no, solo revisa internet y la red privada.
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONF="$AQUI/celda.conf"
[ -f "$CONF" ] && source "$CONF"
if [ -t 1 ]; then V=$'\e[32m'; R=$'\e[31m'; A=$'\e[33m'; X=$'\e[0m'; else V=; R=; A=; X=; fi
ok()    { echo "  ${V}✔${X} $*"; }
mal()   { echo "  ${R}✖${X} $*"; FALLAS=$((FALLAS + 1)); }
aviso() { echo "  ${A}⚠${X} $*"; }
FALLAS=0

echo "== Salida a internet"
SALIDA="$(ip -4 route show default | head -1)"
DEV="$(sed -n 's/.* dev \([^ ]*\).*/\1/p' <<<"$SALIDA")"
if [ -z "$DEV" ]; then
    mal "Sin ruta a internet (ninguna red con salida)"
else
    RED="$(nmcli -t -f DEVICE,CONNECTION dev status | grep "^$DEV:" | cut -d: -f2-)"
    ok "Sale por $DEV ($RED)"
    if [ -n "${CELDA_TIPO:-}" ] && [ "${CELDA_SALIDA:-no}" != si ] && [ "$RED" = celda ]; then
        mal "La salida a internet es la red de la celda: revisa celda.conf (CELDA_SALIDA=no) y sudo ./remoto/celda.sh aplicar"
    fi
fi
if curl -s -o /dev/null --max-time 6 https://www.google.com; then ok "Internet por HTTPS"; else mal "Sin internet por HTTPS"; fi

echo "== Servidor y red privada"
if [ -n "${SERVIDOR_URL:-}" ] && [[ "$SERVIDOR_URL" != *IP-CON-GUIONES* ]]; then
    if curl -s --max-time 6 "$SERVIDOR_URL/health" | grep -q pass; then ok "Servidor Headscale responde ($SERVIDOR_URL)"
    else mal "No llega al servidor Headscale por HTTPS: la red bloquea el 443 hacia fuera, o hay proxy / portal"; fi
else
    aviso "Sin SERVIDOR_URL en celda.conf: no reviso el servidor directo"
fi
if command -v tailscale >/dev/null; then
    while read -r tipo resto; do
        case "$tipo" in
            ESTADO) [[ "$resto" == "Running EN_LINEA" ]] && ok "Red privada (Headscale) conectada" || mal "Red privada: $resto (sudo tailscale up)";;
            IP) ok "IP en la red privada: $resto  ->  interfaz web http://$resto:8090";;
            EQUIPO) echo "     · $resto";;
        esac
    done < <(tailscale status --json 2>/dev/null | python3 -c '
import json, sys
d = json.load(sys.stdin)
s = d.get("Self", {})
print("ESTADO", d.get("BackendState"), "EN_LINEA" if s.get("Online") else "FUERA")
print("IP", (s.get("TailscaleIPs") or ["?"])[0])
for p in (d.get("Peer") or {}).values():
    print("EQUIPO", (p.get("DNSName") or p.get("HostName") or "?").split(".")[0], "en linea" if p.get("Online") else "fuera de linea", p.get("CurAddr") or ("relay " + (p.get("Relay") or "?")))
' 2>/dev/null)
    if tailscale netcheck 2>/dev/null | grep -q "UDP: true"; then ok "UDP permitido: conexiones directas (mas rapidas)"
    else aviso "UDP bloqueado: el acceso remoto va por el relay del VPS (HTTPS). Funciona, un poco mas lento"; fi
else
    mal "Tailscale no esta instalado"
fi
if ping -c 1 -W 2 10.8.0.1 >/dev/null 2>&1; then ok "WireGuard puro al VPS (10.8.0.1)"
else aviso "WireGuard puro no llega al VPS (normal si la red bloquea UDP; Headscale es el que importa)"; fi
if ss -ltn | grep -q ':8090 '; then ok "Interfaz web (web.sh) escuchando"; else aviso "web.sh no esta corriendo"; fi

if [ -n "${CELDA_TIPO:-}" ]; then
    echo "== Red de la celda"
    IFACE="$([ "$CELDA_TIPO" = wifi ] && echo wlp58s0 || echo "$CELDA_INTERFAZ")"
    ACTIVA="$(nmcli -t -f NAME,DEVICE con show --active | grep '^celda:' | cut -d: -f2)"
    if [ -n "$ACTIVA" ]; then
        IP_CELDA="$(ip -4 -o addr show dev "$IFACE" | awk '{print $4}' | head -1)"
        ok "Conexion \"celda\" activa en $IFACE (${IP_CELDA:-sin IP})"
        # ¿la subred de la celda choca con las redes del robot?
        python3 - "$IP_CELDA" <<'PY' && ok "Sin choques de red" || mal "La subred de la celda choca con una red del robot: pedir otra subred al modem"
import ipaddress, sys
if not sys.argv[1]:
    sys.exit(0)
celda = ipaddress.ip_interface(sys.argv[1]).network
nuestras = {'WireGuard 10.8.0.0/24': '10.8.0.0/24', 'Headscale 100.64.0.0/10': '100.64.0.0/10', 'Docker 172.17.0.0/16': '172.17.0.0/16'}
choques = [n for n, r in nuestras.items() if celda.overlaps(ipaddress.ip_network(r))]
for n in choques:
    print(f'     · {celda} se encima con {n}')
sys.exit(1 if choques else 0)
PY
        for e in ${CELDA_EQUIPOS:-}; do
            nombre="${e%%=*}"; ip="${e#*=}"
            if ping -c 1 -W 2 "$ip" >/dev/null 2>&1; then ok "$nombre ($ip) responde"; else mal "$nombre ($ip) no responde"; fi
        done
        if [ "$DEV" = "$IFACE" ] && [ "${CELDA_SALIDA:-no}" != si ]; then
            mal "La salida a internet va por la celda: el acceso remoto depende del modem"
        fi
    else
        aviso "La conexion \"celda\" no esta activa ($IFACE): ¿cable conectado al modem? ¿sudo ./remoto/celda.sh aplicar?"
    fi
fi

echo
[ "$FALLAS" = 0 ] && echo "${V}Todo bien.${X}" || echo "${R}$FALLAS problema(s).${X} Ver arriba."
exit "$FALLAS"
