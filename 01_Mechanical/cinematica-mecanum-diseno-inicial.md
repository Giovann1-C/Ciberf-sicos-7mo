# Antecedente técnico del diseño — AMR — Cinemática omnidireccional

> Extracto textual de la sección 11 del [plan PMI original](../11_PMI/01-planeacion/pmi-plan-direccion-proyecto.md). Es una propuesta histórica, no una descripción de la configuración final ni una validación. El objetivo de 200 Hz, el S32K312, el docking AprilTag y la coordinación CNC/MTConnect pertenecen al planteamiento inicial; el registro CC-001 retiró la integración Haas del alcance. Consultar el resumen IEEE y el código actual para los valores implementados.

## 11.1 AMR — Cinemática omnidireccional

Con 4 ruedas mecanum a 45°, semiancho $l_x$ y semilargo $l_y$, radio de rueda
$R$, y velocidad del cuerpo $(v_x, v_y, \omega_z)$, la **cinemática inversa** es:

$$
\begin{aligned}
\omega_1 &= \tfrac{1}{R}\left(v_x - v_y - (l_x + l_y)\,\omega_z\right) \\
\omega_2 &= \tfrac{1}{R}\left(v_x + v_y + (l_x + l_y)\,\omega_z\right) \\
\omega_3 &= \tfrac{1}{R}\left(v_x + v_y - (l_x + l_y)\,\omega_z\right) \\
\omega_4 &= \tfrac{1}{R}\left(v_x - v_y + (l_x + l_y)\,\omega_z\right)
\end{aligned}
$$

(numeración: 1 = frontal izquierda, 2 = frontal derecha, 3 = trasera izquierda,
4 = trasera derecha. **Verificar el signo contra el sentido real de los rodillos
antes de energizar** — un signo invertido hace que el AMR se mueva en diagonal
cuando se le pide avanzar.)

La **cinemática directa** (odometría) se obtiene invirtiendo:

$$
v_x = \tfrac{R}{4}(\omega_1+\omega_2+\omega_3+\omega_4), \quad
v_y = \tfrac{R}{4}(-\omega_1+\omega_2+\omega_3-\omega_4)
$$
$$
\omega_z = \tfrac{R}{4(l_x+l_y)}(-\omega_1+\omega_2-\omega_3+\omega_4)
$$

> **Advertencia de diseño:** las mecanum patinan por naturaleza. La odometría
> por encoders **acumula error rápido** y por eso la fusión con IMU y la
> corrección por LiDAR no son opcionales.
