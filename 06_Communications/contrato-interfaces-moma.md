# Contrato de interfaces de FiLi

Corte: 5 de diciembre de 2026. Valores de código y configuración, no mediciones de latencia.

| Enlace | Interfaz | Configuración / formato |
|---|---|---|
| NUC ↔ Tláloc superior (brazo) | UART6 | 115200 nominal, cadenas de texto (strings), TRJ/STATUS/STOP/RECOVER y gripper |
| Tláloc brazo ↔ GIM8108 | CAN | Identificadores 1–4; realimentación y órdenes de velocidad |
| NUC ↔ Tláloc inferior (AMR) | UART6 | 230400 nominal, binario AA 55, CMD 14 B, STATE 40 B, IMU 34 B |
| Tláloc ruedas ↔ RoboClaw | LPUART4 y 11 | Packet Serial, 115200 nominal, direcciones 0x80 y 0x81 |
| Tláloc ruedas ↔ MPU-6500 | LPI2C1 | Muestreo configurado 100 Hz |
| ROS 2 ↔ Optix | MQTT | QoS 1, esquema JSON Timestamp/Records/TagName/Value |

## MQTT ([tools/optix_rutina.py](../MOMA_FILI/tools/optix_rutina.py))

| Tópico por defecto | Dirección | Datos |
|---|---|---|
| amr1/comando | Optix → FiLi | EmpezarRutina, DetenerRutina o Comando INICIAR/DETENER |
| amr1/rutina | FiLi → Optix | Rutina, Paso, Ciclos, Respuesta, PiezaEntregada |
| amr1/pieza_entregada | FiLi → Optix | PiezaEntregada=true tras el evento de entrega |
| amr1/estado | FiLi → Optix | Conectado; last will de desconexión |

El puente ignora órdenes de inicio retenidas y evita lanzar dos rutinas simultáneas. Estado aproximadamente cada 0.5 s. QoS 1 no implica ejecución exactamente una vez. Credenciales fuera del repositorio; no ejecutar el puente anterior y el nuevo simultáneamente. La configuración real del broker y el código externo no están en los ZIP.

## Control de versión

El comentario histórico de 115200 en amr_config.h no corresponde al valor actual de LPUART6: la configuración generada indica 232558 y el puente indica 230400 nominal. No alterar el código basándose en el comentario. Fuentes: [revisión de respaldos](../09_Documentation/actualizacion-respaldos-2026-12-05.md), [UART/CAN](fili-uart-can.md), [workspace](../MOMA_FILI/).

Los dos puertos son independientes; la placa de AMR inferior usa el doble de la velocidad nominal de la superior. Confirmación del equipo: 5/12/2026. Código: [Tláloc brazo](../firmware/Tlaloc_Cobot/src/), [Tláloc AMR](../firmware/Motores_AMR_IMU/src/), [wheel_bridge](../MOMA_FILI/src/moma_wheels/moma_wheels/wheel_bridge.py).

## Nota de integración final (6/12/2026)

El equipo describe en el manuscrito una topología de dos brokers Mosquitto (local en FiLi y principal compartido con Optix). La aplicación publicada se suscribe a `amr1/comando` (singular), y publica `amr1/pieza_entregada`, `amr1/rutina` y `amr1/estado`. La referencia de red a `amr1/comandos` (plural) corresponde a la descripción del puente; el archivo real de configuración del broker no está disponible aquí para verificar el mapeo. No cambiar los tópicos del código por inferencia. Usar [optix.env.ejemplo](../MOMA_FILI/optix.env.ejemplo) como plantilla sin credenciales.
