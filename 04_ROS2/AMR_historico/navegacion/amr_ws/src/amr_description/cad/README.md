# Modelo URDF con datos del CAD (2026-11-14)

[Inicio de MoMA](../../../../../../../README.md) · [Área de documentación](../../../../README.md) · [Referencia relacionada](../../../../../../../MOMA_FILI/src/moma_chassis_description/README.md)

> **Contexto de la revisión del 5/12/2026:** Modelos y geometría de una etapa anterior de navegación; consultar la descripción actual integrada para el robot de diciembre.


`urdf/amr_cad.urdf.xacro` + `meshes/` salen de `Chasis_ruedas.SLDASM` (rueda v7). El modelo anterior
`amr.urdf.xacro` **no se tocó**: tiene el mismo árbol de TF (`base_footprint → base_link → wheel_*_link, laser,
camera_link`), así que se puede cambiar de uno a otro. Ver: `ros2 launch amr_description display_cad.launch.py`.

## Datos medidos (CAD)
| Dato | CAD | Provisional (firmware / amr.yaml / amr.urdf.xacro) |
|---|---|---|
| `lx` semi-distancia entre ejes | 0.2576 m | 0.25 |
| `ly` semi-vía (centro de rueda) | 0.1993 m | 0.28 |
| `lx + ly` (cinemática mecanum) | **0.457 m** | **0.53 m** |
| Radio de rueda (envolvente rodillos) | 0.0845 m (Ø169) | 0.0747 (rueda V6) |
| Ancho de rueda | 0.0659 m | 0.07 |
| Masa chasis / rueda | 5.214 kg / 1.062 kg (total 9.46) | 15 kg / 0.8 kg |
| CM del chasis respecto de `base_link` | (−0.024, 0, +0.031) m | — |

⚠️ **No cambié `amr_config.h` ni `amr.yaml`.** `lx`, `ly` y `wheel_radius` deben coincidir en los **tres**
sitios (xacro, yaml, firmware); con los valores del CAD la cinemática inversa cambia ~14 % en giro y ~13 % en
avance. Decide si adoptarlos antes de calibrar con el robot armado (`r` con distancia medida, `lx+ly` con giro de 360°).

⚠️ La masa del CAD **no incluye** batería, electrónica, brazo ni LiDAR, y depende de los materiales asignados en
SolidWorks. Pesa el robot real y ajusta `mass` / inercia antes de simular dinámica.

## Convenciones
- SolidWorks (tus sistemas): X izquierda, Y arriba, Z adelante. ROS: X adelante, Y izquierda, Z arriba.
  `x_ros = z_sw, y_ros = x_sw, z_ros = y_sw`. Las mallas ya están rotadas, en metros y con el origen de cada link
  aplicado; el xacro no necesita `rpy` de corrección.
- `base_link` = `AMR_CENTER` bajado a la altura del eje de las ruedas (−32.17 mm), igual que el modelo provisional.
- Tus sistemas `*_WHEEL` están en la cara **exterior** de la rueda (X = ±232.4 mm); el URDF usa el **centro** (±199.3).
- SolidWorks entrega los productos de inercia con signo opuesto al tensor de URDF; `preparar_mallas.py` lo corrige.
- Ruedas: 2 mallas. **A** = `Mecanum_wheels_v7` (RL y FR), **B** = `MirrorMecanum_wheels_v7` (FL y RR). Las de la
  diagonal opuesta usan la misma malla girada 180° en yaw (patrón de rodillos en X).
- Colisión: caja 0.605 × 0.330 × 0.148 para el chasis y cilindros para las ruedas. LiDAR y cámara siguen
  **provisionales**.

## Regenerar si cambia el CAD
1. SolidWorks abierto con `Chasis_ruedas.SLDASM` (guardado): `solidworks/exportar_chasis.py` (oculta las ruedas y
   las restaura), `solidworks/exportar_ruedas.py`, `solidworks/masas_inercias.py` (copia el `mass.json` resultante a
   `masas_solidworks.json`). Escriben en una carpeta `raw/` junto al script.
2. `python preparar_mallas.py <carpeta raw>` → regenera `meshes/` y `cad_params.json`; actualiza a mano las masas e
   inercias del xacro con ese JSON.
3. Si mueves las ruedas, actualiza `WX, WY, WZ` y `C_AMR` en `preparar_mallas.py` y `lx/ly` en el xacro.

Trampas de la API (2026-11-14): exportar STL desde el documento en memoria de un componente tumbó SolidWorks; abre
el archivo desde disco o usa ocultar/mostrar en el ensamble. Con `gen_py` (enlace temprano) los parámetros
`ref` se pasan como `0` y se devuelven en una tupla. `Visible` (0/1) oculta un componente sin guardar nada.
