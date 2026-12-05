# 03 — Control embebido

## Alcance del área

Tláloc V3.1-NC para brazo: CAN, TRJ, interpolación, realimentación, gripper y paro NC. El respaldo del AMR Motores_AMR_IMU contiene control de ruedas a 100 Hz, STATE a 50 Hz, watchdog de 250 ms, IMU a 100 Hz y lazos con prealimentación y PI. Los 19 fuentes de aplicación y la configuración S32DS del respaldo están en [firmware/Motores_AMR_IMU](../firmware/Motores_AMR_IMU/); RTD y compilados no se redistribuyen.

## Guía de archivos

| Documento | Acceso |
|---|---|
| Firmware de las dos NXP | [Abrir](../firmware/README.md) |
| Tláloc superior: brazo | [Fuentes](../firmware/Tlaloc_Cobot/src/) |
| Tláloc inferior: AMR | [Fuentes y Config Tools](../firmware/Motores_AMR_IMU/) |
| Evolución de trayectorias | [Abrir](moma-evolucion-trayectorias.md) |
| Firmware y seguridad del brazo | [Abrir](filiberto-firmware-y-seguridad.md) |
| Control AMR histórico | [Abrir](AMR/) |
| Revisión de respaldos | [Abrir](../09_Documentation/actualizacion-respaldos-2026-12-05.md) |
| Fuentes e inventario histórico | [Índice](INDICE_FUENTES.md) |
| Síntesis para el artículo | [IEEE](RESUMEN_IEEE.md) |

## Criterio de interpretación

Las protecciones son funciones implementadas en código; no certifican seguridad ni precisión.

[Inicio del repositorio](../README.md) · [Cierre documental del proyecto](../11_PMI/08-cierre/README.md)
