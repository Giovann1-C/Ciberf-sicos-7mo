# Firmware de FiLi — dos FRDM-A-S32K344

[Inicio](../README.md) · [Workspace NUC](../MOMA_FILI/README.md) · [Contrato de comunicaciones](../06_Communications/contrato-interfaces-moma.md)

El robot usa dos microcontroladores independientes. No intercambiar sus puertos, protocolos ni firmware.

| Tarjeta | Proyecto | Enlace NUC | Función |
|---|---|---|---|
| Superior (brazo) | [Tlaloc_Cobot](Tlaloc_Cobot/README.md) | 115200 baud, cadenas de texto | 4 GIM8108, gripper, CAN, TRJ, paro NC |
| Inferior (AMR) | [Motores_AMR_IMU](Motores_AMR_IMU/README.md) | 230400 baud, tramas binarias AA 55 | 4 ruedas, 2 RoboClaw, IMU y batería |

Los 3 fuentes del brazo y 19 del AMR se incorporaron sin cambios desde COBOT.zip y LLANTAS.zip. Se verificó el hash Git de cada archivo. El proyecto de ruedas también incluye .mex, .project, .cproject y archivos de reloj. Los ZIP contienen archivos duplicados y dependencias no redistribuidas aquí; conservarlos en almacenamiento autorizado.

## Brazo: conexiones y operación

| Señal | Pin | Nota |
|---|---|---|
| CAN0 | PTA6 / PTA7 | Transceptor habilitado con PTC20/PTC21 |
| UART6 | USB | 115200 |
| Paro de emergencia | PTA17 | NC a GND, abierto = paro |
| RECOVER | PTB20 | NA a GND, pull-up |
| Servo | PTB13 (eMIOS0 ch1) | Alimentación 5–6 V aparte, GND común |
| Sensor MF01 | PTD1 (ADC0 P0) | Realimentación de fuerza |

Para el brazo, importar Tlaloc_Cobot en S32 Design Studio y revisar la configuración/RTD instalada antes de compilar. La versión final reportada por el equipo es **Tláloc V3.1 – V8**, identificada como `Tlaloc_V3.1-V8_4grados.elf` en su documentación. Los tres fuentes de aplicación V8 están publicados. El binario V8 reportado no aparece en el árbol público ni en los respaldos disponibles para esta revisión; no se ha verificado su hash o compilación aquí. Respecto a la versión anterior, V8 aumenta el apriete adicional del gripper tras detectar la pieza de 22 a 44 µs (≈4°, con 11.1 µs/grado), porque con 22 µs una pieza de aluminio se deslizaba; se probó el 2 de diciembre de 2026. `Tlaloc_V3.1-NC.elf` se conserva como versión histórica.

Para el AMR, importar el proyecto Motores_AMR_IMU y regenerar las dependencias y configuración de NXP con RTD autorizado o utilizar el respaldo privado completo. No es una distribución autónoma compilable sin esas dependencias.

[Contrato de interfaces](../06_Communications/contrato-interfaces-moma.md) · [Revisión de respaldos](../09_Documentation/actualizacion-respaldos-2026-12-05.md) · [Historial](../09_Documentation/fili-trazabilidad-versiones.md)

## Archivos y trazabilidad

| Proyecto | Fuentes | Configuración |
|---|---|---|
| [Superior: Tlaloc_Cobot](Tlaloc_Cobot/README.md) | [3 fuentes](Tlaloc_Cobot/src/README.md) | Proyecto previo de S32DS; compatibilidad de compilación por verificar |
| [Inferior: Motores_AMR_IMU](Motores_AMR_IMU/README.md) | [19 fuentes](Motores_AMR_IMU/src/README.md) | .mex, .cproject, .project y configuración de reloj |

[Revisión publicada en PR #19](https://github.com/Giovann1-C/Ciberf-sicos-7mo/pull/19). El ELF NC histórico se conserva; no confundirlo con V8. No se ha incorporado un ELF V8 no verificado. Las dependencias RTD necesarias deben obtenerse por una vía autorizada.

## Desarrollo Ethernet separado

[Ethernet_Tlaloc](Ethernet_Tlaloc/README.md) conserva un proyecto adicional de laboratorio basado en GMAC y lwIP, incorporado en el PR #25. No es el firmware de ninguna de las dos tarjetas de la rutina final documentada. Consultar su configuración y licencias antes de reutilizarlo.
