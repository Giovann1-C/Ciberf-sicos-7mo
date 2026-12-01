#!/usr/bin/env bash
# Abre el HMI de las ruedas del AMR (detecta la FRDM sola). El robot debe estar en el aire.
cd "$(dirname "$0")/firmware/tools" && python3 hmi_ruedas.py "$@"
