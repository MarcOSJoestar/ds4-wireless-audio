; Instalador de DS4 Wireless Audio (Inno Setup 6). Lo compila crear_instalador.ps1:
;   ISCC /DAppVer=2.0.1 /DDist=<carpeta del programa> /DIcono=<ds4.ico> [/DPrueba] DS4WirelessAudio.iss
; Pasos: bienvenida, requisitos, términos (hay que aceptarlos), carpeta, opciones, instalar y finalizar.
; /DPrueba: instalador de prueba. Instala en %TEMP%\DS4WA_prueba sin accesos directos, sin registro de
; Windows, sin controladores, y su desinstalador no toca la configuración ni la salida de sonido.

#ifndef AppVer
  #error Falta /DAppVer
#endif
#define AppName "DS4 Wireless Audio"
#define AppExe "DS4WirelessAudio.exe"
#define AumId "MarcOSJoestar.DS4WirelessAudio"

[Setup]
#ifdef Prueba
AppId=DS4WA_prueba
DefaultDirName={%TEMP}\DS4WA_prueba\Programs\DS4WirelessAudio
CreateUninstallRegKey=no
OutputBaseFilename=DS4WirelessAudio_Setup_PRUEBA
#else
AppId={{5BF1AC2C-0248-4415-AF1D-E2296ED03AF8}
DefaultDirName={autopf}\DS4WirelessAudio
OutputBaseFilename=DS4WirelessAudio_Setup
#endif
AppName={#AppName}
AppVersion={#AppVer}
AppVerName={#AppName} {#AppVer}
AppPublisher=MarcOSJoestar
AppContact=marcosjoestardev@gmail.com
AppCopyright=Copyright (c) 2026 MarcOSJoestar - Licencia MIT
VersionInfoVersion={#AppVer}
VersionInfoDescription=Instalador de {#AppName}
VersionInfoProductName={#AppName}
UninstallDisplayName={#AppName}
UninstallDisplayIcon={app}\{#AppExe}
SetupIconFile={#Icono}
WizardImageFile={#ImagenGrande}
WizardSmallImageFile={#ImagenChica}
WizardStyle=modern
; Por usuario (sin administrador) en %LOCALAPPDATA%\Programs; se puede elegir "para todos los usuarios".
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
; Que se vean siempre: bienvenida, carpeta (para elegir dónde) y resumen antes de instalar.
DisableWelcomePage=no
DisableDirPage=no
DisableReadyPage=no
DisableProgramGroupPage=yes
AppendDefaultDirName=yes
InfoBeforeFile=requisitos.txt
LicenseFile=terminos.txt
CloseApplications=no
Compression=lzma2/max
SolidCompression=yes

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Messages]
WelcomeLabel2=Este asistente instalará [name/ver] en tu PC.%n%nHace sonar el parlante y los audífonos del DualShock 4 por Bluetooth, como en una PS4.%n%nEs gratis y de código libre.

[Tasks]
Name: "escritorio"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"
#ifndef Prueba
Name: "inicio"; Description: "Abrir DS4 Wireless Audio al iniciar Windows (solo el ícono junto al reloj)"; GroupDescription: "Accesos directos:"; Flags: unchecked
Name: "hificable"; Description: "Descargar Hi-Fi Cable (gratis, de vb-audio.com): para usar el micrófono del control sin silenciar los parlantes del PC (opción «Audio y micrófono con Hi-Fi Cable»). Si no, no hace falta."; GroupDescription: "Opcional:"; Flags: unchecked; Check: not TieneHiFi
Name: "vigembus"; Description: "Instalar ViGEmBus: tu DS4 como control de Xbox, para juegos fuera de Steam (Game Pass, Epic, emuladores). Si no los usas, no hace falta."; GroupDescription: "Opcional:"; Flags: unchecked; Check: not TieneViGEm
#endif

[InstallDelete]
; Restos de versiones anteriores (las librerías cambian entre versiones; el instalador viejo usaba scripts).
Type: filesandordirs; Name: "{app}\_internal"
Type: files; Name: "{app}\desinstalar.ps1"

[Files]
Source: "{#Dist}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "controladores.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "LEEME.txt"; DestDir: "{app}"; Flags: ignoreversion isreadme
Source: "terminos.txt"; DestDir: "{app}"; DestName: "TERMINOS.txt"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENCIA.txt"; Flags: ignoreversion

[Icons]
#ifdef Prueba
Name: "{app}\Accesos de prueba\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: escritorio
#else
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Comment: "Audio y micrófono del DS4 por Bluetooth"; AppUserModelID: "{#AumId}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Comment: "Audio y micrófono del DS4 por Bluetooth"; Tasks: escritorio
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#AppExe}"; Parameters: "--inicio"; WorkingDir: "{app}"; Tasks: inicio

[Registry]
; Nombre de la app en los avisos de Windows (la app también lo crea al abrirse).
Root: HKCU; Subkey: "Software\Classes\AppUserModelId\{#AumId}"; ValueType: string; ValueName: "DisplayName"; ValueData: "{#AppName}"; Flags: uninsdeletekey
#endif

[Run]
Filename: "{app}\{#AppExe}"; Description: "Abrir DS4 Wireless Audio"; WorkingDir: "{app}"; Flags: postinstall nowait skipifsilent; Check: not HayQueReiniciar

#ifndef Prueba
[UninstallRun]
; Cerrar la app, devolver la salida de sonido de Windows y la luz del control, y quitar los controladores
; que instaló este instalador (si ya estaban antes, se dejan).
Filename: "{sys}\taskkill.exe"; Parameters: "/IM {#AppExe} /F"; Flags: runhidden; RunOnceId: "cerrar"
Filename: "{app}\{#AppExe}"; Parameters: "restaurar"; Flags: runhidden waituntilterminated; RunOnceId: "restaurar"
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\controladores.ps1"" quitar -App ""{app}"""; Flags: runhidden waituntilterminated; RunOnceId: "controladores"

[UninstallDelete]
Type: filesandordirs; Name: "{localappdata}\DS4Audio"
Type: files; Name: "{userstartup}\{#AppName}.lnk"
Type: filesandordirs; Name: "{app}\vbcable"
Type: files; Name: "{app}\instalacion.json"
#endif

[Code]
const
  OLD_KEY = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\DS4WirelessAudio';   // instalador 2.0.x (zip)
  NEW_KEY = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{5BF1AC2C-0248-4415-AF1D-E2296ED03AF8}_is1';

var
  Reiniciar: Boolean;
  Previa, PreviaDir: String;

function TieneViGEm: Boolean;
begin
  Result := RegKeyExists(HKLM, 'SYSTEM\CurrentControlSet\Services\ViGEmBus');
end;

function TieneHiFi: Boolean;
begin
  Result := RegKeyExists(HKLM, 'SYSTEM\CurrentControlSet\Services\VBAudioHFVAIOMME');
end;

function HayQueReiniciar: Boolean;
begin
  Result := Reiniciar;
end;

{ Versión ya instalada (este instalador o el del .zip de la 2.0.x), y su carpeta. }
procedure BuscarInstalada;
begin
  PreviaDir := '';
  if RegQueryStringValue(HKCU, NEW_KEY, 'DisplayVersion', Previa) then Exit;
  if RegQueryStringValue(HKLM, NEW_KEY, 'DisplayVersion', Previa) then Exit;
  if RegQueryStringValue(HKCU, OLD_KEY, 'DisplayVersion', Previa) then
    RegQueryStringValue(HKCU, OLD_KEY, 'InstallLocation', PreviaDir)
  else
    Previa := '';
end;

{ -1 si a < b, 0 si son iguales, 1 si a > b (2.0 = 2.0.0). }
function CompararVersion(A, B: String): Integer;
var
  VA, VB: Int64;
begin
  if not StrToVersion(A, VA) then VA := 0;
  if not StrToVersion(B, VB) then VB := 0;
  Result := ComparePackedVersion(VA, VB);
  if Result < 0 then Result := -1 else if Result > 0 then Result := 1;
end;

function InitializeSetup: Boolean;
var
  Nueva: String;
begin
  Result := True;
#ifndef Prueba
  BuscarInstalada;
  if Previa = '' then Exit;
  Nueva := '{#AppVer}';
  case CompararVersion(Previa, Nueva) of
    0: Result := MsgBox('DS4 Wireless Audio ' + Nueva + ' ya está instalado en este PC.' + #13#10#13#10 +
                        '¿Quieres reinstalarlo? Se conserva tu configuración.',
                        mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
    1: Result := MsgBox('Ya tienes instalada una versión más nueva: ' + Previa + '.' + #13#10 +
                        'Este instalador es de la ' + Nueva + '.' + #13#10#13#10 +
                        '¿Instalar igual la versión anterior?',
                        mbError, MB_YESNO or MB_DEFBUTTON2) = IDYES;
  end;
#endif
end;

procedure InitializeWizard;
begin
  if (Previa <> '') and (CompararVersion(Previa, '{#AppVer}') < 0) then
    WizardForm.WelcomeLabel2.Caption := WizardForm.WelcomeLabel2.Caption + #13#10#13#10 +
      'Tienes instalada la versión ' + Previa + ': se actualizará a la {#AppVer} y se conserva tu configuración.';
  { La 2.0.x se instaló con el .zip: usar su misma carpeta. }
  if PreviaDir <> '' then
    WizardForm.DirEdit.Text := PreviaDir;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Code: Integer;
begin
  Result := '';
#ifndef Prueba
  { Cerrar la app si está abierta, para poder reemplazar sus archivos. }
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/IM {#AppExe} /F', '', SW_HIDE, ewWaitUntilTerminated, Code);
#endif
end;

function Controladores(Args: String): Integer;
begin
  if not Exec('powershell.exe', '-NoProfile -ExecutionPolicy Bypass -File "' + ExpandConstant('{app}\controladores.ps1') +
              '" ' + Args + ' -App "' + ExpandConstant('{app}') + '"', '', SW_HIDE, ewWaitUntilTerminated, Result) then
    Result := 4;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Code: Integer;
begin
  if CurStep <> ssPostInstall then Exit;
#ifndef Prueba
  { El instalador de la 2.0.x (zip) se registraba con otro nombre: no dejar dos en "Aplicaciones instaladas". }
  if RegKeyExists(HKCU, OLD_KEY) then RegDeleteKeyIncludingSubkeys(HKCU, OLD_KEY);

  { VB-Cable: hace falta siempre. Se descarga de vb-audio.com y solo se abre si tiene la firma de VB-Audio. }
  WizardForm.StatusLabel.Caption := 'Revisando VB-Cable...';
  if Controladores('tiene-vbcable') <> 0 then
  begin
    MsgBox('Falta VB-Cable, el cable de audio virtual que usa DS4 Wireless Audio.' + #13#10#13#10 +
           'Se descargará de la página oficial (vb-audio.com) y se abrirá su instalador: acepta el permiso ' +
           'de administrador, pulsa "Install Driver" y cierra esa ventana.', mbInformation, MB_OK);
    WizardForm.StatusLabel.Caption := 'Descargando e instalando VB-Cable...';
    Code := Controladores('vbcable');
    case Code of
      0, 1: Reiniciar := Code = 0;
      2: MsgBox('No se pudo descargar VB-Cable (¿hay internet?).' + #13#10 +
                'Instálalo desde https://vb-audio.com/Cable/ y reinicia el PC.', mbError, MB_OK);
      3: MsgBox('El archivo descargado de VB-Cable no tiene la firma digital de VB-Audio, así que NO se instaló ' +
                'por seguridad.' + #13#10 + 'Instálalo desde https://vb-audio.com/Cable/.', mbCriticalError, MB_OK);
    else
      MsgBox('VB-Cable no quedó instalado. Puedes volver a ejecutar este instalador.', mbError, MB_OK);
    end;
  end;

  { Hi-Fi Cable (opcional): se descarga de vb-audio.com y solo se abre si tiene la firma de VB-Audio. }
  if WizardIsTaskSelected('hificable') then
  begin
    MsgBox('Se descargará Hi-Fi Cable de la página oficial (vb-audio.com) y se abrirá su instalador: acepta el ' +
           'permiso de administrador, pulsa "Install Driver" y cierra esa ventana.', mbInformation, MB_OK);
    WizardForm.StatusLabel.Caption := 'Descargando e instalando Hi-Fi Cable...';
    Code := Controladores('hificable');
    case Code of
      0, 1: if Code = 0 then Reiniciar := True;
      2: MsgBox('No se pudo descargar Hi-Fi Cable (¿hay internet?).' + #13#10 +
                'Puedes instalarlo después desde https://vb-audio.com/Cable/.', mbError, MB_OK);
      3: MsgBox('El archivo descargado de Hi-Fi Cable no tiene la firma digital de VB-Audio, así que NO se instaló ' +
                'por seguridad.', mbCriticalError, MB_OK);
    else
      MsgBox('Hi-Fi Cable no quedó instalado. Puedes instalarlo después desde https://vb-audio.com/Cable/.', mbError, MB_OK);
    end;
  end;

  { ViGEmBus (opcional): viene dentro del programa; solo se instala si tiene la firma de su autor. }
  if WizardIsTaskSelected('vigembus') then
  begin
    WizardForm.StatusLabel.Caption := 'Instalando ViGEmBus...';
    Code := Controladores('vigembus');
    if Code = 3 then
      MsgBox('El instalador de ViGEmBus no tiene la firma digital de su autor, así que NO se instaló por seguridad.',
             mbCriticalError, MB_OK)
    else if Code >= 2 then
      MsgBox('ViGEmBus no quedó instalado. Puedes volver a ejecutar este instalador.', mbError, MB_OK);
  end;
#endif
end;

function NeedRestart: Boolean;
begin
  Result := Reiniciar;    { VB-Cable recién instalado: Windows tiene que reiniciar }
end;

function UninstallNeedRestart: Boolean;
var
  F: String;
begin
  F := ExpandConstant('{%TEMP}\DS4WA_reiniciar.txt');
  Result := FileExists(F);
  if Result then DeleteFile(F);
end;
