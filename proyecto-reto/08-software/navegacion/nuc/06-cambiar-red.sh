#!/usr/bin/env bash
# Cambia la NUC a otra red Wi-Fi guardada, con vuelta automatica si no hay conectividad.
# Uso (con sudo):  sudo bash 06-cambiar-red.sh PERFIL IP_A_PROBAR PERFIL_DE_RESPALDO [segundos]
#   ej.  sudo bash 06-cambiar-red.sh RODRIGO-LAPTOP 192.168.137.1 Tec 45
# Si en N segundos no responde IP_A_PROBAR (normalmente la laptop), vuelve a PERFIL_DE_RESPALDO.
# Corre separado de la terminal: aunque se corte el SSH al cambiar de red, termina solo.
# Registro: /tmp/cambiar-red.log
set -u
PERFIL="${1:?falta el perfil destino}"
PRUEBA="${2:?falta la IP a probar}"
RESPALDO="${3:?falta el perfil de respaldo}"
ESPERA="${4:-45}"
LOG=/tmp/cambiar-red.log

if [ "${CAMBIAR_RED_HIJO:-}" != "1" ]; then
  CAMBIAR_RED_HIJO=1 setsid nohup bash "$0" "$@" > /dev/null 2>&1 < /dev/null &
  echo "Cambiando a '$PERFIL' en segundo plano. Si en ${ESPERA} s no responde $PRUEBA, vuelve a '$RESPALDO'."
  echo "Tu SSH se va a cortar: es normal. Registro en $LOG"
  exit 0
fi

{
  echo "$(date +%T) cambiando a $PERFIL"
  nmcli connection up "$PERFIL"
  ok=0
  for i in $(seq 1 "$ESPERA"); do
    if ping -c1 -W1 "$PRUEBA" > /dev/null 2>&1; then ok=1; break; fi
    sleep 1
  done
  if [ "$ok" = "1" ]; then
    echo "$(date +%T) OK: $PRUEBA responde en $PERFIL ($(hostname -I))"
  else
    echo "$(date +%T) FALLO: $PRUEBA no responde; volviendo a $RESPALDO"
    nmcli connection up "$RESPALDO"
    echo "$(date +%T) ahora en $RESPALDO ($(hostname -I))"
  fi
} >> "$LOG" 2>&1
