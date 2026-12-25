# Arma la carpeta del instalador y el .zip para compartir.
# Uso (desde la carpeta del proyecto):  powershell -ExecutionPolicy Bypass -File instalador\crear_instalador.ps1
#   -Salida "instalador v2"  para armarlo en otra carpeta del proyecto (por defecto, instalador_salida).
param([string]$Salida = 'instalador_salida')
# Requiere: Python con los paquetes del proyecto + pyinstaller, y ffmpeg (winget install Gyan.FFmpeg).
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$out = Join-Path $root $Salida
$build = Join-Path $out 'build'
$pkg = Join-Path $out 'DS4WirelessAudio_Instalador'
Set-Location $root

$ffmpeg = python -c "import ds4_audio; print(ds4_audio.find_ffmpeg())"
if (-not (Test-Path $ffmpeg)) { throw "No encuentro ffmpeg" }
Write-Host "ffmpeg: $ffmpeg"

New-Item -ItemType Directory -Force $build | Out-Null
$ico = Join-Path $build 'ds4.ico'
# Ícono del .exe y los accesos directos: el pixel art (32×32) agrandado sin suavizar.
python -c "import sys; from PIL import Image; im = Image.open(sys.argv[2]).convert('RGBA'); big = im.resize((256, 256), Image.NEAREST); big.save(sys.argv[1], sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])" $ico (Join-Path $root 'iconoDS4wireless.png')

# Fecha de la última modificación para «Acerca de» (en el exe no hay git): la del último commit.
$fecha = git log -1 --format=%cs
if (-not $fecha) { $fecha = Get-Date -Format 'yyyy-MM-dd' }
[IO.File]::WriteAllText((Join-Path $root '_build_info.py'), "DATE = `"$fecha`"`n")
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
    --add-data "$(Join-Path $root 'ds4.png');." --add-data "$(Join-Path $root 'xbox.png');." `
    --add-data "$(Join-Path $root 'donar_qr.png');." --add-data "$(Join-Path $root 'iconoDS4wireless.png');." `
    --distpath (Join-Path $build 'dist') --workpath (Join-Path $build 'work') --specpath $build `
    ds4_app.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falló" }

if (Test-Path $pkg) { Remove-Item $pkg -Recurse -Force }
New-Item -ItemType Directory -Force $pkg | Out-Null
Copy-Item (Join-Path $build 'dist\DS4WirelessAudio') $pkg -Recurse
foreach ($f in 'Instalar.bat', 'Desinstalar.bat', 'instalar.ps1', 'desinstalar.ps1', 'LEEME.txt') {
    Copy-Item (Join-Path $PSScriptRoot $f) $pkg
}
Copy-Item (Join-Path $root 'LICENSE') (Join-Path $pkg 'LICENCIA.txt')
$zip = "$pkg.zip"
if (Test-Path $zip) { Remove-Item $zip -Force }
Compress-Archive -Path "$pkg\*" -DestinationPath $zip -CompressionLevel Optimal
Write-Host ("Listo: {0} ({1:N0} MB)" -f $zip, ((Get-Item $zip).Length / 1MB))
