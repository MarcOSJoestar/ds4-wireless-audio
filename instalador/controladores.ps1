# Controladores de terceros para DS4 Wireless Audio (lo usa el instalador DS4WirelessAudio_Setup.exe).
#   tiene-vbcable          -> sale con 0 si VB-Cable está instalado, 1 si no.
#   vbcable  -App <dir>    -> descarga VB-Cable de vb-audio.com, revisa su firma y abre su instalador.
#   hificable -App <dir>   -> (opcional) descarga Hi-Fi Cable de vb-audio.com, revisa su firma y abre su instalador.
#   vigembus -App <dir>    -> instala ViGEmBus (viene dentro del programa), revisa su firma antes.
#   quitar   -App <dir>    -> al desinstalar: quita VB-Cable, Hi-Fi Cable y ViGEmBus SOLO si los instaló este instalador.
# Códigos de salida de vbcable / hificable / vigembus: 0 instalado ahora, 1 ya estaba, 2 no se pudo descargar,
#   3 firma no válida (no se instala), 4 no quedó instalado (cancelado o falló).
# Anota en <dir>\instalacion.json lo que instaló, para que el desinstalador deje el PC como estaba.
param([Parameter(Position = 0)][string]$Accion, [string]$App)
$ErrorActionPreference = 'Stop'

# Firmas esperadas (certificado de cada autor). Si no coincide, no se ejecuta nada.
$FIRMA_VBCABLE = 'CN=BUREL VINCENT'                        # VB-Audio Software (Vincent Burel)
$FIRMA_VIGEM = 'CN=Nefarius Software Solutions'            # ViGEmBus
$FIRMA_HIFI = 'CN=Vincent Burel'                           # Hi-Fi Cable (VB-Audio, certificado de desarrollador)
$URL_HIFI = 'https://download.vb-audio.com/Download_CABLE/HiFiCableAsioBridgeSetup_v1007.zip'

function Tiene-VBCable { [bool](Get-CimInstance Win32_SoundDevice | Where-Object { $_.Name -match 'VB-Audio Virtual Cable' }) }
function Tiene-ViGEm { Test-Path 'HKLM:\SYSTEM\CurrentControlSet\Services\ViGEmBus' }
function Tiene-HiFi { [bool](Get-CimInstance Win32_SoundDevice | Where-Object { $_.Name -match 'VB-Audio Hi-Fi Cable' }) }

function Firma-Ok($archivo, $quien) {
    $s = Get-AuthenticodeSignature $archivo
    return ($s.Status -eq 'Valid') -and $s.SignerCertificate -and $s.SignerCertificate.Subject.StartsWith($quien)
}

function Leer-Info {
    $m = Join-Path $App 'instalacion.json'
    $info = [ordered]@{ vbcable_instalado_por_nosotros = $false; vigembus_instalado_por_nosotros = $false
                        hificable_instalado_por_nosotros = $false }
    if (Test-Path $m) {
        try {
            $old = Get-Content $m -Raw | ConvertFrom-Json
            $info.vbcable_instalado_por_nosotros = [bool]$old.vbcable_instalado_por_nosotros
            $info.vigembus_instalado_por_nosotros = [bool]$old.vigembus_instalado_por_nosotros
            $info.hificable_instalado_por_nosotros = [bool]$old.hificable_instalado_por_nosotros
        } catch { }
    }
    return $info
}

function Guardar-Info($info) {
    $info | ConvertTo-Json | Set-Content (Join-Path $App 'instalacion.json') -Encoding UTF8
}

switch ($Accion) {
    'tiene-vbcable' { if (Tiene-VBCable) { exit 0 } else { exit 1 } }

    'vbcable' {
        if (Tiene-VBCable) { exit 1 }
        $tmp = Join-Path $env:TEMP 'DS4WirelessAudio_vbcable'
        if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
        New-Item -ItemType Directory -Force $tmp | Out-Null
        $zip = Join-Path $tmp 'vbcable.zip'
        $ok = $false
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        foreach ($v in 46, 45, 43) {
            try {
                Invoke-WebRequest "https://download.vb-audio.com/Download_CABLE/VBCABLE_Driver_Pack$v.zip" -OutFile $zip -UseBasicParsing
                if ((Get-Item $zip).Length -gt 100KB) { $ok = $true; break }
            } catch { }
        }
        if (-not $ok) { exit 2 }
        $pack = Join-Path $tmp 'pack'
        try { Expand-Archive $zip $pack -Force } catch { exit 2 }
        $setup = Join-Path $pack $(if ([Environment]::Is64BitOperatingSystem) { 'VBCABLE_Setup_x64.exe' } else { 'VBCABLE_Setup.exe' })
        if (-not (Test-Path $setup)) { exit 2 }
        if (-not (Firma-Ok $setup $FIRMA_VBCABLE)) { Remove-Item $tmp -Recurse -Force; exit 3 }
        try { Start-Process $setup -Verb RunAs -Wait } catch { }
        Start-Sleep -Seconds 2
        if (-not (Tiene-VBCable)) { exit 4 }
        $info = Leer-Info
        $info.vbcable_instalado_por_nosotros = $true
        $dst = Join-Path $App 'vbcable'                    # el desinstalador lo usa para quitarlo
        if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
        Copy-Item $pack $dst -Recurse
        Guardar-Info $info
        Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
        exit 0
    }

    'hificable' {
        if (Tiene-HiFi) { exit 1 }
        $tmp = Join-Path $env:TEMP 'DS4WirelessAudio_hificable'
        if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
        New-Item -ItemType Directory -Force $tmp | Out-Null
        $zip = Join-Path $tmp 'hificable.zip'
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        try { Invoke-WebRequest $URL_HIFI -OutFile $zip -UseBasicParsing } catch { exit 2 }
        if ((Get-Item $zip).Length -lt 100KB) { exit 2 }
        $pack = Join-Path $tmp 'pack'
        try { Expand-Archive $zip $pack -Force } catch { exit 2 }
        $setup = Join-Path $pack 'HiFiCableAsioBridgeSetup.exe'
        if (-not (Test-Path $setup)) { exit 2 }
        if (-not (Firma-Ok $setup $FIRMA_HIFI)) { Remove-Item $tmp -Recurse -Force; exit 3 }
        try { Start-Process $setup -Verb RunAs -Wait } catch { }
        Start-Sleep -Seconds 2
        if (-not (Tiene-HiFi)) { exit 4 }
        $info = Leer-Info
        $info.hificable_instalado_por_nosotros = $true
        Guardar-Info $info
        Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
        exit 0
    }

    'vigembus' {
        if (Tiene-ViGEm) { exit 1 }
        $msi = Join-Path $App '_internal\vgamepad\win\vigem\install\x64\ViGEmBusSetup_x64.msi'
        if (-not (Test-Path $msi)) { exit 4 }
        if (-not (Firma-Ok $msi $FIRMA_VIGEM)) { exit 3 }
        try { Start-Process msiexec.exe -ArgumentList "/i `"$msi`" /passive /norestart" -Verb RunAs -Wait } catch { }
        Start-Sleep -Seconds 2
        if (-not (Tiene-ViGEm)) { exit 4 }
        $info = Leer-Info
        $info.vigembus_instalado_por_nosotros = $true
        Guardar-Info $info
        exit 0
    }

    'quitar' {
        $info = Leer-Info
        $reiniciar = $false
        Add-Type -AssemblyName System.Windows.Forms
        if ($info.vbcable_instalado_por_nosotros -and (Tiene-VBCable)) {
            $setupDir = Join-Path $App 'vbcable'
            $setup = Join-Path $setupDir $(if ([Environment]::Is64BitOperatingSystem) { 'VBCABLE_Setup_x64.exe' } else { 'VBCABLE_Setup.exe' })
            if ((Test-Path $setup) -and (Firma-Ok $setup $FIRMA_VBCABLE)) {
                [void][Windows.Forms.MessageBox]::Show(
                    "VB-Cable lo instaló DS4 Wireless Audio, así que también se quita.`n`nSe abrirá su ventana (pide permiso de administrador): pulsa `"Remove Driver`" y ciérrala.",
                    'Desinstalar DS4 Wireless Audio', 'OK', 'Information')
                try { Start-Process $setup -Verb RunAs -Wait } catch { }
                Start-Sleep -Seconds 2
                if (-not (Tiene-VBCable)) { $reiniciar = $true }
            }
        }
        if ($info.hificable_instalado_por_nosotros -and (Tiene-HiFi)) {
            # Su propio instalador (anotado en Aplicaciones instaladas) es también el desinstalador.
            $hifiApp = Get-ChildItem 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',
                                     'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall' -ErrorAction SilentlyContinue |
                ForEach-Object { Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue } |
                Where-Object { $_.DisplayName -match 'Hi-Fi Cable' } | Select-Object -First 1
            $setup = if ($hifiApp) { $hifiApp.UninstallString.Trim('"') }
            if ($setup -and (Test-Path $setup) -and (Firma-Ok $setup $FIRMA_HIFI)) {
                [void][Windows.Forms.MessageBox]::Show(
                    "Hi-Fi Cable lo instaló DS4 Wireless Audio, así que también se quita.`n`nSe abrirá su ventana (pide permiso de administrador): pulsa `"Remove`" y ciérrala.",
                    'Desinstalar DS4 Wireless Audio', 'OK', 'Information')
                try { Start-Process $setup -Verb RunAs -Wait } catch { }
                Start-Sleep -Seconds 2
                if (-not (Tiene-HiFi)) { $reiniciar = $true }
            }
        }
        if ($info.vigembus_instalado_por_nosotros -and (Tiene-ViGEm)) {
            $vigemApp = Get-ChildItem 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',
                                      'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall' -ErrorAction SilentlyContinue |
                Where-Object { (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).DisplayName -match 'ViGEm Bus' } |
                Select-Object -First 1
            if ($vigemApp) {
                try { Start-Process msiexec.exe -ArgumentList "/x $($vigemApp.PSChildName) /passive /norestart" -Verb RunAs -Wait } catch { }
                Start-Sleep -Seconds 2
                if (-not (Tiene-ViGEm)) { $reiniciar = $true }
            }
        }
        if ($reiniciar) { Set-Content (Join-Path $env:TEMP 'DS4WA_reiniciar.txt') '1' }
        exit 0
    }

    default { Write-Host 'Uso: controladores.ps1 tiene-vbcable | vbcable | hificable | vigembus | quitar -App <carpeta>'; exit 64 }
}
