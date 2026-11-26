#define MyAppName "watchdeck"
#define MyAppVersion "0.1.0"
#define MyAppExeName "watchdeck.exe"
#define MyDataDir "{userappdata}\WatchDeck"
#define MyInstallDir "{localappdata}\Programs\watchdeck"

[Setup]
AppId={{9F4C2B1E-6A3D-4E58-B0C7-2D1A9E4F7C60}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=watchdeck
AppComments=Self-hosted streaming availability aggregator
DefaultDirName={#MyInstallDir}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=.\installer
OutputBaseFilename=WatchDeckSetup-{#MyAppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupIconFile=.\watchdeck.ico
AlwaysShowComponentsList=no

[Dirs]
Name: {#MyDataDir}; Flags: uninsneveruninstall
Name: {#MyDataDir}\plugins; Flags: uninsneveruninstall

[Tasks]
Name: desktopicon; Description: Create a &desktop shortcut; GroupDescription: Additional shortcuts:
Name: autostart; Description: Run watchdeck when I &log in; GroupDescription: Startup:

[Files]
Source: ".\dist\watchdeck\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: ".\config.example.env"; DestDir: {#MyDataDir}; DestName: ".env"; Flags: onlyifdoesntexist

[Icons]
Name: "{group}\watchdeck"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"
Name: "{group}\watchdeck settings (.env)"; Filename: "{sys}\notepad.exe"; Parameters: """{#MyDataDir}\.env"""; IconFilename: "{app}\{#MyAppExeName}"
Name: "{group}\watchdeck data folder"; Filename: "{#MyDataDir}"
Name: "{userdesktop}\watchdeck"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
Name: "{userstartup}\watchdeck"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: autostart

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: Launch watchdeck now; Flags: nowait postinstall skipifsilent
