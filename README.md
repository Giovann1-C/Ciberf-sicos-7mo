<div align="center">

# FiLi | MoMa — Mobile Manipulator

**Diseño e integración de un manipulador móvil autónomo para una celda de manufactura inteligente**

Concentración en Sistemas Ciberfísicos · MR3005C.601  
Tecnológico de Monterrey — Campus Guadalajara · Agosto–diciembre de 2026

**Equipo FiLi — Autores**

Diego Giovanni Castellanos García · Osmar Artemio González Alatorre  
Perla Cecilia Rentería Rodríguez · Samuel Sebastián Vázquez Gasca  
Rodrigo Herrera Baños

<img src="10_Evidence/CAD_y_FEA/moma_isometrica.png" alt="Vista isométrica del ensamble CAD de FiLi" width="720">

*Modelo CAD del manipulador móvil desarrollado por el equipo.*

**ROS 2 Jazzy · MoveIt 2 · Nav2 · NXP S32K344 · YOLO11n · MQTT**

**[▶ Ver video de funcionamiento de FiLi en YouTube](https://youtu.be/Q15CuhS-AMk)**

[Demostración y evidencias](10_Evidence/README.md) · [Software](MOMA_FILI/README.md) · [Firmware](firmware/README.md) · [Documentación IEEE](09_Documentation/README.md) · [Gestión PMI](11_PMI/README.md) · [README_AI](README_AI.md)

</div>

---

## 1. Resumen del proyecto

FiLi es un manipulador móvil (MoMa, *Mobile Manipulator*) desarrollado por el Equipo FiLi como prototipo académico que integra una plataforma omnidireccional con cuatro ruedas mecanum, un brazo robótico de cuatro grados de libertad, un gripper con detección de contacto y un sistema de percepción y navegación autónoma. Su propósito es suministrar una pieza cilíndrica entre estaciones de una celda de manufactura inteligente.

El procesamiento de alto nivel corre en una Intel NUC con Ubuntu 24.04 y ROS 2 Jazzy; dos tarjetas FRDM-A-S32K344 (Tláloc) independientes ejecutan el control embebido. El robot detecta la pieza, calcula un objetivo de agarre, planifica y ejecuta el movimiento del brazo, navega a la estación de depósito y comunica la entrega mediante MQTT a FactoryTalk Optix. El proceso industrial contempla además un PLC Allen-Bradley, un UR3 con perfilómetro Cognex y un Kinova sobre riel para inspección y clasificación.

La alimentación directa de CNC Haas motivó el reto inicial, pero quedó fuera del alcance experimental actual (CC-001). El equipo reporta la demostración del ciclo integrado de FiLi; los programas y registros de los equipos industriales externos no se encuentran íntegramente en este repositorio. Esta distinción se mantiene en toda la documentación.

### Guía para evaluación académica

| Qué se quiere revisar | Dónde comenzar |
|---|---|
| Funcionamiento del robot y evidencias | [Video demostrativo](https://youtu.be/Q15CuhS-AMk) · [Videos y vistas CAD](10_Evidence/README.md) · [Matriz de aceptación](11_PMI/08-cierre/matriz-aceptacion.md) |
| Arquitectura, control y código | [Workspace NUC](MOMA_FILI/README.md) · [Firmware de ambas NXP](firmware/README.md) |
| Diseño, fabricación y materiales | [Mecánica](01_Mechanical/README.md) · [CAD](01_Mechanical/CAD/README.md) |
| Resultados para el artículo | [Ensayos](08_Experimental_Data/README.md) · [Documentación IEEE](09_Documentation/README.md) |
| Dirección y cierre del proyecto | [11_PMI](11_PMI/README.md) · [Expediente de cierre](11_PMI/08-cierre/README.md) |

### Nomenclatura oficial

**FiLi** es el robot completo (brazo robótico + AMR); **MoMa** designa la categoría *Mobile Manipulator*; **Equipo FiLi** es la autoría colectiva del desarrollo. Los identificadores históricos de software y los nombres de archivos se conservan por compatibilidad y trazabilidad.

## 2. Arquitectura del sistema

```mermaid
flowchart TB
  OPT["FactoryTalk Optix / PLC Allen-Bradley"] <-->|MQTT QoS 1| MQTT["Puente MQTT: optix_rutina.py"]
  subgraph NUC["Intel NUC — Ubuntu 24.04 / ROS 2 Jazzy"]
    MQTT --> R["Gestión de misión: ruta.py"]
    R --> V["Percepción: YOLO11n + TF2"]
    R --> M["MoveIt 2 + IK horizontal"]
    R --> N["Nav2: NavFn + MPPI"]
    V --> M
    N --> W["wheel_bridge"]
    M --> A["arm_bridge: TRJ"]
    W --> E["EKF: odometría + IMU"]
    E --> N
    L["SLAM Toolbox / AMCL / mapa"] --> N
    H["RViz / Web / Xbox / teclado"]
    H -. operación supervisada .-> R
  end
  C["Logitech C270"] --> V
  D["RPLIDAR A1"] --> L
  A <-->|"UART 115200 · texto"| T1["Tláloc superior: brazo"]
  W <-->|"UART 230400 · binario"| T2["Tláloc inferior: AMR"]
  T1 <-->|CAN| G["4 GIM8108 con encoder"]
  T1 <-->|PWM / ADC| P["Gripper MG996 / MF01"]
  T2 <-->|Packet Serial| RC["2 RoboClaw · 4 motores mecanum"]
  T2 <-->|I2C| I["IMU"]
  OPT -. coordinación externa .-> EXT["UR3 + Cognex / Kinova + riel"]
```

*Diagrama funcional del software y hardware. Las interfaces externas se representan según el alcance del proyecto; sus programas y validación se documentan por separado.*

| Nivel | Función |
|---|---|
| Supervisión industrial | Intercambio de órdenes, estado y entrega con Optix; coordinación con el PLC y las estaciones externas. |
| Planificación y percepción | Navegación Nav2, localización AMCL, MoveIt 2, detector YOLO11n, transformación de coordenadas y rutina de misión. |
| Control del brazo | Ejecución continua de trayectorias TRJ, interpolación Hermite, lectura de encoders por CAN, gripper y paro. |
| Control del AMR | Cinemática mecanum, prealimentación + PI por rueda, encoders, telemetría e IMU. |

### Interfaces embebidas

| Tarjeta física | Enlace con NUC | Protocolo | Actuación |
|---|---:|---|---|
| **Superior — brazo** | 115200 baud | Strings: TRJ, STATUS, STOP, RECOVER, GRIP | 4 GIM8108 por CAN; servo y sensor |
| **Inferior — AMR** | 230400 baud | Tramas binarias AA 55: CMD, STATE, IMU | 2 RoboClaw por UART; 4 motores DC e IMU |

El enlace de la placa inferior trabaja al doble de la velocidad nominal de la superior; son puertos y firmwares independientes. El AMR se comunica con los RoboClaw a 115200 baud nominal. Ver [contrato de interfaces](06_Communications/contrato-interfaces-moma.md).

## 3. Diseño mecánico y hardware

<p align="center">
  <img src="10_Evidence/CAD_y_FEA/moma_lateral.png" alt="Vista lateral del ensamble CAD" width="46%">
  <img src="10_Evidence/CAD_y_FEA/moma_frente.png" alt="Vista frontal del ensamble CAD" width="46%">
</p>

| Subsistema | Configuración documentada |
|---|---|
| Base | Chasis soldado de tubular de acero cal. 18; dimensiones nominales del CAD: 600 × 400 mm. Envolvente de base 684 × 465 mm. |
| Ruedas | 4 mecanum de fabricación propia, cubiertas y rodillos PETG, ejes y flechas de aluminio. |
| Brazo | 4 articulaciones rotacionales, 4 GIM8108-48 con reductor, driver y encoder integrados; eslabones de aluminio 6061-T6 documentados. |
| Gripper | MG996/MG996R, dedos flexibles y sensor resistivo MF01; herramienta intercambiable. |
| Motores AMR | 4 CHP 42GP-775, 24 V, 2 RoboClaw 2×45 A. |
| Control | Intel NUC, 2 NXP FRDM-A-S32K344. |
| Percepción | RPLIDAR A1, Logitech C270, IMU identificada como MPU-6500 por firmware (confirmar placa física). |
| Energía | LiFePO4, 24 V / 6 Ah nominales. |

El diseño contempla 37 kg de masa total y 2–5 kg de carga objetivo; no son masa ni carga útil verificadas. Los valores de FEA corresponden a iteraciones históricas y no sustituyen una prueba física.

**Documentación:** [CAD y modelos](01_Mechanical/CAD/README.md) · [Fabricación y simulación](01_Mechanical/Fabricacion/) · [Electrónica y BOM](02_Electronics/README.md) · [Datos técnicos](09_Documentation/datos-moma-articulo/README.md).

## 4. Navegación y mapa del laboratorio

FiLi usa SLAM Toolbox para generar el mapa, AMCL para localizarse sobre él, un EKF para fusionar odometría e IMU y Nav2 con planificador NavFn y controlador MPPI omnidireccional para alcanzar las estaciones.

<p align="center">
  <a href="04_ROS2/Mapas/mapa_laboratorio.png"><img src="04_ROS2/Mapas/mapa_laboratorio.png" alt="Mapa de ocupación real del laboratorio generado con SLAM Toolbox" width="680"></a><br>
  <sub>Mapa de ocupación del laboratorio · 0.050 m/píxel · extensión reportada 11.8 × 7.4 m.</sub>
</p>

El par operativo [PGM](MOMA_FILI/maps/mapa_laboratorio.pgm) / [YAML](MOMA_FILI/maps/mapa_laboratorio.yaml) conserva la resolución y el origen (-2.166, -1.341, 0). Las estaciones se definen en [estaciones.yaml](MOMA_FILI/estaciones.yaml):

| Estación | X (m) | Y (m) | Yaw (°) | Función |
|---|---:|---:|---:|---|
| inicio | 0.000 | 0.000 | 2.4 | Arranque y retorno |
| recoger | 1.468 | -0.225 | 0.0 | Localización y agarre |
| dejar | 7.120 | 4.285 | 180.0 | Depósito de pieza |

Son poses configuradas en el marco del mapa, no mediciones de error de llegada. Nav2 configura 0.15 m/s longitudinal y lateral, 0.5 rad/s angular y tolerancias de 0.05 m y 0.05 rad. La navegación se debe revalidar si cambia el entorno.

[Mapa y metadatos](04_ROS2/Mapas/README.md) · [Configuración ROS 2](04_ROS2/README.md).

## 5. Secuencia de operación

```mermaid
flowchart LR
  A["Inicio / guardado"] --> B["Navegar a recoger"]
  B --> C["Detectar pieza"]
  C --> D["Preagarre y cierre"]
  D --> E{"Contacto confirmado"}
  E -->|Sí| F["Transportar a dejar"]
  E -->|No| X["Interrumpir misión"]
  F --> G["Depositar pieza"]
  G --> H["Aviso MQTT: PiezaEntregada"]
  H --> I["Regresar a inicio"]
```

La rutina local integra navegación y manipulación, con verificación de agarre. El detector emplea YOLO11n ONNX, una cámara calibrada y el diámetro conocido de la pieza (29 mm); estima posición y transforma el resultado al marco del chasis. El código de agarre usa altura fija 0.565 m, ajuste X de 0.030 m, preagarre de 0.050 m y avance adicional de 0.005 m. El objetivo horizontal del brazo incluye un desplazamiento del centro de los dedos de 0.095 m.

El puente MQTT recibe órdenes de inicio/detención y publica estado, paso, ciclos y entrega. La inspección UR3/Cognex y la clasificación Kinova/riel pertenecen a las estaciones externas.

[Percepción y agarre](07_Perception/README.md) · [Entrenamiento YOLO](07_Perception/Entrenamiento_YOLO/README.md) · [Rutina](MOMA_FILI/tools/ruta.py) · [MQTT/Optix](MOMA_FILI/tools/optix_rutina.py).

## 6. Estado y evidencia experimental

| Funcionalidad | Evidencia disponible |
|---|---|
| Control del brazo y MoveIt 2 | Ejecución física, paro y recuperación reportados por el equipo; fuentes TRJ publicados. |
| Ensayo articular M2 | Dos lecturas preliminares: error absoluto 0.06° y 0.15°, n = 2. |
| AMR y RoboClaw | CSV de banco histórico y firmware de 4 ruedas; PI a 100 Hz nominal, STATE a 50 Hz y watchdog de 250 ms. |
| Localización y navegación | Mapa y navegación reportada; calibración odométrica y filtro LiDAR con pruebas estáticas documentadas. |
| Percepción y agarre | Entrenamiento YOLO11n: 202 imágenes, 167/35; mAP@0.5:0.95 = 0.88688 en época 81. Operación integrada reportada. |
| Integración MQTT | Puente publicado; intercambio y ciclo de FiLi reportados por el equipo. |
| Celda industrial completa | Alcance y secuencia documentados; programas externos y registros cuantitativos completos no recuperados. |

Los parámetros de código, tolerancias, simulaciones y estimaciones de ingeniería no se presentan como mediciones. Los resultados aislados de una articulación no demuestran precisión cartesiana ni repetibilidad. No se reclama certificación de seguridad, autonomía o capacidad de carga.

### Evidencias de ingeniería

<p align="center">
  <img src="10_Evidence/CAD_y_FEA/rueda-mecanum-v7-corte.png" alt="Corte CAD de rueda mecanum V7" width="48%">
  <img src="10_Evidence/CAD_y_FEA/comparacion_estudio_1.png" alt="Estudio histórico de elementos finitos de rueda mecanum" width="48%"><br>
  <sub>Diseño de rueda y estudio FEA histórico; consultar sus condiciones y versión antes de interpretar resultados.</sub>
</p>

[Videos de funcionamiento (13 archivos)](10_Evidence/Videos_Funcionamiento/README.md) · [Vistas CAD y FEA](10_Evidence/CAD_y_FEA/) · [Ensayos y datos](08_Experimental_Data/README.md) · [Calibración odométrica](08_Experimental_Data/Ensayos_AMR/2026-11-28-calibracion-odometria/README.md) · [Filtro LiDAR](08_Experimental_Data/Ensayos_AMR/2026-11-28-filtro-lidar/README.md).

## 7. Mapa del repositorio

Las carpetas 01–10 contienen el expediente técnico; 11_PMI contiene gestión y trazabilidad. Los únicos directorios de implementación actual del robot son `MOMA_FILI/` y `firmware/`; los paquetes de desarrollo anteriores se conservan como antecedentes.

| Área | Contenido y subsecciones | Acceso |
|---|---|---|
| 01 · Mechanical | CAD, planos, chasis, manipulador, fixtures MDF, rueda V7, tolerancias y FEA. | [Leer](01_Mechanical/README.md) |
| 02 · Electronics | Instrumentación, potencia, distribución, actuadores, sensores, BOM. | [Leer](02_Electronics/README.md) |
| 03 · Embedded | Evolución SYNC4/TRJ; control AMR, diagnóstico, librerías y ensayos históricos. | [Leer](03_Embedded/README.md) |
| 04 · ROS 2 | Integración, MoveIt, navegación, mapeo y paquetes AMR históricos. | [Leer](04_ROS2/README.md) |
| 05 · Industrial Control | Coordinación MQTT/Optix, alcance de la celda y antecedente CNC. | [Leer](05_Industrial_Control/README.md) |
| 06 · Communications | Contrato UART, CAN, I²C, Packet Serial y MQTT; formatos y enlaces. | [Leer](06_Communications/README.md) |
| 07 · Perception | Detección, calibración, transformación, agarre e inspección externa. | [Leer](07_Perception/README.md) |
| 08 · Experimental Data | CSV originales, pruebas del brazo, ensayos AMR y controles de calidad. | [Leer](08_Experimental_Data/README.md) |
| 09 · Documentation | Síntesis IEEE, versiones, inventario, cambios de alcance y revisión de respaldos. | [Leer](09_Documentation/README.md) |
| 10 · Evidence | Renders SolidWorks, FEA, videos e índice de evidencia. | [Leer](10_Evidence/README.md) |
| 11 · PMI | Planeación, proveeduría, compras, fabricación, calidad, equipo, cierre y entregas. | [Leer](11_PMI/README.md) |
| MOMA_FILI | Workspace ROS 2, paquetes, scripts, nodos, mapa y operación. | [Leer](MOMA_FILI/README.md) |
| firmware | Fuentes de ambas NXP y configuración S32DS. | [Leer](firmware/README.md) |

## 8. Software, reproducción y operación

### Componentes principales

| Componente | Función |
|---|---|
| [MOMA_FILI/src](MOMA_FILI/src/) | Nueve paquetes ROS 2: descripciones, MoveIt, bringup, cámara, ruedas, visión y Xbox. |
| [MOMA_FILI/nodes](MOMA_FILI/nodes/) | Puente del brazo, telemetría y cinemática inversa horizontal. |
| [MOMA_FILI/tools](MOMA_FILI/tools/) | Rutina autónoma, percepción, MQTT, web y utilidades de operación. |
| [Tlaloc_Cobot](firmware/Tlaloc_Cobot/README.md) | Firmware del brazo, 3 fuentes de aplicación. |
| [Motores_AMR_IMU](firmware/Motores_AMR_IMU/README.md) | Firmware de la base, 19 fuentes y configuración S32DS. |
| [Ethernet_Tlaloc](firmware/Ethernet_Tlaloc/README.md) | Desarrollo Ethernet separado; no sustituye los dos enlaces UART de la demostración. |

### Arranque de referencia

Entorno: Ubuntu 24.04, ROS 2 Jazzy, dependencias de los package.xml, MoveIt 2, Nav2, pyserial, ONNX Runtime y Paho MQTT. Los firmwares requieren S32 Design Studio y dependencias RTD compatibles y autorizadas. El ELF histórico NC no se considera binario de la revisión V8. Las fuentes finales V8 están publicadas; su ELF definitivo no se encuentra en el árbol público.

```bash
git clone https://github.com/Giovann1-C/Ciberf-sicos-7mo.git
cd Ciberf-sicos-7mo/MOMA_FILI
source /opt/ros/jazzy/setup.bash
rosdep install --from-paths src --ignore-src -r -y
python3 -m venv --system-site-packages vision_env
vision_env/bin/pip install onnxruntime
./start.sh build
```

Antes de operar el hardware: consultar el [manual completo](MOMA_FILI/README.md), identificar los dos puertos seriales, verificar la versión del firmware, colocar el brazo en GUARDADO sobre los topes antes de reiniciar su NXP, mantener la base inmóvil para calibración de IMU y despejar la zona. Ejecutar únicamente con supervisión presencial y mantener a las personas fuera del alcance de riesgo.

| Herramienta | Uso |
|---|---|
| `start.sh` / `run.sh` | Arranque del sistema; run.sh usa MOMA_ARM_PORT y MOMA_WHEEL_PORT locales. |
| `cobot.sh` / `demo.sh` | Estado, gripper, paro, recuperación y poses. |
| `vision.sh` / `ruta.sh` | Operación por pasos o secuencia autónoma. |
| `optix.sh` | Coordinación MQTT con credenciales externas. |
| `web.sh` / `teclado.sh` / Xbox | Supervisión y teleoperación. No publicar velocidades simultáneamente con Nav2. |
| `save_map.sh` | Guardar un mapa generado con SLAM. |

El paro físico NC PTA17 y la recuperación PTB20 pertenecen al firmware del brazo. El watchdog del AMR supervisa comandos; estas funciones no sustituyen una evaluación de riesgos. El STOP remoto no equivale al paro físico.

## 9. Dirección del proyecto y entrega académica

La gestión se conserva en [11_PMI](11_PMI/README.md), organizada por línea base, ejecución, control y cierre. El registro histórico contabiliza 10 OC (5 recibidas y 5 canceladas) y 7 OF (6 terminadas y 1 liberada), con **7,680.15 MXN** de órdenes recibidas registradas; no equivale al costo total del prototipo.

[Conciliación de registros](11_PMI/08-cierre/conciliacion-registros.md) · [Inventario de configuración](11_PMI/08-cierre/inventario-configuracion.md) · [Matriz de aceptación](11_PMI/08-cierre/matriz-aceptacion.md) · [Riesgos y lecciones](11_PMI/08-cierre/riesgos-y-lecciones.md).

### Artículo IEEE y trazabilidad

El artículo se prepara en IEEE Journal, máximo 15 páginas, con los métodos y resultados esenciales en el manuscrito y el material complementario en GitHub. Consultar [resumen IEEE](09_Documentation/RESUMEN_IEEE.md), [revisión de respaldos](09_Documentation/actualizacion-respaldos-2026-12-05.md) y [evolución de versiones](09_Documentation/fili-trazabilidad-versiones.md). Los documentos de cada área enlazan su RESUMEN_IEEE e índice de fuentes.

La incorporación de los firmwares y software del 5/12 se conserva en el [PR #19](https://github.com/Giovann1-C/Ciberf-sicos-7mo/pull/19), commit [c72f329](https://github.com/Giovann1-C/Ciberf-sicos-7mo/commit/c72f3294432d5711eb186969a7b3bb72c4d7ac68). Los 22 fuentes de aplicación se verificaron por hash. La compilación en el equipo objetivo y los resultados físicos posteriores requieren verificación.

## 10. Equipo y colaboración

Trabajo colectivo del Equipo FiLi, Concentración en Sistemas Ciberfísicos, MR3005C.601. Los autores se presentan en la portada de este repositorio, en el mismo orden que en el manuscrito IEEE. Los módulos, documentos técnicos y resultados del proyecto se atribuyen colectivamente al Equipo FiLi.

Se reconoce el apoyo del equipo docente y del socio formador. El [repositorio complementario del equipo](https://github.com/OsmarGonzalez267/Sistemas-Ciber-Fisicos) conserva parte de la evolución del proyecto; la procedencia de los archivos recuperados está documentada en [integración técnica](09_Documentation/integracion-tecnica/README.md).

**Política de publicación:** conservar las fuentes y versiones originales; usar commits y pull requests; no publicar credenciales, configuraciones privadas de red, datos personales innecesarios ni dependencias propietarias sin permiso. No duplicar ZIP, builds o videos. El repositorio se presenta como expediente académico y prototipo experimental, no como producto certificado ni como licencia de redistribución de todos sus componentes.

---

<div align="center">

**FiLi — Proyecto final de Sistemas Ciberfísicos**  
Documentación técnica y académica · Corte de integración: 6 de diciembre de 2026 · [Estado de cierre](11_PMI/08-cierre/estado-entrega-2026-12-06.md)

</div>
