# Desinstalador de DS4 Wireless Audio: deja el PC como estaba antes de instalarlo.
#  - Cierra el programa y vuelve a la salida de sonido de Windows que había antes.
#  - Borra el programa, sus accesos directos (escritorio, menú Inicio, inicio con Windows),
#    la configuración y los registros, y la entrada de "Aplicaciones instaladas".
#  - Quita VB-Cable y ViGEmBus SOLO si los instaló el instalador de DS4 Wireless Audio (si ya estaban, se dejan).
# -Prueba: desinstala la instalación de prueba (carpeta temporal), sin tocar nada real.
param([switch]$Prueba)
$app = 'DS4WirelessAudio'
if ($Prueba) {
    $base = Join-Path $env:TEMP 'DS4WA_prueba'
    $dst = Join-Path $base "Programs\$app"
    $links = @((Join-Path $base 'Escritorio\DS4 Wireless Audio.lnk'), (Join-Path $base 'Programas\DS4 Wireless Audio.lnk'))
    $regKey = "HKCU:\Software\DS4WA_prueba\Uninstall\$app"
    $cfg = Join-Path $base 'DS4Audio'
} else {
    $dst = Join-Path $env:LOCALAPPDATA "Programs\$app"
    $links = @(
        (Join-Path ([Environment]::GetFolderPath('Desktop')) 'DS4 Wireless Audio.lnk'),
        (Join-Path ([Environment]::GetFolderPath('Programs')) 'DS4 Wireless Audio.lnk'),
        (Join-Path ([Environment]::GetFolderPath('Startup')) 'DS4 Wireless Audio.lnk')
    )
    $regKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\$app"
    $cfg = Join-Path $env:LOCALAPPDATA 'DS4Audio'
}
$exe = Join-Path $dst "$app.exe"
function Tiene-ViGEm { Test-Path 'HKLM:\SYSTEM\CurrentControlSet\Services\ViGEmBus' }
function Tiene-VBCable { [bool](Get-CimInstance Win32_SoundDevice | Where-Object { $_.Name -match 'VB-Audio Virtual Cable' }) }

try { $Host.UI.RawUI.WindowTitle = 'Desinstalar DS4 Wireless Audio' } catch { }
Write-Host 'Desinstalando DS4 Wireless Audio...' -ForegroundColor Cyan
Set-Location $env:TEMP          # no quedar "dentro" de la carpeta que se va a borrar

$info = $null
$marker = Join-Path $dst 'instalacion.json'
if (Test-Path $marker) { try { $info = Get-Content $marker -Raw | ConvertFrom-Json } catch { } }

# 1. Cerrar el programa y restaurar la salida de sonido y la luz del control
if (-not $Prueba) {
    if (Get-Process $app -ErrorAction SilentlyContinue) {
        Write-Host 'Cerrando DS4 Wireless Audio...'
        Get-Process $app -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 1
    }
    if (Test-Path $exe) {
        Start-Process $exe -ArgumentList 'restaurar' -Wait -WindowStyle Hidden
        Write-Host 'Salida de sonido de Windows restaurada.'
    }
}

# 2. Accesos directos, configuración y registro de Windows
foreach ($l in $links) { if (Test-Path $l) { Remove-Item $l -Force; Write-Host "Borrado: $l" } }
if (Test-Path $cfg) { Remove-Item $cfg -Recurse -Force; Write-Host 'Configuración y registros borrados.' }
if (Test-Path $regKey) { Remove-Item $regKey -Recurse -Force; Write-Host 'Quitado de Aplicaciones instaladas.' }
if (-not $Prueba) {     # nombre de la app en los avisos de Windows (lo crea la app al abrirse)
    Remove-Item 'HKCU:\Software\Classes\AppUserModelId\MarcOSJoestar.DS4WirelessAudio' -Recurse -Force -ErrorAction SilentlyContinue
}

# 3. VB-Cable: solo si lo instalamos nosotros
$reiniciar = $false
if ($info -and $info.vbcable_instalado_por_nosotros) {
    $setupDir = Join-Path $dst 'vbcable'
    $setup = Join-Path $setupDir $(if ([Environment]::Is64BitOperatingSystem) { 'VBCABLE_Setup_x64.exe' } else { 'VBCABLE_Setup.exe' })
    if ($Prueba) {
        Write-Host 'VB-Cable lo instaló el instalador: aquí se abriría su desinstalador (modo prueba: no).'
    } elseif ((Test-Path $setup) -and (Tiene-VBCable)) {
        Write-Host ''
        Write-Host 'VB-Cable lo instaló DS4 Wireless Audio, así que también se quita.' -ForegroundColor Yellow
        Write-Host 'Se abrirá su instalador (pide permiso de administrador): pulsa "Remove Driver" y cierra esa ventana.' -ForegroundColor Yellow
        try { Start-Process $setup -Verb RunAs -Wait } catch { Write-Host 'Se canceló: VB-Cable sigue instalado.' -ForegroundColor Yellow }
        Start-Sleep -Seconds 2
        if (-not (Tiene-VBCable)) { Write-Host 'VB-Cable quitado.' -ForegroundColor Green; $reiniciar = $true }
    } elseif (Tiene-VBCable) {
        Write-Host 'No encuentro el instalador de VB-Cable para quitarlo: hazlo desde https://vb-audio.com/Cable/ (Remove Driver).' -ForegroundColor Yellow
    }
} else {
    Write-Host 'VB-Cable ya estaba antes de instalar DS4 Wireless Audio (o no se instaló): se deja como está.'
}

# 3b. ViGEmBus (control de Xbox): solo si lo instalamos nosotros. Si DS4Windows u otro programa lo usa, se deja.
if ($info -and $info.vigembus_instalado_por_nosotros) {
    # Por su código de producto (el que figura en Aplicaciones instaladas), sirva o no el .msi que trajimos.
    $vigemApp = Get-ChildItem 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',
                              'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall' -ErrorAction SilentlyContinue |
        Where-Object { (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).DisplayName -match 'ViGEm Bus' } |
        Select-Object -First 1
    if ($Prueba) {
        Write-Host 'ViGEmBus lo instaló el instalador: aquí se quitaría (modo prueba: no).'
    } elseif ($vigemApp -and (Tiene-ViGEm)) {
        Write-Host 'ViGEmBus lo instaló DS4 Wireless Audio, así que también se quita (pide permiso de administrador).' -ForegroundColor Yellow
        try { Start-Process msiexec.exe -ArgumentList "/x $($vigemApp.PSChildName) /passive /norestart" -Verb RunAs -Wait } catch { Write-Host 'Se canceló: ViGEmBus sigue instalado.' -ForegroundColor Yellow }
        Start-Sleep -Seconds 2
        if (-not (Tiene-ViGEm)) { Write-Host 'ViGEmBus quitado.' -ForegroundColor Green; $reiniciar = $true }
    } elseif (Tiene-ViGEm) {
        Write-Host 'No encuentro el instalador de ViGEmBus para quitarlo: hazlo desde Configuración > Aplicaciones.' -ForegroundColor Yellow
    }
} else {
    Write-Host 'ViGEmBus no lo instaló DS4 Wireless Audio: se deja como está.'
}

# 4. El programa
if (Test-Path $dst) {
    Remove-Item $dst -Recurse -Force -ErrorAction SilentlyContinue
    if (Test-Path $dst) { Start-Sleep -Seconds 2; Remove-Item $dst -Recurse -Force -ErrorAction SilentlyContinue }
    if (Test-Path $dst) { Write-Host "No pude borrar $dst del todo; bórrala a mano." -ForegroundColor Yellow }
    else { Write-Host 'Programa borrado.' }
}
if ($Prueba -and (Test-Path $base)) { Remove-Item $base -Recurse -Force }
if ($Prueba) { Remove-Item 'HKCU:\Software\DS4WA_prueba' -Recurse -Force -ErrorAction SilentlyContinue }

Write-Host ''
Write-Host 'Listo: DS4 Wireless Audio quedó desinstalado.' -ForegroundColor Green
if ($reiniciar) { Write-Host 'Reinicia el PC para terminar de quitar los controladores.' -ForegroundColor Yellow }
if (-not $Prueba) { Read-Host 'Pulsa Enter para cerrar' }
