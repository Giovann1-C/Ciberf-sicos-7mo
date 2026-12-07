#!/usr/bin/env bash
# MoMa - abre o cierra la interfaz web (8090) y TigerVNC (5903) en el WiFi actual, para una demostracion (en la NUC):
#   sudo ./remoto/modo_demo.sh on     abrir 8090 y 5903 en la red WiFi actual (p. ej. el hotspot de un telefono)
#   sudo ./remoto/modo_demo.sh off    volver a cerrarlo (dejarlo siempre asi al terminar)
# Junto con:  ./web.sh demo
# Se niega a abrirlo si la NUC esta en el WiFi del Tec: ahi cualquiera podria mover el robot.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Correr con sudo"; exit 1; }
REGLA="MoMa modo demo"
PUERTOS="8090 5903"      # interfaz web y TigerVNC (pantalla :3)

borrar_reglas() {
    # numeros de las reglas del modo demo, del ultimo al primero para que no se recorran
    local numeros
    numeros="$(ufw status numbered | grep -E "$REGLA|interfaz web MoMa \(modo demo\)" | sed -n 's/^\[ *\([0-9]*\)\].*/\1/p' | sort -rn || true)"
    for n in $numeros; do
        ufw --force delete "$n" >/dev/null
    done
}

case "${1:-}" in
    on)
        IFACE="$(ip -4 -o route get 1.1.1.1 | sed -n 's/.* dev \([^ ]*\) .*/\1/p')"
        RED="$(nmcli -t -f active,ssid dev wifi | sed -n 's/^yes://p' | head -1)"
        [ -n "$IFACE" ] || { echo "No encuentro la conexion de la NUC"; exit 1; }
        [ "$RED" != "Tec" ] || { echo "La NUC esta en el WiFi \"Tec\": conectala al hotspot de un telefono"; exit 1; }
        borrar_reglas
        for p in $PUERTOS; do
            ufw allow in on "$IFACE" to any port "$p" proto tcp comment "$REGLA" >/dev/null
        done
        IP="$(ip -4 -o addr show dev "$IFACE" | awk '{print $4}' | cut -d/ -f1 | head -1)"
        echo "Modo demo ABIERTO en \"${RED:-cable}\" ($IFACE)."
        echo "  Interfaz web: http://$IP:8090"
        echo "  TigerVNC:     $IP:5903"
        echo "Al terminar: sudo ./remoto/modo_demo.sh off"
        ;;
    off)
        borrar_reglas
        echo "Modo demo CERRADO: interfaz web y VNC solo por los tuneles y en la NUC."
        ;;
    *)
        echo "Uso: sudo ./remoto/modo_demo.sh on | off"
        exit 2
        ;;
esac
