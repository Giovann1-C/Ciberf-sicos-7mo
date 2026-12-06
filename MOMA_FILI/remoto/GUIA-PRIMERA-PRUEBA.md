# Primera prueba del control remoto del FiLi

Guía para conectar la NUC a la red privada y controlar el robot desde fuera. Lo del VPS ya está hecho:
WireGuard corre en `10.8.0.1` y el panel en `http://10.8.0.1:8080`.

Tiempo estimado en el laboratorio: **30–45 min**.

---

## A. Hoy en la noche, en tu laptop (15 min)

- [ ] **Subir los cambios a GitHub:** `cd ~/Sistemas-Ciber-Fisicos-main && git push origin main`
- [ ] **Copiar a una USB:**
  - `MOMA_FILI/remoto/claves/nuc-wg0.conf` (lleva la llave privada de la NUC: no mandarla por WhatsApp)
  - la carpeta `MOMA_FILI/` completa, por si la NUC no tiene internet o no tiene el repo con git
- [ ] **Instalar Lichtblick** (visor libre compatible con Foxglove):
  descargar el `.deb` de <https://github.com/Lichtblick-Suite/lichtblick/releases> e instalarlo con
  `sudo apt install ./lichtblick-*.deb`
- [ ] **Probar que tu laptop entra al túnel:** abrir `http://10.8.0.1:8080`. Debe salir "Laptop · Conectado".
- [ ] Cargar la laptop y llevar el celular con datos: se usa como red "de fuera" para la prueba.

---

## B. En el laboratorio, en la NUC (20 min)

Con el robot **apagado** (o con el paro presionado). Todo esto va en una terminal de la NUC.

### 1. Actualizar el código

Si `~/MOMA_FILI` viene del repositorio: `cd ~/Sistemas-Ciber-Fisicos && git pull`.
Si no, copiar desde la USB a `~/MOMA_FILI/` estos archivos (reemplazando los viejos):
`red.sh`, `start.sh`, `cobot.sh`, `demo.sh`, `vision.sh`, `ruta.sh`, `save_map.sh` y la carpeta `remoto/`.

```bash
cd ~/MOMA_FILI && chmod +x *.sh remoto/*.sh remoto/panel/*.sh && ls red.sh remoto/
```

### 2. Instalar lo necesario

```bash
sudo apt update && sudo apt install -y wireguard openssh-server ros-jazzy-foxglove-bridge
```

### 3. Conectar la NUC al túnel

Con la USB conectada (ajustar la ruta de la USB):

```bash
sudo cp /media/$USER/*/nuc-wg0.conf /etc/wireguard/wg0.conf && sudo chmod 600 /etc/wireguard/wg0.conf
```

```bash
sudo systemctl enable --now wg-quick@wg0 && sleep 5 && sudo wg show
```

✅ Debe aparecer **`latest handshake: X seconds ago`**. Si no aparece después de 30 s → [Problemas](#d-si-algo-falla).

```bash
ping -c 3 10.8.0.1
```

### 4. Firewall de la NUC

```bash
sudo ./remoto/firewall_nuc.sh
```

Escribir `SI`. Deja entrar solo SSH y Foxglove (este último solo por el túnel).

### 5. Anotar el usuario de la NUC

```bash
whoami
```

Lo vas a necesitar para `ssh USUARIO@10.8.0.2`.

---

## C. La prueba (15 min)

**Regla:** siempre hay alguien junto al robot con el **paro físico** en la mano. Si se cae la conexión, las
ruedas frenan solas en menos de 1 s, pero **el brazo termina su trayectoria**.

### 1. Ponerte "fuera" de la red del Tec

Conecta tu laptop al **hotspot del celular** (datos móviles), no al WiFi del Tec. Así pruebas de verdad
desde otra red. Si WireGuard no reconecta solo: `sudo systemctl restart wg-quick@wg0`.

### 2. Revisar el panel

Abrir `http://10.8.0.1:8080`. Debe decir **"Robot en línea"** y las dos tarjetas en *Conectado*.

### 3. Entrar a la NUC

```bash
ssh USUARIO@10.8.0.2
```

### 4. Arrancar el robot

Primero la lista de siempre, **hecha por quien está junto al robot**: brazo en GUARDADO, reiniciar la NXP,
encender la placa de ruedas con el robot quieto, LiDAR y cámara conectados.

Lo más seguro para la primera vez es arrancar **en la NUC, desde su escritorio** (así RViz abre ahí), igual que
siempre. Si lo arrancas por SSH, RViz da error porque no hay pantalla, pero lo demás funciona:

```bash
cd ~/MOMA_FILI && ./start.sh arm_port:=/dev/serial/by-id/... wheel_port:=/dev/serial/by-id/... camera_device:=/dev/video0 map_name:=mapa_laboratorio
```

### 5. Encender Foxglove (en otra conexión SSH)

```bash
ssh USUARIO@10.8.0.2
```

```bash
cd ~/MOMA_FILI && ./remoto/remoto.sh
```

En el panel, la tarjeta de la NUC debe marcar **Foxglove ✓** y el aviso: *"Listo para control remoto"*.

### 6. Ver y mover el robot

En Lichtblick: **Open connection → Foxglove WebSocket → `ws://10.8.0.2:8765`**.

1. Agregar un panel **3D**, con *Fixed frame* = `map`. Debe verse el mapa, el LiDAR y el robot.
2. Agregar un panel **Image** con la cámara.
3. **Ubicar el robot:** en el panel 3D, herramienta de publicar → *Pose estimate* (tópico `/initialpose`) → clic y
   arrastrar donde está el robot. Revisar que el LiDAR coincida con las paredes del mapa.
4. **Primera meta, cerca (≈ 1 m) y despejada:** herramienta *Pose* (tópico `/goal_pose`) → clic y arrastrar.
   El robot debe ir solo.
5. Brazo y gripper, por SSH (en otra terminal):

   ```bash
   cd ~/MOMA_FILI && ./cobot.sh estado
   ```

   Después: `./demo.sh lista`, `./vision.sh` o `./ruta.sh` como siempre.

### 7. Interfaz web (cuando lo anterior ya funcione)

Primero **en el laboratorio, con el robot a la vista**, y después desde fuera. En otra conexión SSH:

```bash
cd ~/MOMA_FILI && ./web.sh
```

Abrir `http://10.8.0.1:8080` → **Abrir control del robot** (o directo `http://10.8.0.2:8090`). Orden sugerido:

1. Revisar arriba a la izquierda "Listo", el mapa con el robot en verde y "Sistema" todo en verde.
2. **STOP** sin nada en marcha: el brazo debe quedar "Bloqueado" → **Desbloquear brazo** → "Listo".
3. Marcar "Hay alguien junto al robot con el paro" → **Gripper: Abrir / Cerrar**.
4. Brazo a **guardado** (ya está ahí: no debe moverse) y luego a otra pose cercana.
5. Clic en el mapa a ≈ 1 m del robot → confirmar → que vaya. Probar **STOP** a medio camino.
6. **Guardar posición actual** como `recoger`, `dejar` e `inicio` → la Rutina completa queda lista.

### 8. Al terminar

Ctrl+C en `start.sh`, `web.sh` y `remoto.sh`. WireGuard se queda activo (arranca solo al prender la NUC): el panel
seguirá marcando la NUC en línea mientras esté encendida.

---

## D. Si algo falla

| Síntoma | Qué hacer |
|---|---|
| En la NUC, `sudo wg show` **no** muestra *latest handshake* | El WiFi del Tec bloquea UDP 443. Probar la NUC con el hotspot del celular: si así sí conecta, es la red del Tec → pasar a Tailscale o pedir a TI que abra UDP 443 de salida |
| Panel no abre en la laptop | `sudo wg show` en la laptop; `sudo systemctl restart wg-quick@wg0` |
| Panel dice "Robot en línea" pero `ssh` no entra | `sudo systemctl status ssh` en la NUC; revisar el usuario (`whoami`) |
| Foxglove ✗ en el panel | `./remoto/remoto.sh` no está corriendo o falta `ros-jazzy-foxglove-bridge` |
| Lichtblick conecta pero no hay topics | `./start.sh` no está corriendo, o se arrancó sin el `red.sh` nuevo (los dos deben tener el código actualizado) |
| `ros2 topic list` vacío en una terminal de la NUC | Falta `source ~/MOMA_FILI/red.sh` en esa terminal |
| Otra PC del equipo ya no ve los topics del robot por WiFi | Es lo esperado con `red.sh` (ROS solo dentro de la NUC). Para verlo de otra PC: por el túnel con Lichtblick |
| El robot no se mueve con `/goal_pose` | Falta ubicar el robot (`/initialpose`) o AMCL no se ha ubicado; revisar en el log de `start.sh` |
| Algo raro con el brazo | **Paro físico**, después `./cobot.sh recover` |
