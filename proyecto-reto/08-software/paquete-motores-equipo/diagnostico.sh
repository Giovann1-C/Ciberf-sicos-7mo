#!/usr/bin/env bash
# Revisa el montaje SIN mover motores.
cd "$(dirname "$0")/firmware/tools" && python3 diagnostico_solo_lectura.py "$@"
