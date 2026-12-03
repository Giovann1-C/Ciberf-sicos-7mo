# Rueda mecanum v7 — sin pieza central (macho + hembra con cilindro Ø100)

Fecha: 2026-10-19 · CAD: `Documents\CAD_y_Diseno\solid\7° semestre\AMR\Mecanum_wheel\Mecanum_wheels_v7\`
Partió de la V6; la V6 queda intacta (respaldo `_archivo\V6_respaldo_9_antes_de_v7.zip`).
Revisión del mismo día: cada cubierta recupera el cilindro de Ø100 que hacía la pieza central (respaldo previo: `_archivo\V7_antes_de_cilindro_central.zip`).

![Corte por el eje](rueda-mecanum-v7-corte.png)

## Qué cambió respecto a la V6

| | V6 | v7 |
|---|---|---|
| Piezas impresas por rueda | 2 cubiertas + pieza central (Ø99 × 58, 314 cm³) + brida | **2 cubiertas** |
| Volumen de PETG por rueda | ~590 cm³ | **397 cm³** (−33 %): macho 225.4 + hembra 171.7 |
| Protuberancia exterior de Ø25.4 | sí, 6 mm | **no**: las dos caras exteriores son planas |
| Cilindro que respalda a los rodillos por dentro | el de la pieza central (Ø99, macizo) | **pared hueca de Ø100 × 4 mm en cada cubierta** |
| Rodillos, ejes y distancia entre ejes | — | **sin cambios** (misma geometría, mismos 57.92 mm entre placas) |
| Árbol de operaciones de cada cubierta | ~36 elementos | **12 el macho, 10 la hembra** |

## Cómo encajan

- Cada cubierta lleva una **pared cilíndrica de Ø100 exterior y 4 mm de espesor** (R 46 a R 50), que continúa la cara interior del aro de los rodillos. Es el cilindro que antes hacía la pieza central; queda a 1.4 mm de los rodillos (hembra) y 1.9 mm (macho).
- Las dos paredes se unen con un **traslape a media altura** (medio espesor cada una, 12 mm de largo): el macho entra por dentro de la hembra. Holgura de 0.2 mm radial y 0.2 mm axial. El traslape centra las dos cubiertas con un diámetro grande y resiste la inclinación entre ellas.
- **Macho** (`cubierta_mecanum_v7`): además de su pared, lleva el tubo central Ø28 con el hexágono y 5 postes Ø12 alrededor de cada M5, de 57.92 mm hasta tocar la hembra.
- **Hembra** (`cubierta_mecanum_counter_v7`): su pared + placa; ya no lleva collar ni alojamiento central, porque el traslape la centra.
- Los 5 M5 atraviesan hembra, postes y macho; **los postes son el separador** y trabajan a compresión. Se conservaron porque el apriete tiene que pasar derecho bajo cada tornillo: con solo la pared (a r = 48) la placa de 4 mm se flexionaría entre el tornillo (r = 35) y la pared.
- El hexágono de la flecha atraviesa ambas cubiertas: 61.9 mm de contacto en el macho y 4 mm en la hembra. A 10 N·m el esfuerzo de contacto baja a ~8 MPa (con el cople de 25 mm eran ~20).

## Medidas y holguras

| Ajuste | Nominal | Holgura | Medida en CAD | Variable |
|---|---|---|---|---|
| Hexágono para la flecha de 1/2 in | 12.7 entre caras | +0.2 | **12.9** | `D_hex_flecha` |
| Barrenos M5 de paso | 5.0 | +0.15 | **5.15** | `D_barreno_M5` |
| Alojamiento del eje de 1/4 in en la cubierta | 6.35 | +0.15 | **6.5** | `D_alojamiento` |
| Traslape macho–hembra (radial) | pared 4 mm partida en dos mitades | +0.2 | **0.2** | `Tol_encaje` |
| Traslape macho–hembra (axial) | — | 0.2 | **0.2** | `Hol_axial` |

Otras variables de las cubiertas (en Ecuaciones): `Esp_cubo` 4 (espesor de la pared), `Solape_cubo` 12 (largo del traslape), `L_cubo` = (`Dist_placas` + `Solape_cubo` − `Hol_axial`) / 2 (largo de cada pared, 34.86), `R_aro_int` 50 (radio exterior de la pared), `Dist_placas` 57.92.
Cada una se cambia en un solo lugar y se actualizan el croquis y los cortes. Para una pared más ligera baja `Esp_cubo`; para un encaje más flojo sube `Tol_encaje`.

## Tornillería por rueda

- 5 × M5 × 75 con tuerca normal, o M5 × 80 con tuerca nyloc.
- 10 arandelas DIN 9021 (Ø15), una en cada cara.
- Apriete: 1.0–1.2 N·m. Reapretar a las 24–48 h.
- Longitud de apriete: 65.9 mm (4 + 57.92 + 4).

## Impresión

- Archivos: `cubierta_mecanum_v7_IMPRESION.STL` y `cubierta_mecanum_counter_v7_IMPRESION.STL`.
- **Cara exterior (la plana) sobre la cama**; la pared, el tubo y los postes crecen hacia arriba.
- Voladizos de más de 45°: **0 mm²** en las dos piezas. No necesitan soportes (el escalón del traslape queda hacia arriba).
- Las puntas del traslape miden 1.9 mm de espesor: imprimir con al menos 3 perímetros y sin Z-hop en esa zona.
- Los postes miden 58 mm de alto por Ø12: imprimir con enfriamiento completo, o añadir un borde.

## Verificación en el ensamble (`Mecanum_wheels_v7.SLDASM`)

- **0 interferencias** entre las 26 piezas del primer nivel.
- Holgura de cada rodillo a las dos cubiertas: **0.9 mm** (sin cambio). A la pared nueva: 1.41 mm (hembra) y 1.87 mm (macho).
- Los 5 barrenos del macho y de la hembra quedan a 0.0000 mm uno del otro.
- Hexágonos de las dos cubiertas con la misma orientación.
- Radio de las cubiertas: 72.6 mm, igual que antes (holgura al piso sin cambio).
- Relaciones de posición: cilindros del traslape concéntricos, extremo de los postes coincidente con la placa, un M5 concéntrico.
- El macho y todos los rodillos y ejes están fijos, como lo estaba la pieza central.

## Baleros R4-ZZ en los alojamientos (2026-10-19, tarde)

- Balero 1/2 in × 1/4 in × 3/16 in. `D_alojamiento` = 12.7 + 0.15 = **12.85**; `Prof_alojamiento` sigue en 6 porque el fondo (a 35.8 mm del centro del rodillo) lo fija la longitud de las flechas ya cortadas (71.1 mm).
- Error corregido: el círculo del alojamiento tenía coordenadas fijas (x = 63) y no seguía al plano del rodillo. Ahora su x está ligada a `R_rodillo` en las dos cubiertas. Para mover el plano hay que cambiar `R_rodillo` en Ecuaciones (la cota del plano está ligada y no se edita directo).
- Con `R_rodillo` = 63 el alojamiento de Ø12.85 sobrepasa 1.5 mm el radio de la cubierta (72.6): queda abierto un pequeño corte en el borde. Bajar `R_rodillo` reduce el corte pero acerca el rodillo a la pared Ø100 (holgura 1.41 mm a 63, 0.41 a 62, choque a 61) y reduce el diámetro de la rueda.
- Los ensambles no siguen a `R_rodillo`: los rodillos están fijos, habría que moverlos la misma cantidad.

- **Rediseño con baleros (2026-10-19, noche).** El alojamiento de Ø12.85 en la cubierta no cabe: su esquina llega a r = 74.1 y la cubierta mide 72.6 (el rodillo apenas llega a 74.2, no se puede ensanchar la cubierta ni bajar `R_rodillo` sin empeorarlo). Decisión de Rodrigo: **baleros dentro del rodillo, acortando el rodillo a 52 mm**.
  - Cubiertas: alojamientos de vuelta a Ø6.5 (sin corte en el borde). Se conserva el arreglo de la cota: el centro del alojamiento sigue a `R_rodillo`.
  - Rodillo (`rodilla_mecanum_v7`): se cortó la nariz; ahora mide **52 mm** (antes 57; se probó 49 y se amplió para dar margen: la silueta de la rueda no cambia hasta ~44 mm), con un alojamiento de balero Ø12.85 × 4.862 en cada extremo (pared mínima 1.46 mm en la punta). Volumen 17.1 cm³. **Hay que reimprimir los 12 rodillos** (`rodilla_mecanum_v7_IMPRESION.STL`).
  - Ensamble: 24 baleros R4-ZZ (`balero_R4ZZ_v7`, 12.7 × 6.35 × 4.762) dentro de los rodillos, 24 espaciadores (`espaciador_balero_v7`, Ø7.6 × Ø6.5 × 3.78, PETG) sobre la flecha entre cada balero y el alojamiento de la cubierta, y se quitaron los 24 bujes. 86 componentes, 0 errores, 0 interferencias.
  - Los espaciadores evitan que el rodillo corra ~7 mm a lo largo de la flecha; trabajan sobre el anillo interior, que no gira.
  - La flecha de 71.1 mm y su distancia no cambian. El centro del rodillo queda 0.249 mm hacia la hembra respecto al centro de la flecha (los alojamientos de las cubiertas no son simétricos).
  - El balero apoya en el escalón del rodillo con todo su lado (pista interior y exterior); roza en poco radio. Si molesta, se puede añadir un alivio de 0.3 mm.
  - Cobertura de contacto entre rodillos vecinos: baja por el rodillo más corto (no se recalculó).

## Pendiente

- Rueda de mano contraria: Simetría de componentes sobre `Plano_espejo` (la API falla con componentes en patrón; ahora no hay patrón y debería funcionar desde la interfaz).
- Rehacer el banco de pruebas con los nominales nuevos (M5 5.05–5.35, hexágono 12.8–13.1, alojamiento 6.4–6.6) y **añadir el traslape** (tiras con 0.1–0.4 de holgura sobre una pared de 4 mm): ese encaje todavía no se probó impreso.

## Rediseño grande para termofit (2026-10-23)

Problema: con el forro de termofit los rodillos chocaban entre sí (holgura sin forro 0.32 mm), con la pared central (0.77 mm) y casi no sobresalían de la cubierta. Rodrigo aclaró que el termofit (Ø30 interior) se encoge al tamaño del rodillo, así que no hace falta un rodillo de 30 mm.

| | Antes | Ahora |
|---|---|---|
| Rodillo | Ø24.45 × 52, perfil con narices | **Ø25 × 52**, un solo arco R120 (punta Ø19.3), asientos de balero iguales |
| Distancia del eje del rodillo al eje de la rueda (`R_rodillo`) | 63 | **72** |
| Radio de la cubierta (`R_cubierta`) | 72.6 | **81.0** |
| Pared central (`R_aro_int`) | Ø100 | **Ø112** |
| Diámetro máximo de la rueda | 149 | **169** |
| Holgura entre rodillos vecinos (sin forro, medida en SolidWorks) | 0.32 | **3.23** |
| Holgura rodillo–cubierta / pared | 0.9 / 0.77 | **2.0 / 3.5** |
| Cuánto sobresale el rodillo de la cubierta | 1.4–2.0 | **2.6–3.5** |

- El hueco del rodillo en la cubierta ahora es un **corte por revolución** alrededor del eje del rodillo (rodillo + 2 mm), en lugar del corte plano anterior. Sigue a `R_rodillo`, igual que el alojamiento de la flecha (probado con 78 y 82).
- Flechas de 71.1 mm, baleros, espaciadores (3.78 mm), distancia entre placas (57.92), tubo, postes y M5 sin cambios. Las flechas se centraron en el rodillo (estaban 0.249 mm hacia el macho).
- Con un forro de ~0.8 mm por lado quedan ~1.6 mm entre rodillos vecinos y ~1.2 mm a la cubierta.
- Volumen PETG: macho 271.5 cm³, hembra 217.8 cm³. Ensamble: 86 componentes, 0 errores, 0 interferencias, voladizos >45° = 0.
- STL nuevos: cubiertas y `rodilla_mecanum_v7_IMPRESION.STL`. Respaldo previo: `_archivo\V7_antes_de_rueda_grande.zip`.
- El disco macizo (`Sketch1`/`Boss-Extrude1`) que había en el macho no se conservó al reconstruirlo; está en el respaldo.
