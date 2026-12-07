#!/usr/bin/env bash
# MoMa - conectar la NUC a la red de la celda (modem con UR, Kinova y riel) SIN perder internet ni el acceso remoto.
#   sudo ./remoto/celda.sh aplicar --simular   muestra lo que haria, sin cambiar nada
#   sudo ./remoto/celda.sh aplicar             crea la conexion "celda" y abre los puertos de la celda
#   sudo ./remoto/celda.sh quitar              borra la conexion "celda" y sus reglas del firewall
# Datos en remoto/celda.conf (copia de celda.conf.ejemplo). Despues: ./remoto/probar_red.sh
#
# Que hace:
#   - Conexion "celda" de NetworkManager (cable o WiFi) marcada como red LOCAL: nunca se usa como salida a internet
#     (ipv4.never-default), asi el WiFi/hotspot sigue llevando internet, Headscale y WireGuard.
#   - Firewall (ufw): en la interfaz de la celda solo entran los puertos de CELDA_PUERTOS_TCP (UR External Control).
#   - Se reconecta sola: al conectar el cable al modem, la NUC entra a la celda sin hacer nada.
set -euo pipefail
PATH="$PATH:/usr/sbin:/sbin"
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONF="$AQUI/celda.conf"
CONEXION="celda"
REGLA="MoMa celda"
SIMULAR=0
ACCION="${1:-}"
[ "${2:-}" = "--simular" ] && SIMULAR=1

correr() {   # ejecuta, o solo lo muestra con --simular
    if [ "$SIMULAR" = 1 ]; then printf '  [simulado] %s\n' "$*" >&2; else "$@"; fi
}

[ "$SIMULAR" = 1 ] || [ "$(id -u)" = 0 ] || { echo "Correr con sudo (o agregar --simular para solo ver)"; exit 1; }
[ -f "$CONF" ] || { echo "Falta $CONF: cp remoto/celda.conf.ejemplo remoto/celda.conf y llenarlo"; exit 1; }
# shellcheck disable=SC1090
source "$CONF"

borrar_reglas() {
    local numeros
    numeros="$(ufw status numbered 2>/dev/null | grep "$REGLA" | sed -n 's/^\[ *\([0-9]*\)\].*/\1/p' | sort -rn || true)"
    for n in $numeros; do correr ufw --force delete "$n" >/dev/null; done
}

case "$ACCION" in
    aplicar)
        SUBRED="${CELDA_SUBRED:-}"
        [ -n "$SUBRED" ] || { echo "Falta CELDA_SUBRED en celda.conf (p. ej. 192.168.3.0/24)"; exit 1; }
        if [ "$CELDA_TIPO" = wifi ]; then
            IFACE=wlp58s0
            [ -n "$CELDA_WIFI_SSID" ] || { echo "Falta CELDA_WIFI_SSID en celda.conf"; exit 1; }
            [ "$CELDA_INTERNET" = si ] || echo "⚠ CELDA_INTERNET=no: sin internet NO habra acceso remoto mientras este en la celda."
        else
            IFACE="$CELDA_INTERFAZ"
            ip link show "$IFACE" >/dev/null 2>&1 || { echo "No existe la interfaz $IFACE (ip -br link)"; exit 1; }
        fi

        # WiFi ya guardado en la NUC (con su clave): se reusa, solo se le da prioridad. Es la salida a internet.
        GUARDADA=""
        if [ "$CELDA_TIPO" = wifi ]; then
            GUARDADA="$(nmcli -t -f NAME,TYPE con show | grep ':802-11-wireless$' | cut -d: -f1 | while read -r c; do
                [ "$(nmcli -g 802-11-wireless.ssid con show "$c" 2>/dev/null)" = "$CELDA_WIFI_SSID" ] && echo "$c" && break; done)"
        fi
        if [ -n "$GUARDADA" ]; then
            echo "  WiFi \"$CELDA_WIFI_SSID\" ya guardado en la NUC (perfil \"$GUARDADA\"): se reusa con prioridad ${CELDA_PRIORIDAD:-110}"
            correr nmcli con modify "$GUARDADA" connection.autoconnect yes connection.autoconnect-priority "${CELDA_PRIORIDAD:-110}"
        else
        # 1) Conexion de NetworkManager (se rehace desde cero para que quede igual a celda.conf)
        nmcli -t -f NAME con show | grep -qx "$CONEXION" && correr nmcli con delete "$CONEXION" >/dev/null
        if [ "$CELDA_TIPO" = wifi ]; then
            correr nmcli con add type wifi ifname "$IFACE" con-name "$CONEXION" ssid "$CELDA_WIFI_SSID" \
                wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$CELDA_WIFI_CLAVE"
        else
            correr nmcli con add type ethernet ifname "$IFACE" con-name "$CONEXION"
        fi
        if [ "$CELDA_IP" = auto ]; then
            correr nmcli con modify "$CONEXION" ipv4.method auto
        else
            correr nmcli con modify "$CONEXION" ipv4.method manual ipv4.addresses "$CELDA_IP"
        fi
        if [ "$CELDA_SALIDA" = si ]; then
            correr nmcli con modify "$CONEXION" ipv4.never-default no ipv4.route-metric 700
        else
            # red local: rutas solo a la subred de la celda, nunca la salida a internet ni el DNS
            correr nmcli con modify "$CONEXION" ipv4.never-default yes ipv4.ignore-auto-dns yes ipv4.route-metric 900
        fi
        correr nmcli con modify "$CONEXION" ipv6.method disabled connection.autoconnect yes \
            connection.autoconnect-priority 50
        fi

        # 2) Firewall: solo los puertos de la celda y solo en su interfaz
        if command -v ufw >/dev/null || [ -x /usr/sbin/ufw ]; then
            borrar_reglas
            for p in $CELDA_PUERTOS_TCP; do
                # solo desde la subred de la celda: en otra red (Tec, hotspot) estos puertos siguen cerrados
                correr ufw allow in on "$IFACE" from "$SUBRED" to any port "$p" proto tcp comment "$REGLA" >/dev/null
            done
        fi

        # 3) Levantarla si ya hay cable / WiFi (el WiFi guardado se conecta solo cuando esta a la vista)
        if [ -n "$GUARDADA" ]; then
            :
        elif [ "$SIMULAR" = 1 ]; then
            correr nmcli con up "$CONEXION"
        elif ! nmcli con up "$CONEXION" >/dev/null 2>&1; then
            echo "  (la conexion \"$CONEXION\" queda lista: se activa sola al conectar el cable al modem)"
        fi
        echo "Celda configurada en $IFACE, puertos solo desde $SUBRED ($([ -n "$GUARDADA" ] || [ "$CELDA_SALIDA" = si ] && echo 'tambien es la salida a internet' || echo 'solo red local')). Revisar: ./remoto/probar_red.sh"
        ;;
    quitar)
        if nmcli -t -f NAME con show | grep -qx "$CONEXION"; then correr nmcli con delete "$CONEXION" >/dev/null; fi
        { command -v ufw >/dev/null || [ -x /usr/sbin/ufw ]; } && borrar_reglas
        echo "Conexion \"$CONEXION\" y reglas de la celda quitadas."
        ;;
    *)
        echo "Uso: sudo ./remoto/celda.sh aplicar [--simular] | quitar [--simular]"
        exit 2
        ;;
esac
