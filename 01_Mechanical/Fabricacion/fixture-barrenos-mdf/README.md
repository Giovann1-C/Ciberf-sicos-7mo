# Fixture de barrenado del chasis inferior (MDF 10 mm)

[Inicio de FiLi](../../../README.md) · [Área de documentación](../README.md) · [Referencia relacionada](../../README.md)

> **Contexto de la revisión del 5/12/2026:** Documentación del útil de fabricación de barrenos; conservar las geometrías y archivos de corte como antecedentes del proceso.


Actualizado: 2026-10-23. **Versión vigente: medio fixture mínimo, `chasis_soldado_min/`.**
Solo se barrenan los 2 agujeros más alejados del centro de cada tubería (z = 773.26 y 798.26 al frente; 1288.26 y 1313.26 atrás).
Es un solo medio fixture para el eje delantero; girado 180° sirve para el trasero. Cabe en una hoja de MDF de **65 × 44 cm**.
`chasis_soldado_medio/` (4 agujeros por tubería) y `chasis_soldado/` (fixture completo) quedan como alternativas.
La versión de canal (raíz de esta carpeta) es obsoleta.

## Medio fixture mínimo (vigente)
| Pieza (DXF) | Cant. | Tamaño (mm) |
|---|---|---|
| `MDF_min_larguero_x2` | 2 | 132 × 65.1 (2 guías cada uno) |
| `MDF_min_refuerzo_x2` | 2 | 75 × 45.1 |
| `MDF_min_travesano_frontal_x1` | 1 | 365.3 × 55.8 (patas que topan con el frente del marco) |
| `MDF_min_travesano_x1` | 1 | 365.3 × 40 (apoya sobre los `Centrales`) |

Un juego usa unos 485 cm². En la hoja de 650 × 440 mm caben **2 juegos** (principal y repuesto) con 199 mm libres:
`Hoja_65x44_juego_y_repuesto.dxf` / `Hoja_65x44.png`. En CAD: 0 interferencias y las 8 guías (2 por tubería) coaxiales
con los barrenos, con una instancia adelante y otra girada 180° atrás en `MDF_Plataforma_Inf_Cruz.SLDASM`.
CAD: `Documents\CAD_y_Diseno\solid\7° semestre\AMR\Fixture_chasis_MDF_min\`. Respaldo: `_respaldo_antes_de_fixture_min_2026-10-23.zip`.
Las uniones, el uso y la limitación (medir largo y diagonales antes de barrenar) son las del medio fixture de abajo.

## Medio fixture (4 agujeros, alternativa)
Es la mitad delantera del fixture completo:
- 2 largueros de 217 × 65, cada uno con su pata guía.
- 2 refuerzos de 141 × 45.
- 1 travesaño frontal con patas de tope.
- 1 travesaño trasero que apoya sobre los `Centrales`.

Los barrenos traseros están a las mismas distancias de la cara trasera del marco que los delanteros de la cara frontal
(30, 55, 114.05 y 139.05 mm). Por eso, girado 180°, el mismo fixture barrena el eje trasero.

| Pieza (DXF) | Cant. | Tamaño |
|---|---|---|
| `MDF_medio_larguero_x2` | 2 | 217 × 65.1 |
| `MDF_medio_refuerzo_x2` | 2 | 141 × 45.1 |
| `MDF_medio_travesano_frontal_x1` | 1 | 365.3 × 55.8 |
| `MDF_medio_travesano_x1` | 1 | 365.3 × 40 |

**Limitación:** cada eje se referencia en la cara de su propio extremo del marco.
- Izquierda y derecha de un mismo eje sí quedan alineadas.
- La distancia entre ejes depende del largo real del chasis soldado.
- **Antes de barrenar mide el chasis:**
  - Largo de punta a punta: 600 mm nominal.
  - Las dos diagonales: deben ser iguales con ±0.5 mm.
  - Si las diagonales no coinciden, usa el fixture completo.

En CAD, `MDF_Plataforma_Inf_Cruz.SLDASM` tiene dos instancias de `Fixture_chasis_MDF_medio.SLDASM`, delante y girada atrás.
Hay 0 interferencias y las 16 guías coinciden con los barrenos. El fixture completo se quitó del ensamble, pero sus archivos siguen en disco.
CAD: `Documents\CAD_y_Diseno\solid\7° semestre\AMR\Fixture_chasis_MDF_medio\`. Respaldo: `_respaldo_antes_de_medio_fixture_2026-10-23.zip`.

## Fixture completo (alternativa)

## Problema
El marco inferior ya está soldado y tiene errores de precisión manuales. Los barrenos de los soportes de motor van en las
4 tuberías `Inf_Laterales_Int` (4 barrenos Ø6.35 por tubería, pasantes en x, al centro de la sección, y = 881.25).
Las 4 ruedas deben quedar a la misma distancia, así que los barrenos deben salir del **fixture**, no de cada tubería.

## Concepto
Una sola estructura rígida que se apoya encima del marco:

- **2 largueros** (625 × 65 mm). Cada uno lleva en la misma pieza las patas guía delantera y trasera.
  La distancia entre ejes queda fijada por el corte, no por la soldadura.
- **3 travesaños** (365 mm) que unen los largueros en caja de huevo (ranuras de 20 mm, a media altura).
  - Ranura **exacta en z** (+0.05 por lado): los dos lados quedan con la misma posición longitudinal.
  - Ranura con **±2.5 mm en x**: cada larguero se recorre hasta tocar su tubería aunque el ancho del marco no sea exacto.
- **2 refuerzos**, uno por lado (586 × 45 mm), con las dos patas unidas por un alma de 20 mm.
  Se pegan por fuera del larguero y la guía queda de 20 mm de largo, 3 veces el diámetro de la broca.
  El alma pasa sobre las `Juntas_Chicas` y por debajo de la ranura de cada travesaño.
  Las ranuras de los travesaños abrazan larguero + refuerzo (20 mm + juego de ±2.5).
- El **travesaño frontal** tiene 2 patas que topan contra la cara delantera del marco (`Inf_Fron_Tras-2`). Ése es el cero en z.
- Altura: los largueros se apoyan sobre las `Juntas_Chicas` y los travesaños sobre los `Centrales`. Los barrenos quedan
  a 9.5 mm bajo la cara superior de las tuberías.

| Pieza (DXF) | Cant. | Tamaño |
|---|---|---|
| `MDF_larguero_x2` | 2 | 625 × 65.1 |
| `MDF_refuerzo_x2` | 2 | 586 × 45.1 |
| `MDF_travesano_frontal_x1` | 1 | 365.3 × 55.8 |
| `MDF_travesano_x2` | 2 | 365.3 × 40 |

Los DXF están en milímetros, capa CORTE, sin compensación de kerf. Barrenos guía Ø6.5 para broca de 6.35.
Las ranuras suponen MDF de 10.0 mm: con otro espesor hay que regenerar las piezas.

## Uso
1. Pega cada refuerzo a la cara exterior de su larguero. Alinea los barrenos pasando brocas de 6.35 como pernos mientras seca la cola.
2. Arma la caja de huevo **sin pegar** las uniones larguero-travesaño, porque deben poder correrse en x.
3. Asienta el fixture sobre el chasis y empújalo hasta que las patas del travesaño frontal toquen el frente del marco.
4. Recorre cada larguero hasta que su pata toque la tubería y sujétalo con una prensa C.
   Lo que se haya corrido cada larguero es el error de ancho de ese lado; corrígelo con lainas en el soporte del motor.
5. Barrena por los 16 guías.

El fixture fija la **distancia entre ejes** y la **altura** de los 4 juegos de barrenos. No corrige el **ancho de vía**,
porque los barrenos van en x: ese error se mide por lo que se corre el larguero y se corrige con lainas.

## Verificación en CAD
- Subensamble `Fixture_chasis_MDF.SLDASM` insertado en `MDF_Plataforma_Inf_Cruz.SLDASM` (en su sitio, origen común):
  0 interferencias contra el marco y entre piezas, con holgura nominal de 0.1 mm en los contactos.
- Las 16 guías son coaxiales con los barrenos del CAD: z = 773.26, 798.26, 857.31, 882.31, 1204.21, 1229.21, 1288.26, 1313.26.
- Part1 y Part2 (primer intento) quedaron **suprimidas**, no borradas, en `MDF_Plataforma_Inf_Cruz`.
  Respaldos: `Parte_Inferior\_respaldo_antes_de_guardar_2026-10-23.zip` y `_respaldo_antes_de_fixture_2026-10-23.zip`.
- Las patas terminan 2 mm antes de las `Juntas_Chicas`. Si un cordón de soldadura estorba, rebájalo o lija la pata.

CAD: `Documents\CAD_y_Diseno\solid\7° semestre\AMR\Fixture_chasis_MDF\`.
