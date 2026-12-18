# Instalador de DS4 Wireless Audio (lo ejecuta Instalar.bat).
# Copia el programa a %LOCALAPPDATA%\Programs, crea accesos directos, lo registra en "Aplicaciones
# instaladas" de Windows e instala VB-Cable si falta. Anota en instalacion.json lo que cambió, para
# que el desinstalador deje el PC como estaba.
# -Prueba: instala en una carpeta temporal, sin tocar el escritorio, el registro ni VB-Cable.
param([switch]$Prueba)
$ErrorActionPreference = 'Stop'
$app = 'DS4WirelessAudio'
$src = Join-Path $PSScriptRoot $app
if ($Prueba) {
    $base = Join-Path $env:TEMP 'DS4WA_prueba'
    $dst = Join-Path $base "Programs\$app"
    $linkDirs = @((Join-Path $base 'Escritorio'), (Join-Path $base 'Programas'))
    $regKey = "HKCU:\Software\DS4WA_prueba\Uninstall\$app"
} else {
    $dst = Join-Path $env:LOCALAPPDATA "Programs\$app"
    $linkDirs = @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))
    $regKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\$app"
}
$exe = Join-Path $dst "$app.exe"
$marker = Join-Path $dst 'instalacion.json'

function Paso($t) { Write-Host ''; Write-Host "== $t" -ForegroundColor Cyan }
function Fin($code) { Write-Host ''; if (-not $Prueba) { Read-Host 'Pulsa Enter para cerrar' }; exit $code }
function Tiene-VBCable { [bool](Get-CimInstance Win32_SoundDevice | Where-Object { $_.Name -match 'VB-Audio Virtual Cable' }) }

try { $Host.UI.RawUI.WindowTitle = 'Instalador de DS4 Wireless Audio' } catch { }
Write-Host 'DS4 Wireless Audio: audio y micrófono del DualShock 4 por Bluetooth' -ForegroundColor Green
if ($Prueba) { Write-Host "(modo prueba: $base)" -ForegroundColor DarkGray }

if (-not (Test-Path (Join-Path $src "$app.exe"))) {
    Write-Host "No encuentro la carpeta '$app' junto a este instalador. Descomprime todo el .zip antes de instalar." -ForegroundColor Red
    Fin 1
}

# Lo que ya hizo una instalación anterior (al reinstalar no hay que olvidar que VB-Cable lo pusimos nosotros).
$info = [ordered]@{ version = '1.0'; fecha = (Get-Date -Format 'yyyy-MM-dd HH:mm'); vbcable_instalado_por_nosotros = $false }
if (Test-Path $marker) {
    try { $old = Get-Content $marker -Raw | ConvertFrom-Json; $info.vbcable_instalado_por_nosotros = [bool]$old.vbcable_instalado_por_nosotros } catch { }
}
$vbSetupGuardado = $null
if ($info.vbcable_instalado_por_nosotros -and (Test-Path (Join-Path $dst 'vbcable'))) {
    $vbSetupGuardado = Join-Path $env:TEMP 'DS4WA_vbcable_guardado'
    if (Test-Path $vbSetupGuardado) { Remove-Item $vbSetupGuardado -Recurse -Force }
    Copy-Item (Join-Path $dst 'vbcable') $vbSetupGuardado -Recurse
}

# 1. Programa
Paso '1/4 Copiando el programa'
if (-not $Prueba) { Get-Process $app -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue }
Start-Sleep -Milliseconds 500
if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
Copy-Item $src $dst -Recurse
Copy-Item (Join-Path $PSScriptRoot 'desinstalar.ps1') $dst
if ($vbSetupGuardado) { Copy-Item $vbSetupGuardado (Join-Path $dst 'vbcable') -Recurse }
Get-ChildItem $dst -Recurse -File | Unblock-File      # quitar la marca de "descargado de Internet"
Write-Host "Instalado en $dst"

# 2. Accesos directos
Paso '2/4 Creando accesos directos'
$shell = New-Object -ComObject WScript.Shell
foreach ($dir in $linkDirs) {
    New-Item -ItemType Directory -Force $dir | Out-Null
    $l = Join-Path $dir 'DS4 Wireless Audio.lnk'
    $s = $shell.CreateShortcut($l)
    $s.TargetPath = $exe
    $s.WorkingDirectory = $dst
    $s.IconLocation = "$exe,0"
    $s.Description = 'Audio y micrófono del DS4 por Bluetooth'
    $s.Save()
    Write-Host "  $l"
}

# 3. VB-Cable (cable de audio virtual: Windows manda el sonido ahí y el programa lo pasa al control)
Paso '3/4 VB-Cable'
$reiniciar = $false
if (Tiene-VBCable) {
    if ($info.vbcable_instalado_por_nosotros) { Write-Host 'VB-Cable instalado (por una instalación anterior de DS4 Wireless Audio).' }
    else { Write-Host 'VB-Cable ya estaba instalado: se deja como está (el desinstalador no lo quitará).' }
} elseif ($Prueba) {
    Write-Host 'Falta VB-Cable (en modo prueba no se instala).'
} else {
    Write-Host 'Falta VB-Cable. Lo descargo de la página oficial (vb-audio.com)...'
    $tmp = Join-Path $env:TEMP 'DS4WirelessAudio_vbcable'
    if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
    New-Item -ItemType Directory -Force $tmp | Out-Null
    $zip = Join-Path $tmp 'vbcable.zip'
    $ok = $false
    foreach ($v in 46, 45, 43) {
        try {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest "https://download.vb-audio.com/Download_CABLE/VBCABLE_Driver_Pack$v.zip" -OutFile $zip -UseBasicParsing
            if ((Get-Item $zip).Length -gt 100KB) { $ok = $true; break }
        } catch { }
    }
    if (-not $ok) {
        Write-Host 'No pude descargar VB-Cable. Descárgalo a mano desde https://vb-audio.com/Cable/ e instálalo' -ForegroundColor Yellow
        Write-Host '(clic derecho en VBCABLE_Setup_x64.exe > Ejecutar como administrador > Install Driver).' -ForegroundColor Yellow
    } else {
        $pack = Join-Path $tmp 'pack'
        Expand-Archive $zip $pack -Force
        $setup = if ([Environment]::Is64BitOperatingSystem) { 'VBCABLE_Setup_x64.exe' } else { 'VBCABLE_Setup.exe' }
        Write-Host ''
        Write-Host 'Se abrirá el instalador de VB-Cable (pide permiso de administrador).' -ForegroundColor Yellow
        Write-Host 'Pulsa "Install Driver" y luego cierra esa ventana.' -ForegroundColor Yellow
        try { Start-Process (Join-Path $pack $setup) -Verb RunAs -Wait } catch { Write-Host 'Se canceló la instalación de VB-Cable.' -ForegroundColor Yellow }
        Start-Sleep -Seconds 2
        if (Tiene-VBCable) {
            Write-Host 'VB-Cable instalado.' -ForegroundColor Green
            $info.vbcable_instalado_por_nosotros = $true
            Copy-Item $pack (Join-Path $dst 'vbcable') -Recurse   # el desinstalador lo usa para quitarlo
            $reiniciar = $true
        } else {
            Write-Host 'VB-Cable no quedó instalado. Puedes volver a ejecutar Instalar.bat.' -ForegroundColor Yellow
        }
    }
}

# 4. Registro en "Aplicaciones instaladas" (para poder desinstalar desde Configuración de Windows)
Paso '4/4 Registrando en Aplicaciones instaladas'
$info | ConvertTo-Json | Set-Content $marker -Encoding UTF8
$size = [int]((Get-ChildItem $dst -Recurse -File | Measure-Object Length -Sum).Sum / 1KB)
New-Item -Force $regKey | Out-Null
$uninst = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$(Join-Path $dst 'desinstalar.ps1')`""
$props = @{ DisplayName = 'DS4 Wireless Audio'; DisplayVersion = $info.version; Publisher = 'DS4 Wireless Audio';
            DisplayIcon = "$exe,0"; InstallLocation = $dst; UninstallString = $uninst; QuietUninstallString = $uninst }
foreach ($k in $props.Keys) { New-ItemProperty -Path $regKey -Name $k -Value $props[$k] -PropertyType String -Force | Out-Null }
foreach ($k in 'NoModify', 'NoRepair') { New-ItemProperty -Path $regKey -Name $k -Value 1 -PropertyType DWord -Force | Out-Null }
New-ItemProperty -Path $regKey -Name EstimatedSize -Value $size -PropertyType DWord -Force | Out-Null
Write-Host 'Aparece en Configuración > Aplicaciones > Aplicaciones instaladas.'

Write-Host ''
Write-Host 'Listo.' -ForegroundColor Green
if ($reiniciar) {
    Write-Host 'Reinicia el PC antes de abrir DS4 Wireless Audio (VB-Cable lo necesita).' -ForegroundColor Yellow
} elseif (-not $Prueba) {
    $r = Read-Host '¿Abrir DS4 Wireless Audio ahora? (S/N)'
    if ($r -match '^[sS]') { Start-Process $exe -WorkingDirectory $dst }
}
Write-Host ''
Write-Host 'Uso: conecta el DS4 por Bluetooth y abre "DS4 Wireless Audio" desde el escritorio.'
Write-Host 'Aparece un ícono junto al reloj (gris = esperando el control, verde = enviando audio).'
Fin 0
