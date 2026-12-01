#!/usr/bin/env python3
"""Panel de la red privada del MoMa. Corre en el VPS y solo escucha en la IP de WireGuard (10.8.0.1:8080).

  GET /             la pagina (panel.html)
  GET /api/estado   JSON: cada equipo del tunel, si esta conectado, latencia, trafico y servicios

Conectado = hubo handshake de WireGuard en los ultimos EN_LINEA_S segundos (con keepalive de 25 s se renueva
cada ~2 min). Cada SONDEO_S segundos ademas hace ping a cada equipo y prueba sus puertos (SSH, Foxglove).
Solo usa la biblioteca estandar de Python. Necesita CAP_NET_ADMIN para 'wg show' (ver moma-panel.service).
"""
import json
import re
import socket
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DIRECCION = ('10.8.0.1', 8080)
INTERFAZ = 'wg0'
EN_LINEA_S = 180
SONDEO_S = 5.0
EQUIPOS = {
    '10.8.0.2': {'nombre': 'NUC del MoMa', 'tipo': 'robot', 'puertos': {'SSH': 22, 'Foxglove': 8765, 'Control web': 8090}},
    '10.8.0.3': {'nombre': 'Laptop', 'tipo': 'laptop', 'puertos': {}},
}
HTML = (Path(__file__).resolve().parent / 'panel.html').read_bytes()

sondeos = {}            # ip -> {'latencia_ms': float | None, 'servicios': {nombre: bool}}
candado = threading.Lock()
inicio = time.time()


def wg_dump():
    """Interfaz y peers de 'wg show <if> dump'. La llave privada (1.a linea) nunca sale de aqui."""
    salida = subprocess.run(['wg', 'show', INTERFAZ, 'dump'], capture_output=True, text=True, timeout=3)
    if salida.returncode != 0:
        return None, []
    lineas = [l.split('\t') for l in salida.stdout.strip().splitlines()]
    interfaz = {'puerto': int(lineas[0][2])}
    peers = []
    for c in lineas[1:]:
        peers.append({'llave': c[0], 'endpoint': None if c[2] == '(none)' else c[2],
                      'ips': c[3].split(','), 'handshake': int(c[4]), 'rx': int(c[5]), 'tx': int(c[6])})
    return interfaz, peers


def latencia(ip):
    r = subprocess.run(['ping', '-c', '1', '-W', '1', ip], capture_output=True, text=True)
    m = re.search(r'time=([\d.]+)', r.stdout)
    return float(m.group(1)) if r.returncode == 0 and m else None


def puerto_abierto(ip, puerto):
    try:
        with socket.create_connection((ip, puerto), timeout=0.8):
            return True
    except OSError:
        return False


def sondear():
    while True:
        for ip, eq in EQUIPOS.items():
            dato = {'latencia_ms': latencia(ip),
                    'servicios': {n: puerto_abierto(ip, p) for n, p in eq['puertos'].items()}}
            with candado:
                sondeos[ip] = dato
        time.sleep(SONDEO_S)


def estado():
    interfaz, peers = wg_dump()
    ahora = int(time.time())
    equipos = []
    for p in peers:
        ip = p['ips'][0].split('/')[0]
        eq = EQUIPOS.get(ip, {'nombre': f'Equipo {ip}', 'tipo': 'otro', 'puertos': {}})
        hace = ahora - p['handshake'] if p['handshake'] else None
        with candado:
            s = sondeos.get(ip, {'latencia_ms': None, 'servicios': {}})
        equipos.append({'nombre': eq['nombre'], 'tipo': eq['tipo'], 'ip': ip,
                        'conectado': hace is not None and hace < EN_LINEA_S,
                        'handshake_hace_s': hace, 'endpoint': p['endpoint'],
                        'rx': p['rx'], 'tx': p['tx'], 'latencia_ms': s['latencia_ms'],
                        'servicios': s['servicios']})
    return {'vps': {'activo': interfaz is not None, 'ip': DIRECCION[0],
                    'puerto': interfaz['puerto'] if interfaz else None,
                    'panel_activo_s': int(time.time() - inicio)},
            'equipos': equipos, 'hora': ahora}


class Panel(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path in ('/', '/index.html'):
            self.responder(200, 'text/html; charset=utf-8', HTML)
        elif self.path == '/api/estado':
            self.responder(200, 'application/json', json.dumps(estado()).encode())
        else:
            self.responder(404, 'text/plain; charset=utf-8', b'No encontrado')

    def responder(self, codigo, tipo, cuerpo):
        self.send_response(codigo)
        self.send_header('Content-Type', tipo)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, *_):
        pass


if __name__ == '__main__':
    threading.Thread(target=sondear, daemon=True).start()
    print(f'Panel MoMa en http://{DIRECCION[0]}:{DIRECCION[1]}', flush=True)
    ThreadingHTTPServer(DIRECCION, Panel).serve_forever()
