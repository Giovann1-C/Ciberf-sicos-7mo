# Estado de entrega de FiLi — 6 de diciembre de 2026

[Inicio](../../../README.md) · [Matriz de aceptación](matriz-aceptacion.md) · [Inventario](inventario-configuracion.md)

Revisión documental de la rama main a partir de a660b9b. Se conservan las fuentes e históricos. La publicación de un archivo no acredita su compilación, validación física o aceptación formal.

## Material disponible

- [Workspace integrado](../../../MOMA_FILI/README.md): nueve paquetes ROS 2, scripts de misión, mapa, poses, estaciones y MQTT.
- [Firmware](../../../firmware/README.md): fuentes de las dos controladoras; proyecto Ethernet separado y ELF histórico NC.
- [Diseño y CAM](../../../01_Mechanical/Fabricacion/cam-brazo/README.md), [simulación](../../../01_Mechanical/Fabricacion/simulacion/solidworks/README.md), [percepción](../../../07_Perception/README.md) y [ensayos](../../../08_Experimental_Data/README.md).
- [Presentación final](../../../10_Evidence/Presentacion_Final/README.md), [video de demostración](https://youtu.be/Q15CuhS-AMk) y [README_AI público](../../../README_AI.md).

## Seguimiento de pendientes GitHub

| Issue | Avance acreditado por archivos | Pendiente para cierre |
|---|---|---|
| [#4](https://github.com/Giovann1-C/Ciberf-sicos-7mo/issues/4) | Fuentes V8, paro NC y recuperación documentados | ELF V8 exacto, dependencias autorizadas y compilación |
| [#5](https://github.com/Giovann1-C/Ciberf-sicos-7mo/issues/5) | Workspace integrado, nueve paquetes y configuración final | Reproducción desde instalación limpia y prueba de hardware supervisada |
| [#6](https://github.com/Giovann1-C/Ciberf-sicos-7mo/issues/6) | CAD, CAM, FEA y masa de diseño 37 kg | Pesaje físico, dimensiones y validación de carga |
| [#7](https://github.com/Giovann1-C/Ciberf-sicos-7mo/issues/7) | Configuraciones, sensores y batería nominal 24 V/6 Ah | Esquema final autorizado, calibraciones físicas y consumo |
| [#8](https://github.com/Giovann1-C/Ciberf-sicos-7mo/issues/8) | Puente MQTT y contrato de aplicación | Configuración de brokers, programas industriales y registros externos |
| [#9](https://github.com/Giovann1-C/Ciberf-sicos-7mo/issues/9) | Detector, calibración y métricas de validación | Dataset autorizado, prueba independiente y criterios Cognex |
| [#10](https://github.com/Giovann1-C/Ciberf-sicos-7mo/issues/10) | Ensayos de odometría, LiDAR, visión y brazo | Series de repetición, tiempos de ciclo y resultados externos |
| [#11](https://github.com/Giovann1-C/Ciberf-sicos-7mo/issues/11) | Presentación, CAD/FEA, 13 videos históricos y enlace final | Identificación de ensayos y permisos restantes |
| [#12](https://github.com/Giovann1-C/Ciberf-sicos-7mo/issues/12) | Fuentes, trazabilidad y guía IEEE | Manuscrito definitivo aprobado, conclusiones individuales, PDF real y versión de entrega |

Los issues permanecen abiertos mientras sus criterios de cierre no estén acreditados. No se sustituye el archivo de Overleaf por una revisión anterior ni se publica un PDF con fotografías pendientes. La demostración y su enlace no sustituyen una campaña experimental. No publicar secretos, binarios sin procedencia, datos internos ni dependencias sin permiso.
