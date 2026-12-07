# CAM del brazo — Haas VF-3 (3 ejes)

Actualizado el 2026-09-30. Hecho con SOLIDWORKS CAM 2026 SP1 y el post `haas_vf3`.
El CAM está guardado dentro de cada SLDPRT (`Documents\solid\Brazo_robotico_AMR\`).
Las 5 piezas se simularon en CAM: **0 colisiones**.

## Programas

| Programa | Pieza | Bruto (X × Y × Z, mm) | Herramientas |
|---|---|---|---|
| `O01001` | Brazo_2 | 152.4 × **400** × 6.35 | T7 T2 T1 T6 T5 T4 |
| `O01002` | Brazo_3 | 152.4 × 349.5 × 6.35 | T7 T5 T6 T1 T2 T4 |
| `O01003` | Brazo4_1 | 152.4 × 258 × 6.35 | T7 T5 T6 T4 |
| `O01004` | Brazo1_1 | 152.4 × 190 × 6.35 | T8 T3 T1 T4 |
| `O01005` | Brazo1_2 | 120 × 101.6 × 12.7 | T3 T4 |

- Material: solera 6061-T6 de 1/4 × 6 in; Brazo1_2 de 1/2 × 4 in. El ancho de 152.4 es
  la solera tal cual, sin cortar a lo largo.
- **El bruto debe medir exactamente eso**, porque el cero está en su esquina.
- **Orden (lo definió Rodrigo):** primero todos los barrenos, luego la bolsa Ø63 y al
  final el contorno exterior. No hay punteo: cada broca entra directo, con G83 y
  picoteo de 2 mm.

## Rack (T = H)

| T | Herramienta | S (rpm) | F (mm/min) | Criterio |
|---|---|---|---|---|
| T1 | Broca 3.0 mm | 6370 | 478 | HSS 60 m/min, 0.075 mm/rev |
| T2 | Broca 4.2 mm | 4550 | 455 | HSS 60 m/min, 0.10 mm/rev |
| T3 | Broca 5.0 mm | 3820 | 382 | HSS 60 m/min, 0.10 mm/rev |
| T4 | Cortador 1/2" 2 filos | 2400 | 384 (penetración/hélice 120) | ~96 m/min, 0.08 mm/diente |
| T5 | Broca 4.0 mm | 4770 | 477 | HSS 60 m/min, 0.10 mm/rev |
| T6 | Broca 5.5 mm | 3470 | 347 | HSS 60 m/min, 0.10 mm/rev |
| T7 | Broca 7.0 mm | 2730 | 328 | HSS 60 m/min, 0.12 mm/rev |
| T8 | Broca 5.9 mm | 3240 | 324 | HSS 60 m/min, 0.10 mm/rev |

T3 y T8 solo se usan en Brazo1_1 y Brazo1_2.

**Por qué esas velocidades.** Son el extremo bajo de los rangos publicados para 6061:
HSS de 60 a 120 m/min y de 0.1 a 0.2 mm/rev; carburo desde unos 245 m/min; en fresas de
1/2", de 0.1 a 0.2 mm/diente.
Se bajaron las rpm, pero **no la carga de viruta**. Si el avance por diente es demasiado
bajo, la herramienta roza en lugar de cortar, se forma filo recrecido y el aluminio se
empasta en los filos. Hay que usar refrigerante a chorro (M08 ya está en el programa).

Fuentes: [Machining Doctor – 6061](https://www.machiningdoctor.com/mds/?matId=3850) ·
[6061 speeds & feeds VMC](https://industrialmonitordirect.com/blogs/knowledgebase/cnc-speeds-and-feeds-calculator-for-6061-aluminum-on-vmc) ·
[Taladrado 6061-T6 y viruta](https://industrialmonitordirect.com/blogs/knowledgebase/twist-drill-feeds-speeds-6061-t6-aluminum-chip-control) ·
[Tabla de brocas HSS](https://aimsindustrial.com.au/blogs/product-guides/cutting-speeds-feeds-chart)

**Cortador 1/2":**
- Contorno exterior en 2 pasadas de 3.0 mm, dejando 0.3 mm de piel.
- Bolsa Ø63 con entrada helicoidal y desbaste de 6.4 mm de profundidad con 40 % de paso
  lateral, más un acabado en 3 niveles.

## Sujeción y cero

- **Placas de 1/4":** prensa sujetando los cantos largos (152.4 entre mordazas). La
  herramienta queda a 13 mm o más de las mordazas.
- **Brazo1_2:** prensa sujetando los extremos cortados (120 entre mordazas). Queda a
  unos 7 mm de la mordaza.
- **Paralelas:** van bajo los bordes, nunca bajo barrenos ni bajo la bolsa. Las brocas
  salen ~2 mm por abajo y la bolsa baja 0.3 mm de más.
- **G54:** X0 Y0 en la esquina frontal izquierda del bruto; Z0 en la cara superior.
- Sin compensación de radio (G40): los D no afectan y los H son las longitudes del rack.

## Después de maquinar

1. Desprender la pieza por la piel de 0.3 mm y desbarbar.
2. **Brazo1_2 en la fresadora convencional:** 3 barrenos Ø4.2 × 12.7 en la cara de
   12.7 × 90. Van a la mitad del espesor, en el centro y a ±25 mm. Si llevan rosca, es M5.

## Pendiente de confirmar en el diseño

- Barrenos Ø4.2 en Brazo_2 y Brazo_3: ¿son para rosca M5?
- Barreno Ø5.93 de Brazo1_1: ¿es para perno de 6 mm (necesitaría rima)?
