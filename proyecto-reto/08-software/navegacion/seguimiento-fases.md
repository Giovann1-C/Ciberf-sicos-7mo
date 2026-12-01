# Seguimiento de fases del software del AMR

Actualizado: 2026-11-04. Fases definidas en [guia-nuc-ros2.md](guia-nuc-ros2.md).
Leyenda: ✅ hecho y probado · 🟡 hecho en simulación/sin hardware · ⬜ pendiente · ⛔ bloqueado.

| Fase | Estado | Qué hay | Qué falta / bloqueo |
|---|---|---|---|
| 0. NUC lista | ✅ | SSH con llave (`ssh nuc`), ROS 2 Jazzy + Nav2 + SLAM + colcon, grupos `dialout/video`, xrdp privado bajo demanda (`sistema/nuc-escritorio.ps1`) | Chrony instalado; falta BIOS "After Power Failure → Power On" (opcional) |
| 1. Workspace y URDF | 🟡 | `amr_description` compila y el URDF es válido | Medidas del CAD (hoy provisionales) |
| 2. Puente serie | 🟡 | `amr_bridge` + MCU falso, 19 pruebas pasan, integración con `/cmd_vel` y `/odom` | ⛔ Firmware del S32K312 que hable el protocolo |
| 3. Odometría real | ⬜ | Integración lista y probada con datos ideales | ⛔ Robot armado. Calibrar `r` y `k` con cinta |
| 4. LiDAR y mapa | ⬜ | `fake_lidar` sobre un mapa de prueba | ⛔ Modelo de LiDAR y su driver. SLAM aún sin configurar |
| 5. Nav2 omnidireccional | 🟡 | `amr_navigation`: AMCL omni + MPPI omni, mapa con 2 pilares. Meta (5, 3) esquivando 2 pilares: **5 de 5 corridas limpias** (≈40 s) | Ajustar con LiDAR y robot reales; en la NUC (más lenta) revisar tiempos de MPPI |
| 6. Docking y misión | 🟡 | `fsm.py` (10 pruebas), `dock_logic.py` (control holonómico con pruebas) | Detección AprilTag, nodo de misión que una FSM + Nav2 + dock, MQTT |
| 7. NCS1 (opcional) | ⬜ | — | Fases 0 a 6 primero |
| 8. Robustez | ⬜ | `04-servicio-systemd.sh` (sin activar) | Requiere robot funcionando |

## Qué prueba y qué NO prueba la simulación
`ros2 launch amr_navigation sim.launch.py` cierra el lazo: Nav2 → `/cmd_vel` → puente → MCU
falso → odometría → LiDAR falso → AMCL. Prueba que la **configuración de Nav2 y el cableado de
tópicos y TF son coherentes**. No prueba deslizamiento de ruedas, ruido real del LiDAR,
latencia serie ni la dinámica del robot: el MCU falso es un filtro de primer orden.

## Simulación corrida en la NUC (2026-11-04)
i3-7100U, 8 GB, con las sesiones gráficas de `ciberfisicos3` y `nucvnc` abiertas:
- Pruebas unitarias: 19 + 10 pasan.
- Meta (5, 3): **3 de 3** llegadas, 41 a 43 s (igual que en la laptop).
- CPU total ≈ 56 % (44 % libre); memoria disponible ≈ 3.2 GB.
- El controlador MPPI bajó a ~14–16 Hz en algunos ciclos (objetivo 20 Hz), 7–8 avisos por corrida.
- **Puente optimizado:** medido con `/proc` durante 20 s, bajó de **40 % a 19 %** de un núcleo al cambiar el timer de lectura de 200 Hz por un hilo que se bloquea en `read()`, armar las covarianzas una sola vez y publicar `/joint_states` a 25 Hz. Sin pérdida de tramas: 49.99 STATE/s y `/odom` a 49.99 Hz. Nav2 sigue llegando a la meta con el puente nuevo.
- En el robot real no correrán `fake_mcu` ni `fake_lidar`, pero sí el driver del LiDAR, SLAM y la cámara.

## Lecciones de la simulación (aplican al robot real)
- Con huella rectangular, `CostCritic.consider_footprint` debe ser `true`; con `false` el robot se atascaba en 2 de 5 corridas.
- `bt_navigator.default_server_timeout` de 20 ms (default) hace fallar metas al azar; se subió a 500 ms.
- La pose inicial de AMCL debe fijarse explícitamente (`go_to --init`, o rviz en el robot real).
- Todo esto vive en `amr_ws/tools/make_nav2_params.py`, que regenera `nav2.yaml`.

## Decisiones abiertas (ver también guía, sección 7)
- CC-004 registrado: avisar al equipo y revisar si la Jetson ya se compró.
- Confirmar que la NUC (préstamo) puede quedar en el robot hasta fin de semestre.
- Convertidor DC-DC de 24 V a ~19 V para la NUC.
- Adaptador USB-UART de 3.3 V para el S32K312.
