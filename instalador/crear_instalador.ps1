# Arma el instalador DS4WirelessAudio_Setup.exe (asistente de Inno Setup).
# Uso (desde la carpeta del proyecto):  powershell -ExecutionPolicy Bypass -File instalador\crear_instalador.ps1
#   -Salida "instalador v2"  para armarlo en otra carpeta del proyecto (por defecto, instalador_salida).
#   -Prueba                  arma además DS4WirelessAudio_Setup_PRUEBA.exe (instala en %TEMP%, sin tocar nada real).
param([string]$Salida = 'instalador_salida', [switch]$Prueba)
# Requiere: Python con los paquetes de requirements-build.txt (pip install -r requirements-build.txt), ffmpeg (winget install Gyan.FFmpeg)
# e Inno Setup 6 (winget install JRSoftware.InnoSetup).
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$src = Join-Path $root 'src'          # código de la app
$img = Join-Path $src 'imagenes'
$out = Join-Path $root $Salida
$build = Join-Path $out 'build'
Set-Location $src

$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
          "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "No encuentro Inno Setup 6 (winget install JRSoftware.InnoSetup)" }

$ffmpeg = python -c "import ds4_audio; print(ds4_audio.find_ffmpeg())"
if (-not (Test-Path $ffmpeg)) { throw "No encuentro ffmpeg" }
Write-Host "ffmpeg: $ffmpeg"

New-Item -ItemType Directory -Force $build | Out-Null
$ico = Join-Path $build 'ds4.ico'
# Ícono del .exe y los accesos directos: el pixel art (32×32) agrandado sin suavizar.
python -c "import sys; from PIL import Image; im = Image.open(sys.argv[2]).convert('RGBA'); big = im.resize((256, 256), Image.NEAREST); big.save(sys.argv[1], sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])" $ico (Join-Path $img 'iconoDS4wireless.png')

# Fecha de la última modificación para «Acerca de» (en el exe no hay git): la del último commit.
$fecha = git log -1 --format=%cs
if (-not $fecha) { $fecha = Get-Date -Format 'yyyy-MM-dd' }
[IO.File]::WriteAllText((Join-Path $src '_build_info.py'), "DATE = `"$fecha`"`n")
Write-Host "Fecha de la versión: $fecha"

# Nombre y versión dentro del .exe (Windows los muestra en avisos, Administrador de tareas y Propiedades).
$ver = (python -c "import ds4_version as v; print(v.VERSION)").Trim()
$n = ($ver.Split('.') + @('0', '0', '0'))[0..3] -join ', '
$verFile = Join-Path $build 'version_info.txt'
[IO.File]::WriteAllText($verFile, @"
VSVersionInfo(
  ffi=FixedFileInfo(filevers=($n), prodvers=($n)),
  kids=[StringFileInfo([StringTable('040A04B0', [
    StringStruct('FileDescription', 'DS4 Wireless Audio'),
    StringStruct('ProductName', 'DS4 Wireless Audio'),
    StringStruct('CompanyName', 'MarcOSJoestar'),
    StringStruct('FileVersion', '$ver'),
    StringStruct('ProductVersion', '$ver'),
    StringStruct('LegalCopyright', 'MIT License - MarcOSJoestar'),
    StringStruct('OriginalFilename', 'DS4WirelessAudio.exe')])]),
    VarFileInfo([VarStruct('Translation', [0x040A, 1200])])]
)
"@, (New-Object Text.UTF8Encoding $false))

python -m PyInstaller --noconfirm --clean --windowed --name DS4WirelessAudio --icon $ico --version-file $verFile `
    --collect-all soundcard --hidden-import pystray._win32 --collect-submodules idiomas --collect-all vgamepad `
    --add-binary "$ffmpeg;." `
    --add-data "$(Join-Path $img 'ds4.png');imagenes" --add-data "$(Join-Path $img 'xbox.png');imagenes" `
    --add-data "$(Join-Path $img 'donar_qr.png');imagenes" --add-data "$(Join-Path $img 'iconoDS4wireless.png');imagenes" `
    --distpath (Join-Path $build 'dist') --workpath (Join-Path $build 'work') --specpath $build `
    ds4_app.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falló" }

# Asistente de instalación (Inno Setup): un solo .exe con todo adentro.
$dist = Join-Path $build 'dist\DS4WirelessAudio'
$iss = Join-Path $PSScriptRoot 'DS4WirelessAudio.iss'
# Imágenes del asistente con el ícono (pixel art agrandado sin suavizar): grande a la izquierda, chica arriba.
$imgG = Join-Path $build 'asistente_grande.bmp'; $imgC = Join-Path $build 'asistente_chica.bmp'
python -c "import sys; from PIL import Image; ic = Image.open(sys.argv[1]).convert('RGBA'); g = Image.new('RGB', (164, 314), (0, 0, 0)); big = ic.resize((128, 128), Image.NEAREST); g.paste(big, (18, 93), big); g.save(sys.argv[2]); c = Image.new('RGB', (64, 64), (255, 255, 255)); s = ic.resize((64, 64), Image.NEAREST); c.paste(s, (0, 0), s); c.save(sys.argv[3])" (Join-Path $img 'iconoDS4wireless.png') $imgG $imgC
$isccArgs = @("/DAppVer=$ver", "/DDist=$dist", "/DIcono=$ico", "/DImagenGrande=$imgG", "/DImagenChica=$imgC", "/O$out", '/Q')
& $iscc @isccArgs $iss
if ($LASTEXITCODE -ne 0) { throw "Inno Setup falló" }
if ($Prueba) {
    & $iscc @isccArgs '/DPrueba' $iss
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup (prueba) falló" }
}
$setup = Join-Path $out 'DS4WirelessAudio_Setup.exe'
Write-Host ("Listo: {0} ({1:N0} MB)" -f $setup, ((Get-Item $setup).Length / 1MB))
