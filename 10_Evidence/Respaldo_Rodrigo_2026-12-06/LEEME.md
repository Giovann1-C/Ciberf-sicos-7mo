# Respaldo completo de Rodrigo (2026-12-06)

GitHub rechaza archivos > 100 MB, por eso cada ZIP esta partido en pedazos de 90 MB.

| ZIP | Partes | Tamano | SHA-256 |
|---|---|---|---|
| `AMR_MOMA_Celda_Ciberfisica_2026-12-06.zip` | 3 | 0.25 GB | `68ac3bbcef12195c7c2da479983cfe37dc74d1049deb864db79351a8d8863278` |
| `Simulaciones_FEA_rueda_mecanum_V6_v7_2026-12-06.zip` | 17 | 1.47 GB | `c89fa3ec74f244398c6f8293563c3c805a265bcc270b901298eefe2bcd89f5ca` |

## Rearmar (PowerShell, dentro de esta carpeta)

```powershell
cmd /c copy /b "AMR_MOMA_Celda_Ciberfisica_2026-12-06.zip.parte*" "AMR_MOMA_Celda_Ciberfisica_2026-12-06.zip"
(Get-FileHash "AMR_MOMA_Celda_Ciberfisica_2026-12-06.zip").Hash   # debe coincidir con la tabla
cmd /c copy /b "Simulaciones_FEA_rueda_mecanum_V6_v7_2026-12-06.zip.parte*" "Simulaciones_FEA_rueda_mecanum_V6_v7_2026-12-06.zip"
(Get-FileHash "Simulaciones_FEA_rueda_mecanum_V6_v7_2026-12-06.zip").Hash   # debe coincidir con la tabla
```

- `AMR_MOMA_Celda_Ciberfisica`: repo del Reto, CAD, firmware, ROS 2 y simulacion.
- `Simulaciones_FEA...`: estudios SolidWorks Simulation V6 y v7 con resultados `.CWR`.
