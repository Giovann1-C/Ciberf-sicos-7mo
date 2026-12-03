# Complemento IEEE — actualización del 3/12/2026

Para el siguiente manuscrito, distinguir la fase inicial de control coordinado SYNC4 de la implementación posterior TRJ continua. La arquitectura actual dispone de workspace MOMA_FILI, firmware S32DS V3.1-NC con código y ELF, modelo visual y mapa, ya incorporados al repositorio central. El puente retemporiza la trayectoria y comprueba la curva frente a la escena antes de enviar referencias; la NXP interpola mediante Hermite y actualiza velocidad por CAN con realimentación. La herramienta integra PWM/ADC y lógica de umbral con histéresis. El equipo reporta pruebas reales de trayectorias continuas desde RViz el 23/11. No confundir controles configurados con métricas verificadas.

El AMR integra Nav2/MPPI, EKF, SLAM/AMCL y navegación sobre mapa guardado; el detector YOLO11n localiza un cilindro de diámetro conocido utilizando cámara calibrada y ancho aparente. Una rutina local enlaza estaciones con recogida y depósito. La coordinación industrial por MQTT y la clasificación UR3/Cognex/Kinova siguen requiriendo evidencia aparte. No afirmar éxito repetido de ciclo integrado por la sola presencia del código.

Materiales físicos confirmados: cubiertas y rodillos PETG, ejes de rodillos aluminio, flechas de rueda varilla hexagonal de aluminio. Las hipótesis TPU/acero permanecen históricas.

Usar [evolución del control](../03_Embedded/osmar-evolucion-trayectorias.md), [ROS 2](../04_ROS2/osmar-integracion-moma-fili.md), [percepción](../07_Perception/osmar-percepcion-agarre.md) y [evidencia](../08_Experimental_Data/osmar-evidencias-validacion.md). [Inventario y procedencia](aportaciones-osmar/README.md). Mantener IEEE Journal, único main.tex y máximo 15 páginas. No se alteró el manuscrito en esta rama.
