# Chequeo desde TU LAPTOP del acceso remoto al AMR. Solo lee, no cambia nada.
#   powershell -ExecutionPolicy Bypass -File chequeo-remoto-laptop.ps1 [-Nuc amr-nuc] [-Usuario ciberfisicos3]
# Correrlo con la laptop en OTRA red que la NUC (p. ej. tu propio hotspot): esa es la prueba que importa.
param(
    [string]$Nuc = "amr-nuc",
    [string]$Usuario = "ciberfisicos3",
    [switch]$ConRobot   # usar cuando MoMa ya esta arrancado con ./start.sh
)
$fallas = 0
function Ok($m)   { Write-Host "  [ OK ] $m" -ForegroundColor Green }
function Mal($m)  { Write-Host "  [FALLA] $m" -ForegroundColor Red; $script:fallas++ }
function Aviso($m){ Write-Host "  [aviso] $m" -ForegroundColor Yellow }

Write-Host "== Tailscale en esta laptop =="
$ts = Get-Command tailscale -ErrorAction SilentlyContinue
if (-not $ts) { $p = "C:\Program Files\Tailscale\tailscale.exe"; if (Test-Path $p) { $ts = $p } }
if (-not $ts) { Mal "Tailscale no esta instalado (winget install Tailscale.Tailscale)"; exit 1 }
$tsExe = if ($ts -is [string]) { $ts } else { $ts.Source }
$estado = & $tsExe status 2>&1 | Out-String
if ($estado -match $Nuc) { Ok "'$Nuc' aparece en tu red Tailscale" } else { Mal "'$Nuc' no aparece: ¿misma cuenta? ¿NUC encendida?" }

Write-Host "== Ruta y latencia =="
$ping = & $tsExe ping --c 5 --timeout 5s $Nuc 2>&1 | Out-String
if ($ping -match "pong") {
    Ok "la NUC responde"
    if ($ping -match "via DERP") { Aviso "va por relay (DERP): funciona, pero con mas latencia" }
    elseif ($ping -match "via \d") { Ok "conexion DIRECTA (la mejor)" }
    $ms = [regex]::Matches($ping, "in (\d+)ms") | ForEach-Object { [int]$_.Groups[1].Value }
    if ($ms.Count) {
        $prom = [math]::Round(($ms | Measure-Object -Average).Average)
        if ($prom -le 150) { Ok "latencia media ${prom} ms" } else { Aviso "latencia alta (${prom} ms): usar metas autonomas, no joystick" }
    }
} else { Mal "sin respuesta de $Nuc`n$ping" }

Write-Host "== Puertos =="
$r = Test-NetConnection -ComputerName $Nuc -Port 22 -WarningAction SilentlyContinue
if ($r.TcpTestSucceeded) { Ok "SSH (22) abierto" } else { Mal "SSH (22) cerrado" }
$r = Test-NetConnection -ComputerName $Nuc -Port 8765 -WarningAction SilentlyContinue
if ($r.TcpTestSucceeded) { Ok "foxglove (8765) abierto" } else { Mal "foxglove (8765) cerrado: ¿servicio amr-foxglove activo?" }

Write-Host "== Chequeo completo dentro de la NUC (por SSH) =="
Write-Host "  Ejecutando 09-chequeo-remoto.sh ..."
$flag = if ($ConRobot) { "--robot" } else { "" }
& ssh -o ConnectTimeout=10 "$Usuario@$Nuc" "bash ~/nuc/09-chequeo-remoto.sh $flag"
if ($LASTEXITCODE -ne 0) { Mal "el chequeo de la NUC reporto fallas (o no hay SSH)" }

Write-Host ""
if ($fallas -eq 0) { Write-Host "TODO LISTO" -ForegroundColor Green } else { Write-Host "$fallas FALLA(S): resolver antes de la demo" -ForegroundColor Red }
exit $fallas
