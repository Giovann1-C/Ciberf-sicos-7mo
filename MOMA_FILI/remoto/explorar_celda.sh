#!/usr/bin/env bash
# MoMa - explorar la red de la celda (modem con UR, Kinova y riel) desde una laptop o la NUC ya conectada a ella.
#   ./remoto/explorar_celda.sh            usa la interfaz por la que se llega a la red actual
#   ./remoto/explorar_celda.sh eno1       o una interfaz en particular
# Solo LEE: no cambia nada ni necesita sudo. Encuentra la subred, la puerta de enlace, si el modem da internet y
# que equipos responden (identifica UR, Kinova, Modbus, MQTT y web por sus puertos). Al final sugiere celda.conf.
# Por seguridad no corre en el WiFi del Tec ni en redes de mas de 512 direcciones (no es para escanear redes ajenas).
set -uo pipefail
IFACE="${1:-}"
if [ -z "$IFACE" ]; then
    IFACE="$(ip -4 route show default | head -1 | sed -n 's/.* dev \([^ ]*\).*/\1/p')"
fi
[ -n "$IFACE" ] || { echo "No encuentro la interfaz de la red (¿conectado al modem?). Uso: $0 INTERFAZ"; exit 1; }
RED_WIFI="$(nmcli -t -f DEVICE,CONNECTION dev status 2>/dev/null | grep "^$IFACE:" | cut -d: -f2-)"
CIDR="$(ip -4 -o addr show dev "$IFACE" | awk '{print $4}' | head -1)"
[ -n "$CIDR" ] || { echo "$IFACE no tiene IP: ¿conectado? ¿el modem da DHCP?"; exit 1; }
case "$RED_WIFI" in Tec|Tec*) echo "Estás en \"$RED_WIFI\": no exploro la red del Tec."; exit 1 ;; esac

echo "== Red"
echo "  Interfaz: $IFACE ($RED_WIFI)   IP: $CIDR"
GW="$(ip -4 route show default dev "$IFACE" 2>/dev/null | awk '{print $3}' | head -1)"
echo "  Puerta de enlace (modem): ${GW:-ninguna}"
python3 - "$CIDR" <<'PY' || exit 1
import ipaddress, sys
red = ipaddress.ip_interface(sys.argv[1]).network
print(f'  Subred: {red}  ({red.num_addresses} direcciones)')
if red.num_addresses > 512:
    print('  Red demasiado grande para explorarla (no parece la red de una celda). Me detengo.')
    sys.exit(1)
for nombre, r in (('WireGuard', '10.8.0.0/24'), ('Headscale', '100.64.0.0/10'), ('Docker', '172.17.0.0/16')):
    if red.overlaps(ipaddress.ip_network(r)):
        print(f'  ✖ CHOQUE: se encima con la red {nombre} del robot ({r}): pedir otra subred para el modem')
PY
if curl -s -o /dev/null --max-time 5 --interface "$IFACE" https://www.google.com; then
    echo "  Internet por el modem: sí"
else
    echo "  Internet por el modem: no (o bloqueado)"
fi

echo "== Equipos (ping a toda la subred, ~10 s)"
mapfile -t IPS < <(python3 -c "import ipaddress,sys; print('\n'.join(str(h) for h in ipaddress.ip_interface(sys.argv[1]).network.hosts()))" "$CIDR")
MIA="${CIDR%/*}"
TMP="$(mktemp -d)"
for ip in "${IPS[@]}"; do
    [ "$ip" = "$MIA" ] && continue
    ( ping -c 1 -W 1 -I "$IFACE" "$ip" >/dev/null 2>&1 && touch "$TMP/$ip" ) &
    while [ "$(jobs -r | wc -l)" -ge 64 ]; do sleep 0.05; done
done
wait
# Equipos que no contestan ping pero estan en la tabla ARP
ip neigh show dev "$IFACE" 2>/dev/null | awk '$NF!="FAILED" && $NF!="INCOMPLETE"{print $1}' | while read -r ip; do touch "$TMP/$ip"; done
ENCONTRADOS=$(ls "$TMP" | sort -t. -k4,4n)
[ -n "$ENCONTRADOS" ] || echo "  Ninguno respondió (¿el modem aísla a los clientes?)"

puerto() { timeout 1 bash -c "exec 3<>/dev/tcp/$1/$2" 2>/dev/null; }
banner() { timeout 2 bash -c "exec 3<>/dev/tcp/$1/$2; head -c 80 <&3" 2>/dev/null | tr -d '\r' | head -1; }
SUGERENCIA=""
for ip in $ENCONTRADOS; do
    MAC="$(ip neigh show "$ip" dev "$IFACE" 2>/dev/null | awk '{print $3}')"
    QUE=()
    TIPO=""
    if puerto "$ip" 29999; then
        b="$(banner "$ip" 29999)"
        QUE+=("UR dashboard (29999)${b:+: $b}"); TIPO=ur
    fi
    puerto "$ip" 30002 && QUE+=("UR primary (30002)") && TIPO=ur
    puerto "$ip" 10000 && QUE+=("Kinova Kortex (10000)") && TIPO="${TIPO:-kinova}"
    puerto "$ip" 502 && QUE+=("Modbus TCP (502): PLC / riel?") && TIPO="${TIPO:-plc}"
    puerto "$ip" 44818 && QUE+=("EtherNet/IP (44818): PLC Allen-Bradley?") && TIPO="${TIPO:-plc}"
    puerto "$ip" 1883 && QUE+=("MQTT (1883)")
    puerto "$ip" 80 && QUE+=("web (80)")
    puerto "$ip" 22 && QUE+=("SSH (22)")
    [ "$ip" = "$GW" ] && QUE=("MODEM / puerta de enlace" "${QUE[@]}")
    printf "  %-15s %-17s %s\n" "$ip" "${MAC:-?}" "$(IFS='; '; echo "${QUE[*]:-sin puertos conocidos}")"
    [ -n "$TIPO" ] && SUGERENCIA="$SUGERENCIA $TIPO=$ip"
done
rm -rf "$TMP"

echo "== Sugerencia para remoto/celda.conf"
echo "  CELDA_EQUIPOS=\"${SUGERENCIA# }\""
echo "  (la IP fija de la NUC va en CELDA_IP: la que tenga configurada el URCap External Control del UR, con la máscara $(echo "$CIDR" | cut -d/ -f2))"
