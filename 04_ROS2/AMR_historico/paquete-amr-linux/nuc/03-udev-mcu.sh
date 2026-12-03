#!/usr/bin/env bash
# Crea /dev/amr_mcu estable para el adaptador USB-UART del S32K312.
# 1) Conecta el adaptador y corre:   bash 03-udev-mcu.sh --listar
# 2) Aplica la regla:                bash 03-udev-mcu.sh VID:PID [SERIAL]
#    ej.  bash 03-udev-mcu.sh 0403:6001 A50285BI
# Con SERIAL la regla distingue dos adaptadores del mismo modelo (recomendado si
# el LiDAR tambien es USB-serie con chip igual).
set -euo pipefail

if [ "${1:-}" = "--listar" ] || [ $# -eq 0 ]; then
  for d in /dev/ttyUSB* /dev/ttyACM*; do
    [ -e "$d" ] || continue
    echo "== $d"
    udevadm info -q property -n "$d" | grep -E "ID_VENDOR_ID|ID_MODEL_ID|ID_SERIAL_SHORT|ID_MODEL="
  done
  echo; echo "Usa:  bash $0 <ID_VENDOR_ID>:<ID_MODEL_ID> [<ID_SERIAL_SHORT>]"
  exit 0
fi

IFS=: read -r VID PID <<< "$1"
SER="${2:-}"
RULE="SUBSYSTEM==\"tty\", ATTRS{idVendor}==\"$VID\", ATTRS{idProduct}==\"$PID\""
[ -n "$SER" ] && RULE="$RULE, ATTRS{serial}==\"$SER\""
RULE="$RULE, SYMLINK+=\"amr_mcu\", GROUP=\"dialout\", MODE=\"0660\""

echo "$RULE" | sudo tee /etc/udev/rules.d/99-amr-mcu.rules
sudo udevadm control --reload-rules
sudo udevadm trigger
echo "Reconecta el adaptador y comprueba:  ls -l /dev/amr_mcu"
