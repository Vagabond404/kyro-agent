; Inno Setup 6 Script for KYRO Agent & KYRO Control v1.0.0
#define MyAppName "KYRO Control"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "KYRO"
#define MyAppURL "https://github.com/Vagabond404/kyro-agent"
#define MyAppExeName "Kyro_Control.exe"

[Setup]
AppId={{8F4C2A91-3B7D-4E5A-9C12-7F8A1D2E3B4C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
DefaultDirName={localappdata}\KyroAgent
DefaultGroupName=KYRO
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=KYRO_Setup_v1.0.0
SetupIconFile=..\pc_manager\ui\kyro.ico
Compression=zip
SolidCompression=no
WizardStyle=modern
DisableProgramGroupPage=yes

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "startup"; Description: "Launch KYRO Control Bridge on Windows Startup"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Fast onedir PyInstaller bundle of KYRO Control
Source: "..\dist\Kyro_Control\*"; DestDir: "{app}\bin"; Flags: ignoreversion recursesubdirs createallsubdirs
; Core KYRO Agent Python files (so local agent & isolated workspace work out of the box)
Source: "..\*.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\VERSION.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\requirements.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\AGENTS.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\.env.example"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\.agents\*"; DestDir: "{app}\.agents"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\locales\*"; DestDir: "{app}\locales"; Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
Name: "{app}\workspace"

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\bin\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\bin\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "AntigravityPCManager"; ValueData: """{app}\bin\{#MyAppExeName}"" --headless"; Flags: uninsdeletevalue; Tasks: startup

[Run]
Filename: "{app}\bin\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
