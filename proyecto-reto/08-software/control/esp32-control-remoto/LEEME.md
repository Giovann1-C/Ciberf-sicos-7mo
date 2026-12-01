# Mando Xbox para mover el AMR y mapear (ESP32)

```
Mando Xbox ──BT──> ESP32 ──USB──> NUC ──(nodo esp32_teleop.py)──> /cmd_vel ──> amr_bridge ──> NXP
```

**No se modifica nada existente:** ni el firmware de la NXP, ni su cableado ni su puerto
(LPUART6/13), ni `amr_bridge`, ni los yaml, ni los launch. El ESP32 solo reemplaza al teleop que
tendrías con un joystick. Como la NUC sigue siendo la única que habla con la NXP, la odometría,
el LiDAR, SLAM y Nav2 funcionan igual, que es lo que necesitas para mapear.

Lo único nuevo: un ESP32 conectado por USB a la NUC y un script suelto (`esp32_teleop.py`).

## Instalar el ESP32

1. Arduino IDE → Preferencias → "URLs adicionales de gestor de tarjetas":
   `https://raw.githubusercontent.com/ricardoquesada/esp32-arduino-lib-builder/master/bluepad32_files/package_esp32_bluepad32_index.json`
2. Gestor de tarjetas → instalar **esp32_bluepad32**.
3. Placa **DOIT ESP32 DEVKIT V1** (ESP32 clásico; S3/C3/S2 no sirven para Xbox clásico).
4. Subir `amr_control_remoto/amr_control_remoto.ino`.

**Si sale `Bluepad32.h: No such file or directory`** (visto 2026-11-21): Bluepad32 NO es una librería
que se agregue al core normal, es un core aparte. Solo estaba el core `esp32` de Espressif. Hay que
(a) instalar `esp32_bluepad32` desde el Gestor de tarjetas (paso 2) y (b) elegir la placa dentro del
grupo **esp32_bluepad32** del menú de placas (no la del grupo "esp32"). Ambos cores conviven sin problema.

## Mando Xbox

Xbox One S / Series con firmware reciente y Xbox Elite 2 funcionan por Bluetooth LE.
Emparejar: mantén el botón pequeño de sync (arriba, junto al USB-C) hasta que el logo parpadee rápido.
Si no empareja, descomenta una vez `BP32.forgetBluetoothKeys()`, sube, y vuelve a comentarla.

| Mando | Acción |
|---|---|
| Stick izq. ↑/↓ | vx adelante/atrás |
| Stick izq. ←/→ | vy lateral (mecanum) |
| Stick der. ←/→ | giro |
| **LB** mantenido | hombre muerto: suelto = el robot se detiene |
| RB mantenido | turbo ×1.6 |
| B | paro inmediato |

Límites: 0.25 m/s, 0.25 m/s, 0.60 rad/s (turbo 0.40 / 0.96). Quedan por debajo del tope del
puente (0.5 / 0.5 / 1.0). Si un eje sale invertido, cambia el signo `SIGN_VX/VY/WZ` en el .ino.

## En la NUC

Conecta el ESP32 por USB a la NUC (aparece como `/dev/ttyUSB0` o `/dev/ttyACM0`; si hace falta
`sudo usermod -aG dialout $USER`). Con ROS 2 sourced y el robot ya arrancado:

```bash
python3 esp32_teleop.py --port /dev/ttyUSB0
```

Para mapear: lanza tu SLAM como siempre, corre el nodo y maneja con el mando.
Sin armar (LB suelto), el nodo no publica nada: no estorba a Nav2 cuando navegues solo.
Para guardar el mapa usa tu flujo habitual (`nav2_map_server map_saver_cli`, etc.).

## Seguridad (varias capas)

1. LB como hombre muerto y B como paro, en el ESP32.
2. Ceros si el mando se desconecta o deja de mandar (300 ms).
3. El nodo calla y manda ceros si el ESP32 deja de hablar; recorta a los límites del puente.
4. `cmd_timeout` 0.5 s del puente y watchdog 250 ms de la NXP.
5. El paro físico de la NXP (PTB14) sigue mandando sobre todo.

## Estado

Código **no compilado ni probado en hardware** (2026-11-21). Primera prueba: robot en el aire,
`ros2 topic echo /cmd_vel` mientras mantienes LB y mueves los sticks; luego ruedas en el piso.
