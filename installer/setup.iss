; Aliwanchi Vocal Isolator - Inno Setup kurulum betigi
; made by uritchan
; Derleme:  ISCC.exe setup.iss   (cikti: Aliwanchi-Vocal-Isolator-Setup.exe)

#define MyAppName "Aliwanchi Vocal Isolator"
#define MyAppVersion "1.0"
#define MyAppPublisher "uritchan"
#define MyAppExeName "Aliwanchi Vocal Isolator.bat"

[Setup]
AppId={{B7E4A2F1-8C3D-4E5A-9B6F-2A1D8C7E3F90}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
; Yonetici gerektirmez; uygulama kendi klasorune yazdigi icin (venv/model/cikti)
; kullanici-yazilabilir bir konuma kurulur. Kullanici konumu yine degistirebilir.
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=auto
LicenseFile=..\LICENSE
OutputBaseFilename=Aliwanchi-Vocal-Isolator-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
SetupIconFile=..\icon.ico

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "runsetup"; Description: "Kurulumdan sonra gerekli bilesenleri indir (Python paketleri + AI modelleri; internet ve Python 3.11 gerekir)"; GroupDescription: "Kurulum sonrasi:"

[Files]
Source: "..\app.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\run_demucs.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\requirements.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\kurulum.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\Aliwanchi Vocal Isolator.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\.gitignore"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\.gitattributes"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\icon.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\docs\*"; DestDir: "{app}\docs"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\icon.ico"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\icon.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\kurulum.bat"; Description: "Gerekli bilesenleri simdi kur"; WorkingDir: "{app}"; Flags: shellexec postinstall skipifsilent; Tasks: runsetup
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; WorkingDir: "{app}"; Flags: shellexec postinstall skipifsilent nowait

[UninstallDelete]
; Kurulumdan sonra olusan klasorleri de kaldiralim (temiz kaldirma)
Type: filesandordirs; Name: "{app}\venv"
Type: filesandordirs; Name: "{app}\models_ultra"
Type: filesandordirs; Name: "{app}\output"
Type: filesandordirs; Name: "{app}\__pycache__"
