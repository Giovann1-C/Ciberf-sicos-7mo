# Complemento IEEE — actualización del 3/12/2026

Para el siguiente manuscrito, distinguir la fase inicial de control coordinado SYNC4 de la implementación posterior TRJ continua. La arquitectura actual dispone de workspace MOMA_FILI, firmware S32DS V3.1-NC con código y ELF, modelo visual y mapa, ya incorporados al repositorio central. El puente retemporiza la trayectoria y comprueba la curva frente a la escena antes de enviar referencias; la NXP interpola mediante Hermite y actualiza velocidad por CAN con realimentación. La herramienta integra PWM/ADC y lógica de umbral con histéresis. El equipo reporta pruebas reales de trayectorias continuas desde RViz el 23/11. No confundir controles configurados con métricas verificadas.

El AMR integra Nav2/MPPI, EKF, SLAM/AMCL y navegación sobre mapa guardado; el detector YOLO11n localiza un cilindro de diámetro conocido utilizando cámara calibrada y ancho aparente. Una rutina local enlaza estaciones con recogida y depósito. La coordinación industrial por MQTT y la clasificación UR3/Cognex/Kinova siguen requiriendo evidencia aparte. No afirmar éxito repetido de ciclo integrado por la sola presencia del código.

Materiales físicos confirmados: cubiertas y rodillos PETG, ejes de rodillos aluminio, flechas de rueda varilla hexagonal de aluminio. Las hipótesis TPU/acero permanecen históricas.

Usar [evolución del control](../03_Embedded/moma-evolucion-trayectorias.md), [ROS 2](../04_ROS2/moma-integracion-moma-fili.md), [percepción](../07_Perception/moma-percepcion-agarre.md) y [evidencia](../08_Experimental_Data/moma-evidencias-validacion.md). [Inventario y procedencia](integracion-tecnica/README.md). Mantener IEEE Journal, único main.tex y máximo 15 páginas. No se alteró el manuscrito en esta rama.


## Revisión posterior (5/12/2026)

Consultar [revisión de los tres respaldos finales](actualizacion-respaldos-2026-12-05.md): incluye cambios de teleoperación, MQTT/Optix, parámetros de agarre y firmware AMR/IMU y Tláloc. Los fuentes de las dos NXP y el software seleccionado de la NUC se incorporaron posteriormente. El enlace superior de brazo usa 115200 baudios y cadenas de texto; el inferior de AMR usa 230400 y tramas binarias. La incorporación no constituye validación experimental ni certifica el ELF histórico.
