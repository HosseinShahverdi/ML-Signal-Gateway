; PSB - ML Signal Gateway - Inno Setup script.
; Built automatically by .github/workflows/release.yml on every tag vX.Y.Z, or locally:
;   ISCC.exe /DMyAppVersion=1.1.0 installer.iss   (after build_windows.bat produced dist\PSB)
; Per-user install (%LOCALAPPDATA%\Programs) so the in-app updater can replace files without UAC.

#ifndef MyAppVersion
#define MyAppVersion "0.0.0"
#endif
#define MyAppName "PSB - ML Signal Gateway"
#define MyAppExeName "PSB.exe"

[Setup]
AppId={{B7E3C9A2-4D18-4E6B-9C2F-1A2B3C4D5E6F}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=PSB Enterprise
DefaultDirName={localappdata}\Programs\PSB ML Signal Gateway
DefaultGroupName=PSB
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=PSB-Gateway-Setup-{#MyAppVersion}
SetupIconFile=app\assets\logo.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[Files]
Source: "dist\PSB\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\PSB"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\PSB"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,PSB}"; Flags: nowait postinstall skipifsilent
