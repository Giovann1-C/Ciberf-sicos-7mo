# MoMA — Celda de manufactura inteligente

Concentración en Sistemas Ciberfísicos · MR3005C.601 · Tec de Monterrey Guadalajara · Ago–Dic 2026

Proyecto académico de manipulación móvil autónoma: base mecanum, brazo de 4 GDL, herramienta intercambiable, Intel NUC con ROS 2 Jazzy, Nav2 y MoveIt 2, y control embebido mediante dos FRDM-A-S32K344. El ciclo objetivo comprende recolección, transporte, inspección dimensional mediante UR3/Cognex y clasificación mediante Kinova sobre riel, con coordinación mediante MQTT/FactoryTalk Optix implementada en el workspace de la NUC, e interfaces con PLC Allen-Bradley y los robots externos reportadas por el equipo. La alimentación directa de CNC Haas corresponde al alcance original y a una posible ampliación; no se presenta como implementada. El ciclo completo requiere validación.

## Software del robot

| Carpeta | Qué es |
|---|---|
| [MOMA_FILI](MOMA_FILI/) | **Versión publicada del software**: workspace de ROS 2 Jazzy que corre en la NUC (brazo con MoveIt 2, ruedas mecanum + Nav2, mapa y AMCL, visión YOLO y rutina completa). Arranque y uso en su [README](MOMA_FILI/README.md) |
| [MOMA_FILI/web.sh](MOMA_FILI/README.md#interfaz-web-websh) | Interfaz web para controlar el robot desde el navegador (mapa, estaciones, misiones, brazo, gripper y STOP) |
| [Xbox](MOMA_FILI/src/moma_xbox/README.md) | Teleoperación de la base y el brazo |
| [MQTT/Optix](MOMA_FILI/tools/optix_rutina.py) | Inicio, detención, estado y entrega de pieza |
| [MOMA_FILI/remoto](MOMA_FILI/remoto/) | Acceso desde fuera del laboratorio por WireGuard, panel de estado y [guía de la primera prueba](MOMA_FILI/remoto/GUIA-PRIMERA-PRUEBA.md) |
| [firmware](firmware/) | Firmware de ambas NXP: [Tláloc superior (brazo)](firmware/Tlaloc_Cobot/) y [Tláloc inferior (AMR)](firmware/Motores_AMR_IMU/); fuentes de aplicación y configuración |

## Acceso directo a archivos del equipo

- [CAD, modelos y planos](01_Mechanical/CAD/README.md)
- [Mapa del laboratorio](04_ROS2/Mapas/README.md)
- [Videos de funcionamiento](10_Evidence/Videos_Funcionamiento/README.md)
- [Trazabilidad de la organización de archivos](09_Documentation/organizacion-activos.md)

## Documentación complementaria del artículo IEEE

IEEE Journal, máximo 15 páginas. Los documentos siguientes indexan archivos existentes y sintetizan datos para revisión por los responsables; no sustituyen las fuentes originales.

| Carpeta | Contenido | Resumen |
|---|---|---|
| [01_Mechanical](01_Mechanical/) | Diseño mecánico, CAD y manufactura | [IEEE](01_Mechanical/RESUMEN_IEEE.md) |
| [02_Electronics](02_Electronics/) | Instrumentación, electrónica y BOM | [IEEE](02_Electronics/RESUMEN_IEEE.md) |
| [03_Embedded](03_Embedded/) | Firmware y control embebido | [IEEE](03_Embedded/RESUMEN_IEEE.md) |
| [04_ROS2](04_ROS2/) | ROS 2, navegación y manipulación | [IEEE](04_ROS2/RESUMEN_IEEE.md) |
| [05_Industrial_Control](05_Industrial_Control/) | Automatización industrial | [IEEE](05_Industrial_Control/RESUMEN_IEEE.md) |
| [06_Communications](06_Communications/) | Interfaces y comunicaciones | [IEEE](06_Communications/RESUMEN_IEEE.md) |
| [07_Perception](07_Perception/) | Percepción y procesamiento de información | [IEEE](07_Perception/RESUMEN_IEEE.md) |
| [08_Experimental_Data](08_Experimental_Data/) | Simulaciones, ensayos y datos originales | [IEEE](08_Experimental_Data/RESUMEN_IEEE.md) |
| [09_Documentation](09_Documentation/) | Arquitectura, manuales y trazabilidad | [IEEE](09_Documentation/RESUMEN_IEEE.md) |
| [10_Evidence](10_Evidence/) | Fotografías, renders y evidencias | [IEEE](10_Evidence/RESUMEN_IEEE.md) |
| [11_PMI](11_PMI/) | Gestión del proyecto, planificación y trazabilidad histórica | [Índice](11_PMI/README.md) |

[Plan de organización](09_Documentation/PLAN_ORGANIZACION.md) · [Inventario](09_Documentation/inventario-repositorio.csv) · [Datos técnicos del 30/11](09_Documentation/datos-moma-articulo/README.md)


## Gestión de proyecto (PMI)

La planificación académica original, compras, presupuesto, riesgos, órdenes de fabricación, hojas viajeras y tablero se conservan en [11_PMI](11_PMI/README.md). El plan original se conserva como línea base; el cierre documental reconcilia el alcance real, los registros de costos, las órdenes y la aceptación técnica sin alterar los originales. El material técnico se distribuyó por subsistema. [Mapa de migración](09_Documentation/migracion-pmi-rutas.json).

## Colaboración

Usar ramas y pull requests, con nombres técnicos y evidencia verificable. Conservar código operativo y paquetes completos. No publicar credenciales, datos personales ni material sin permiso; respetar `.gitignore` y la política acordada de archivos pesados. Los Issues de GitHub registran entregables pendientes.

## Entrega y trazabilidad — 5 de diciembre de 2026

- [Cierre documental PMI](11_PMI/08-cierre/README.md): alcance, entregables, registros, riesgos y aceptación.
- [Revisión técnica de los tres respaldos](09_Documentation/actualizacion-respaldos-2026-12-05.md): cambios respecto al software publicado.
- [Contrato de interfaces](06_Communications/contrato-interfaces-moma.md): UART, CAN, IMU y MQTT.

El equipo reporta una demostración integrada; el repositorio distingue el código disponible, el respaldo recibido y la validación documentada. Los ZIP completos no se duplican en el repositorio público; se incorporaron los 22 fuentes originales de las dos NXP, la configuración de proyecto AMR y el software seleccionado de la NUC. Los binarios históricos no corresponden necesariamente a la revisión actual. No se declara una aceptación formal sin registro.

## Enlaces seriales independientes

| Tarjeta | Ubicación | UART con NUC | Protocolo |
|---|---|---:|---|
| Tláloc del brazo | Superior | 115200 | Cadenas de texto (TRJ, STATUS, gripper) |
| Tláloc de ruedas | Inferior | 230400 | Tramas binarias AA 55 (CMD, STATE, IMU) |
