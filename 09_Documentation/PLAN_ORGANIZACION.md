# Plan de organización — FiLi

Corte remoto: `b785f5a0821b18453203ffe507880313fb19461e`, 375 archivos. Rama de revisión: documentacion-ieee.

## Estrategia

- Conservar las rutas existentes de proyecto-reto y herramientas, el .gitignore y las estructuras de compilación; el tablero de avance usa nombres y patrones de evidencias.
- Organizar por índices y resúmenes temáticos en las diez carpetas. No duplicar ni mover archivos originales.
- El inventario CSV asigna cada archivo a un área principal y registra tamaño y hash de blob Git; los duplicados no vacíos se identifican por igualdad de blob. No implica eliminación ni traslado.
- Dividir temáticamente la síntesis transversal proyecto-reto/06-documentacion/datos-moma-articulo/README.md, conservar el original. No partir firmware, workspace, CSV, DXF ni ensambles.
- Mantener paquetes de distribución completos; confirmar fuente canónica y versión instalada antes de retirar duplicados.
- No expandir ZIP de CAD dentro del repositorio público. Conservar política de almacenamiento y revisar permisos.

## Separación documental

| Área | Contenido |
|---|---|
| [01_Mechanical](../01_Mechanical/) | Diseño mecánico, CAD y manufactura |
| [02_Electronics](../02_Electronics/) | Instrumentación, electrónica y BOM |
| [03_Embedded](../03_Embedded/) | Firmware y control embebido |
| [04_ROS2](../04_ROS2/) | ROS 2, navegación y manipulación |
| [05_Industrial_Control](../05_Industrial_Control/) | Automatización industrial |
| [06_Communications](../06_Communications/) | Interfaces y comunicaciones |
| [07_Perception](../07_Perception/) | Percepción y procesamiento de información |
| [08_Experimental_Data](../08_Experimental_Data/) | Simulaciones, ensayos y datos originales |
| [09_Documentation](../09_Documentation/) | Arquitectura, manuales y trazabilidad |
| [10_Evidence](../10_Evidence/) | Fotografías, renders y evidencias |

## Revisiones antes de publicación

- Confirmar diámetro de rueda (169 mm reportados frente a 149.38 mm de V6), versión física, cálculo de 482 N y alcance FEA. El reparto uniforme de 35 kg da 85.8 N por rueda; recuperar el cálculo completo de momentos y factores de carga.
- Confirmar ticks/vuelta, calibración odométrica y parámetros efectivos, firmware instalado y workspace de NUC.
- Incorporar programas industriales y resultados de percepción, MQTT y ciclo completo cuando estén disponibles.
- Revisar permisos de publicación, licencia y confidencialidad. No incluir credenciales, datos personales o material del socio no autorizado.
- Mantener un único main.tex IEEE Journal de máximo 15 páginas; enlazar anexos y datos por commit/release.

## Alcance

Inventario remoto, índices temáticos y síntesis de documentación técnica revisada previamente. No es una auditoría funcional línea por línea, ni certificación de seguridad, ni validación de SolidWorks o firmware. Los resúmenes son borradores para revisión del equipo.

No ejecutar herramientas de actualización del tablero antes de revisar sus patrones de evidencia.

> Actualización posterior: la gestión original se redistribuyó en las áreas técnicas y `11_PMI/`. Consultar el [registro de reorganización](reorganizacion-pmi.md). Las referencias anteriores describen el corte histórico de este documento.
