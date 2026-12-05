# Consolidación de aportaciones del equipo — MoMA

[Inicio de MoMA](../../README.md) · [Área de documentación](../README.md) · [Referencia relacionada](../actualizacion-respaldos-2026-12-05.md)

> **Contexto de la revisión del 5/12/2026:** Índice de integración técnica; utilizar las versiones de entrega y el resumen de actualización como referencia para distinguir los archivos finales de sus antecedentes.


Origen: [Sistemas-Ciber-Fisicos](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos) (solo lectura), commit [87675ce](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/commit/87675cee9bb48816a8187f00e9e6896e8ef9e8df). Destino comparado: 3edc28e71e745a9e2a5e55167ad3532c2d468ea3. Se mantiene la procedencia del equipo, no se atribuye autoría nueva a los archivos recuperados.

## Inventario
1044 archivos de origen; 691 en destino al corte. 818 rutas de origen tienen un blob idéntico en destino y 226 no tienen coincidencia de contenido. Son recuentos por ruta, no por versión única. [Inventario de todas las rutas](inventario-comparativo.csv).

El destino ya contiene MOMA_FILI y firmware/Tlaloc_Cobot, con los archivos centrales idénticos (puente, modelos, configuración, modelo ONNX, mapa y ELF). Los lanzadores del destino incluyen red.sh; no se sustituyen con versiones anteriores. Las herramientas administrativas, documentación CNC y propuestas de materiales pueden diferir; no se sobreescriben ni se revierten las correcciones PETG/aluminio.

## Copias históricas seleccionadas (9)
Se preserva el texto original de código propio seleccionado con la ruta de origen bajo historico/. No es un workspace compilable ni firmware para flashear. No activar estas versiones. Mantener dependencias y SDK en sus fuentes; no redistribuir librerías de terceros, CAD del fabricante o artefactos innecesarios. Revisar titularidad y permisos antes de publicación formal: no se identificó LICENSE en el árbol fuente. No se copian LEEME históricos literalmente porque incluyen rutas locales/identificadores de equipos. No se realizó auditoría exhaustiva de secretos ni prueba de ejecución.

| Fuente | Copia histórica |
|---|---|
| [versiones/V1_2026-11-19/firmware/main.c](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V1_2026-11-19/firmware/main.c) | [Archivo](historico/versiones/V1_2026-11-19/firmware/main.c) |
| [versiones/V1_2026-11-19/nuc/moma_moveit_bridge.py](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V1_2026-11-19/nuc/moma_moveit_bridge.py) | [Archivo](historico/versiones/V1_2026-11-19/nuc/moma_moveit_bridge.py) |
| [versiones/V3_2026-11-24/filiV3/firmware/main_Tlaloc_V2.2.c](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V3_2026-11-24/filiV3/firmware/main_Tlaloc_V2.2.c) | [Archivo](historico/versiones/V3_2026-11-24/filiV3/firmware/main_Tlaloc_V2.2.c) |
| [versiones/V3_2026-11-24/filiV3/nodos/moma_moveit_bridge_V3.py](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V3_2026-11-24/filiV3/nodos/moma_moveit_bridge_V3.py) | [Archivo](historico/versiones/V3_2026-11-24/filiV3/nodos/moma_moveit_bridge_V3.py) |
| [versiones/V4_2026-11-24/filiV4/firmware/main_Tlaloc_V2.3.c](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V4_2026-11-24/filiV4/firmware/main_Tlaloc_V2.3.c) | [Archivo](historico/versiones/V4_2026-11-24/filiV4/firmware/main_Tlaloc_V2.3.c) |
| [versiones/V4_2026-11-24/filiV4/nodos/moma_moveit_bridge_V4.py](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V4_2026-11-24/filiV4/nodos/moma_moveit_bridge_V4.py) | [Archivo](historico/versiones/V4_2026-11-24/filiV4/nodos/moma_moveit_bridge_V4.py) |
| [versiones/V5_2026-11-25/Tlaloc_Cobot/src/main.c](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V5_2026-11-25/Tlaloc_Cobot/src/main.c) | [Archivo](historico/versiones/V5_2026-11-25/Tlaloc_Cobot/src/main.c) |
| [versiones/V5_2026-11-25/filiV5/nodos/moma_moveit_bridge_V5.py](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V5_2026-11-25/filiV5/nodos/moma_moveit_bridge_V5.py) | [Archivo](historico/versiones/V5_2026-11-25/filiV5/nodos/moma_moveit_bridge_V5.py) |
| [versiones/V5_2026-11-25/pruebas_firmware/sim.c](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos/blob/87675cee9bb48816a8187f00e9e6896e8ef9e8df/versiones/V5_2026-11-25/pruebas_firmware/sim.c) | [Archivo](historico/versiones/V5_2026-11-25/pruebas_firmware/sim.c) |



## Documentación actual
- [Evolución de control y trazabilidad](../../03_Embedded/moma-evolucion-trayectorias.md)
- [Workspace y navegación](../../04_ROS2/moma-integracion-moma-fili.md)
- [Percepción y agarre](../../07_Perception/moma-percepcion-agarre.md)
- [Resultados y límites de validación](../../08_Experimental_Data/moma-evidencias-validacion.md)
- [Síntesis para IEEE](../moma-complemento-ieee.md)

No se declara que todo el repositorio haya sido revisado línea por línea: se inventariaron todas las rutas y se inspeccionaron los README y archivos centrales seleccionados. Mantener abiertas las tareas de verificación de firmware instalado, reproducción y ensayos.

## Actualización posterior: organización de activos

El inventario comparativo CSV registra las rutas en el commit de partida, no la ubicación actual de todos los archivos. Consultar [organización de CAD, mapas y videos](../organizacion-activos.md) para las nuevas ubicaciones. Se recuperaron la vista PNG del mapa y el modelo de referencia GIM8108; se movieron dos ZIP CAD ya existentes y seis videos desde la raíz, sin cambiar sus bytes.

> Actualización posterior: la gestión original se redistribuyó en las áreas técnicas y `11_PMI/`. Consultar el [registro de reorganización](../reorganizacion-pmi.md). Las referencias anteriores describen el corte histórico de este documento.
