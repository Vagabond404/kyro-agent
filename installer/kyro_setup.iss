; Inno Setup 6 Script for KYRO (Lightweight Floating AI Mascot) v1.0.1
#define MyAppName "KYRO"
#define MyAppVersion "1.0.1"
#define MyAppPublisher "KYRO"
#define MyAppURL "https://github.com/Vagabond404/kyro-agent"
#define MyAppExeName "KYRO.exe"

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
OutputBaseFilename=KYRO_Setup_v1.0.1
SetupIconFile=..\pc_manager\ui\kyro.ico
Compression=zip
SolidCompression=no
WizardStyle=modern
DisableProgramGroupPage=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "startup"; Description: "Launch KYRO automatically on Windows Startup"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\KYRO\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
Name: "{app}\workspace"

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "KyroCompanion"; ValueData: """{app}\{#MyAppExeName}"""; Flags: uninsdeletevalue; Tasks: startup

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
