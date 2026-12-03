#!/usr/bin/env bash
# Con la FRDM conectada por USB (J11): encuentra su puerto serie y le pide "ver" y "map" a la consola de bring-up.
# NO mueve motores. La consola va a 115200 (firmware en modo BRING-UP).
# Uso:  bash scripts/03-detectar-frdm.sh [/dev/ttyACM0]
set -uo pipefail
cd "$(dirname "$0")/.."

PORT="${1:-}"
if [ -z "$PORT" ]; then
  for d in /dev/ttyACM* /dev/ttyUSB*; do [ -e "$d" ] && PORT="$d" && break; done
fi
[ -n "$PORT" ] || { echo "No hay /dev/ttyACM* ni /dev/ttyUSB*. Revisa el cable USB-C en J11 y 'dmesg | tail'."; exit 1; }

echo "Puerto: $PORT"
udevadm info -q property -n "$PORT" | grep -E "ID_VENDOR_ID|ID_MODEL_ID|ID_SERIAL_SHORT|ID_MODEL=" || true
[ -r "$PORT" ] && [ -w "$PORT" ] || echo "AVISO: sin permiso en $PORT (grupo dialout; cierra sesion tras agregarte) o lo tiene ModemManager."

python3 - "$PORT" <<'EOF'
import sys
sys.path.insert(0, "firmware/tools")
from fwconsole import Console
c = Console(sys.argv[1])
for cmd in ("ver", "bat", "map"):
    print("> " + cmd)
    print(c.cmd(cmd))
c.close()
EOF
