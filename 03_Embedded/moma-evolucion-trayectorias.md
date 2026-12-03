# Evolución del control del brazo: V1 a V3.1-NC

La versión SYNC4 descrita en filiberto-firmware-y-seguridad.md es histórica. El código actual del repositorio central (idéntico en origen) implementa trayectorias TRJ. No confundir los primeros prototipos no validados del 21/11 con las versiones posteriores reportadas en hardware.

| Etapa | Evidencia documental y estado |
|---|---|
| V1, 19/11 | SYNC4, guardado y sincronización de llegada; [LEEME](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V1_2026-11-19/LEEME.txt) |
| filiV3 / Tláloc V2.2, 23/11 | README reporta prueba SIM y REAL desde RViz, trayectoria continua, actualización C1 ~100 ms; [LEEME](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V3_2026-11-24/filiV3/LEEME.txt) |
| filiV4 / Tláloc V2.3, 24/11 | actualización C1 ~30–60 ms, trayectorias consecutivas; [LEEME](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V4_2026-11-24/filiV4/LEEME.txt) |
| V5, 25/11 | gripper integrado y simulador de firmware; 390 revisiones OK reportadas sin robot, no 390 pruebas físicas; [LEEME](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V5_2026-11-25/LEEME.txt) |
| V6, 27/11 | objetivos XYZ con orientación horizontal y cámara; cuatro puntos comprobados sin robot en esa etapa; [LEEME](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V6_2026-11-27/LEEME.txt) |
| V7, 29/11 | V3.1-NC: PTA17 NC a GND y recuperación física PTB20; README reporta arranque integrado; [LEEME](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V7_2026-11-29/LEEME.txt) |
| MOMA_FILI, 30/11 | versión integrada descrita en [README actual](../MOMA_FILI/README.md) |

## Implementación disponible
[main.c](../firmware/Tlaloc_Cobot/src/main.c) y [arm_bridge.py](../MOMA_FILI/nodes/arm_bridge.py) contienen contrato TRJ_BEGIN, TRJ_PT, TRJ_ARM, TRJ_START, TRJ_HB y TRJ_ABORT, interpolación Hermite y actualización de velocidad C1 con realimentación. El puente retemporiza si la velocidad/error predicho exceden límites y revisa la curva frente a la escena. El firmware define hasta 64 puntos, máximo 60 s, tramo mínimo 150 ms, período mínimo de C1 30 ms, heartbeat 1200 ms, límite de error de seguimiento 2.5°, 24°/s y 18°/s². Son parámetros del código, no medidas de desempeño. El README describe límite del puente 18°/s (tope 20) y error predicho objetivo 1.2°. 

PTA17 NC y PTB20 RECOVER son configuración documentada; el paro físico bloquea órdenes del gripper y conserva posición, el STOP por software no tiene el mismo alcance. No certificar seguridad funcional por inspección del código. Confirmar versión flasheada, configuración efectiva, trazas, ensayos y evaluación de riesgos. No se modificó el firmware.

[Proyecto S32DS y ELF](../firmware/README.md) · [Trazabilidad de origen](../09_Documentation/integracion-tecnica/README.md)
