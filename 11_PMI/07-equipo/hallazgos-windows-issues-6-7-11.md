# Hallazgos en Windows — issues #6, #7 y #11 (2026-12-01)

Búsqueda de solo lectura en Downloads, Desktop, Documents, OneDrive, Pictures, Videos, Proyectos, workspaceS32DS y C:\NXP.

## Lo más importante
- **No hay ninguna foto real del robot en la PC.** Solo capturas de pantalla y 8 grabaciones de pantalla. Las fotos están en el celular o en WhatsApp. (#11)
- **El firmware de ruedas sí está**, pero sigue con valores provisionales (r=0.0747, lx=0.25, ly=0.28, 4096 ticks). Ver #7.

## #11 — Evidencias visuales
Grabaciones de pantalla (no son video del robot físico; sirven como evidencia de software/simulación). `C:\Users\rodri\Videos\Screen Recordings\`:

| Fecha | Archivo | MB |
|---|---|---|
| 2026-09-02 | Screen Recording 2026-09-02 125238.mp4 | 5.6 |
| 2026-09-02 | Screen Recording 2026-09-02 130148.mp4 | 21.6 |
| 2026-09-05 | Screen Recording 2026-09-05 121648.mp4 | 25.2 |
| 2026-09-25 | Screen Recording 2026-09-25 192000.mp4 | 13.3 |
| 2026-10-07 | Screen Recording 2026-10-07 233855.mp4 | 4.4 |
| 2026-10-14 | Screen Recording 2026-10-14 184408.mp4 | 6.2 |
| 2026-10-14 | Screen Recording 2026-10-14 184746.mp4 | 6.9 |
| 2026-11-20 | Screen Recording 2026-11-20 171238.mp4 | 20.5 |

Capturas de pantalla: `C:\Users\rodri\Pictures\Screenshots\` (muchas). Días con más actividad: 2026-10-15, 10-19, 11-21, 11-23, 11-26. Hay que abrirlas para saber cuáles sirven (Nav2, telemetría, Foxglove).

## #7 — Firmware de ruedas
| Ubicación | Fecha | Notas |
|---|---|---|
| `C:\Users\rodri\Motores_AMR\src\amr_config.h` | 2026-11-16 | Proyecto S32DS en la PC. r=0.0747, lx=0.25, ly=0.28, 4096 ticks |
| `C:\Users\rodri\workspaceS32DS.3.6.5\` | — | Workspace de S32DS (no se abrió) |
| repo equipo: `08-software/control/firmware-frdm-s32k344/core/amr_config.h` | 2026-11-21 | **Más reciente.** Incluye IMU MPU-6050. Hash distinto a las otras copias |
| repo equipo: `paquete-amr-linux/firmware/` y `paquete-motores-equipo/firmware/` | 2026-11-16/17 | Idénticas entre sí |

- Ninguna versión tiene aún el radio real (0.0845), lx=0.2576 ni ly=0.1993. La escala se corrige solo en el bridge de Linux.
- No hay ningún `imu.c` fuera del repo del equipo.
- No hay datos crudos de calibración (CSV, bags, `calibracion_gui`) en la PC. Hay que pedirlos a quien los hizo o repetir la prueba.
- No hay esquemas eléctricos (.kicad_sch, .fzz, .drawio). Hay que dibujarlo.
- `Downloads` tiene `lm2596-dc-dc-step-down-buck-converter-module...zip` (2026-11-24). Es un convertidor DC-DC; confirmar si es el que alimenta algo del robot (límites de alimentación).

## #6 — CAD e impresión
CAD en `C:\Users\rodri\Documents\CAD_y_Diseno\solid\7° semestre\AMR\`:
- `Mecanum_wheel\Mecanum_wheels_v7\` — Cilindro_v7, bearing_mecanum_v7, balero_R4ZZ_v7, espaciador_balero_v7 (2026-10-06/19). No encontré un ensamble `.SLDASM` de V7 en esa carpeta.
- `Mecanum_wheel\Mecanum_wheel_V6\` — `Mecanum_wheel_V6.SLDASM` (2026-10-14) y `Mecanum_wheel_v7\Mecanum_wheel_V6.SLDASM` (2026-10-05).
- `Chasis\`, `Brazo_robotico_AMR\` (con un `Brazo4_1_fab.SLDDRW`, único plano), `Fixture_barrenos_MDF\`.
- No hay planos `.SLDDRW` de la rueda ni del chasis.

Perfil de impresión PETG encontrado (`Mecanum_wheel_V6\HSE 180 PETG H4 GENV qualityMecanum_wheel_IMPRESION_6h47m.gcode`, 2026-10-05):
- Impresora Creality K1 Max, boquilla 0.4 mm, capa 0.2 mm (inicial 0.35)
- Relleno 25 % adaptive cubic, 2 perímetros, 2 capas inferiores, 4 superiores, soportes activados
- Filamento PETG, **378 g**, **6 h 47 min** para esa placa
- Temperatura de boquilla en el archivo: 300 °C. Es raro para PETG (el rango del perfil es 220–270), así que confírmala con la impresora antes de citarla.
- Es de la fase V6 (octubre). Si las piezas finales V7 se imprimieron con otro perfil, hay que pedirlo. Los otros `.3mf` recientes son TPU, gripper, LiDAR e IMU.

## Pendientes que están en el celular
- Fotos del robot armado, la rueda V7, la electrónica, la IMU y la estación.
- Foto de la báscula y del vernier (cuando se mida).
- Video del 21/11 (ejecución física y paro) y pruebas de Nav2.
- Fotos o capturas de lo que mandó el equipo por WhatsApp.
- Cualquier foto de facturas o compras (varilla hexagonal, eje de rodillo, convertidor).

## Convención de nombres
`AAAA-MM-DD_TIPO_tema_vN.ext` con TIPO = FOTO, VID, CAD o SIM. Para cada archivo: fecha, quién lo tomó, qué muestra, versión, estado (medido/estimado/CAD/sim) y permiso.
