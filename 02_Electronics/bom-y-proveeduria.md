# BOM y antecedentes de instrumentación

El [catálogo ERP original](../11_PMI/02-proveeduria/catalogo-materiales.csv) contiene 27 registros (incluye materiales mecánicos, sensores, potencia e interfaces) con códigos, proveedores, costo, estado y lead time. Se conserva como fuente administrativa única para evitar divergencias. Sus entradas pueden corresponder a alternativas canceladas, recibidas o aún pendientes; no constituyen el BOM as-built.

El registro CC-004 del [plan de dirección](../11_PMI/01-planeacion/pmi-plan-direccion-proyecto.md) documenta el cambio de la plataforma clase Jetson a Intel NUC7i3BNK (i3-7100U, 8 GB, Ubuntu 24.04) y ROS 2 Jazzy. El catálogo incluye S32K312 y FRDM-S32K344: la arquitectura final documenta dos FRDM-A-S32K344 independientes. El módulo I/O Ethernet para Haas quedó fuera de alcance en CC-001. No asumir que todos los componentes del catálogo se montaron.

- [Fichas de componentes adquiridos](../11_PMI/02-proveeduria/fichas/)
- [Datos técnicos del prototipo](../09_Documentation/datos-moma-articulo/README.md)
- [Firmware y cableado de brazo](../firmware/README.md)
- [Resumen IEEE](RESUMEN_IEEE.md)

Pendiente: conciliar el BOM de compra con inventario físico, fichas y versiones, excluyendo alternativas históricas. No copiar costos a la lista técnica como mediciones.
