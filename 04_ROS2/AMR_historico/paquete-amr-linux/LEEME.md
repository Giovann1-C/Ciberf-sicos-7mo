# Paquete AMR para Linux Mint

1. Copia la carpeta (o el zip) a tu Mint, por ejemplo a `~/paquete-amr-linux`.
2. Abre una terminal ahí y arranca Claude Code: `cd ~/paquete-amr-linux && claude`. Lee solo `CLAUDE.md`, que le cuenta todo el contexto.
3. Dile: *"lee CLAUDE.md y ayúdame con el primer paso"*.

Lo que corre sin ayuda de nadie, en este orden:

```bash
bash scripts/01-preparar-mint.sh --rviz      # instala ROS 2 Jazzy; pide tu contraseña de sudo; luego cierra sesión y entra
bash scripts/02-probar-sin-hardware.sh       # prueba todo el camino sin placa; debe decir TODO BIEN
bash scripts/03-detectar-frdm.sh             # con la FRDM por USB (J11), solo lee, no mueve motores
```

Requisito: Linux Mint **22.x** (base Ubuntu 24.04). Mint 21 no sirve para ROS 2 Jazzy.
Los motores solo se mueven cuando tú lo aprobas.
