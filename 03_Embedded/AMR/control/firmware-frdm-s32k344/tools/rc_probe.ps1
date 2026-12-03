# Sonda de SOLO LECTURA al RoboClaw por USB: verifica el CRC real de cada respuesta.
param([string]$Port = "COM6", [byte]$Addr = 0x80)

function Crc16([int[]]$d) {
    $crc = 0
    foreach ($b in $d) {
        $crc = $crc -bxor (($b -band 0xFF) -shl 8)
        for ($i = 0; $i -lt 8; $i++) {
            if (($crc -band 0x8000) -ne 0) { $crc = (($crc -shl 1) -bxor 0x1021) -band 0xFFFF } else { $crc = ($crc -shl 1) -band 0xFFFF }
        }
    }
    return $crc
}
function Hex($a) { ($a | ForEach-Object { "{0:X2}" -f $_ }) -join " " }

# autoprueba del CRC: CRC-16/XMODEM de "123456789" = 0x31C3
$t = Crc16 ([int[]][char[]]"123456789")
"autoprueba CRC: 0x{0:X4} (esperado 0x31C3) {1}" -f $t, $(if ($t -eq 0x31C3) { "ok" } else { "MAL" })

$sp = New-Object System.IO.Ports.SerialPort $Port, 115200, 'None', 8, 'One'
$sp.ReadTimeout = 200; $sp.WriteTimeout = 500; $sp.DtrEnable = $true
try { $sp.Open() } catch { "NO PUDE ABRIR ${Port}: $($_.Exception.Message)"; exit 2 }

function Ask([byte]$cmd, [int]$ms = 600) {
    $sp.DiscardInBuffer()
    $sp.Write([byte[]]@($Addr, $cmd), 0, 2)
    $buf = New-Object System.Collections.Generic.List[int]
    $t0 = Get-Date; $last = Get-Date
    while (((Get-Date) - $t0).TotalMilliseconds -lt $ms) {
        $n = $sp.BytesToRead
        if ($n -gt 0) { for ($k = 0; $k -lt $n; $k++) { $buf.Add($sp.ReadByte()) }; $last = Get-Date }
        elseif ($buf.Count -gt 0 -and ((Get-Date) - $last).TotalMilliseconds -gt 80) { break }
        Start-Sleep -Milliseconds 5
    }
    return ,$buf.ToArray()
}

# version (21)
$r = Ask 21
"cmd 21 (version) bytes: $(Hex $r)"
if ($r.Length -ge 4) {
    $data = $r[0..($r.Length - 3)]
    $rx = ($r[$r.Length - 2] -shl 8) -bor $r[$r.Length - 1]
    $variantes = [ordered]@{
        "addr+cmd+datos(con NUL)" = (@([int]$Addr, 21) + $data)
        "datos solos"             = $data
        "addr+cmd+datos sin NUL"  = (@([int]$Addr, 21) + ($data | Where-Object { $true } | Select-Object -SkipLast 1))
        "sin addr+cmd, sin NUL"   = ($data | Select-Object -SkipLast 1)
    }
    foreach ($k in $variantes.Keys) { $c = Crc16 ([int[]]$variantes[$k]); "   CRC {0}: 0x{1:X4} {2}" -f $k, $c, $(if ($c -eq $rx) { "<== COINCIDE" } else { "" }) }
    "   CRC recibido: 0x{0:X4}" -f $rx
}

# bateria (24)
$r = Ask 24
$ok = $false
if ($r.Length -ge 4) { $c = Crc16 ([int[]](@([int]$Addr, 24) + $r[0..1])); $ok = ($c -eq (($r[2] -shl 8) -bor $r[3])) }
"cmd 24 (bateria) bytes: $(Hex $r)  -> {0:N1} V   CRC {1}" -f ((($r[0] -shl 8) -bor $r[1]) / 10.0), $(if ($ok) { "ok" } else { "MALO" })

# encoders (16 y 17)
foreach ($m in 16, 17) {
    $r = Ask $m
    $ok = $false
    if ($r.Length -ge 7) { $c = Crc16 ([int[]](@([int]$Addr, $m) + $r[0..4])); $ok = ($c -eq (($r[5] -shl 8) -bor $r[6])) }
    $cnt = if ($r.Length -ge 4) { [int32](([uint32]$r[0] -shl 24) -bor ([uint32]$r[1] -shl 16) -bor ([uint32]$r[2] -shl 8) -bor [uint32]$r[3]) } else { "?" }
    "cmd $m (encoder) bytes: $(Hex $r)  -> cuentas=$cnt  CRC $(if ($ok) { 'ok' } else { 'MALO' })"
}
$sp.Close()
