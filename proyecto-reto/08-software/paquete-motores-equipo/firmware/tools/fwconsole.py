#!/usr/bin/env python3
"""Cliente de la consola de bring-up de la FRDM (o del simulador de PC).

Interactivo:   python3 fwconsole.py /dev/ttyACM0            (Windows: COM5)
               python3 fwconsole.py /tmp/amr_mcu            (simulador: ./amr_fw_sim --bringup)
Como modulo:   from fwconsole import Console; c = Console("/tmp/amr_mcu"); c.cmd("ver")

Requiere pyserial (pip install pyserial).
"""
import sys
import time

import serial


class Console:
    def __init__(self, port, baud=115200, timeout=0.2):
        self.ser = serial.Serial(port, baud, timeout=timeout)
        time.sleep(0.2)
        self.ser.reset_input_buffer()

    def close(self):
        self.ser.close()

    def _read_until(self, markers, timeout):
        """Lee hasta ver alguno de los marcadores o agotar el tiempo. Devuelve el texto."""
        buf = b""
        t_end = time.time() + timeout
        while time.time() < t_end:
            chunk = self.ser.read(4096)
            if chunk:
                buf += chunk
                text = buf.decode("utf-8", "replace")
                if any(m in text for m in markers):
                    break
        return buf.decode("utf-8", "replace")

    def cmd(self, line, timeout=3.0):
        """Para comandos cortos: espera el prompt '> '."""
        self.ser.write((line + "\n").encode())
        return self._read_until(["\n> "], timeout)

    def timed(self, line, expect_ms, extra=3.0):
        """Para step/pid/encw: espera 'END' (o un STOP/ERR) y devuelve las lineas."""
        self.ser.write((line + "\n").encode())
        return self._read_until(["END", "ERR", "STOP"], expect_ms / 1000.0 + extra)

    def stop(self):
        self.ser.write(b"x")
        return self._read_until(["\n> "], 2.0)


def csv_rows(text):
    """Extrae filas numericas CSV de una respuesta de step/pid."""
    rows = []
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln or ln[0] in "#t>" or ln.startswith(("END", "STOP", "ERR", "OK")):
            continue
        parts = ln.split(",")
        try:
            rows.append([float(p) for p in parts])
        except ValueError:
            pass
    return rows


def main():
    port = sys.argv[1] if len(sys.argv) > 1 else "/tmp/amr_mcu"
    baud = int(sys.argv[2]) if len(sys.argv) > 2 else 115200
    c = Console(port, baud)
    print("Conectado a %s a %d baud. Escribe comandos (help). Ctrl+C sale; cualquier tecla detiene una prueba." % (port, baud))
    try:
        while True:
            line = input("> ")
            c.ser.write((line + "\n").encode())
            t_end = time.time() + 0.5
            quiet = 0.0
            while True:
                data = c.ser.read(4096)
                if data:
                    sys.stdout.write(data.decode("utf-8", "replace").replace("\r", ""))
                    sys.stdout.flush()
                    t_end = time.time() + 0.5
                elif time.time() > t_end:
                    break
    except (KeyboardInterrupt, EOFError):
        c.ser.write(b"x")
        print()


if __name__ == "__main__":
    main()
