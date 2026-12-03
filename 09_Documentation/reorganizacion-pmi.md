# Reorganización técnica y PMI — 3/12/2026

Se redistribuyeron 361 archivos del árbol anterior: 50 de gestión en 11_PMI, 311 en las áreas técnicas. [Manifiesto exacto de rutas originales, destinos y hashes](migracion-pmi-rutas.json). Los inventarios previos son instantáneas históricas de sus commits y no se sustituyen.

Los paquetes de firmware de ruedas, workspaces y paquetes de distribución se mueven completos, conservando estructura interna; MOMA_FILI y firmware operativo se mantienen en sus rutas originales. No se eliminaron archivos de origen sin destino. Los binarios CAD, ensayos CSV, presentaciones, hojas viajeras y evidencias se preservan. El plan PMI se mantiene íntegro para conservar acta, WBS, costos, control de cambios y contexto; se extraen sus apartados técnicos como propuestas históricas.

No se ejecutaron ni validaron físicamente los programas. Los enlaces relativos de documentos se adaptan a las nuevas ubicaciones; las rutas históricas, citas a commits y referencias internas de binarios pueden requerir revisión. El tablero PMI es histórico y no debe actualizarse por coincidencias de nombres sin verificación. El alcance final y materiales reales se mantienen en las fuentes técnicas actuales.


Se adaptaron las rutas de los scripts administrativos ERP y avance. La escritura automática del tablero (`--aplicar`) se suspendió por tratarse de una planificación histórica incompleta; no se ejecutaron los scripts.
