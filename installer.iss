; Inno Setup script of the Windows installer.
; "patera cli installer:build" packages the program and compiles this script.
; Paths are relative to the folder of this file.

#define AppName "Plumbline"
#define AppExe "Plumbline.exe"
; The command passes the version of pyproject.toml.
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
; Identifies the program to later installers. Never change it.
AppId={{810FE0F4-9DD4-42AC-8B8A-16ECA633EBC2}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Marko Šterk
DefaultDirName={autopf}\{#AppName}
UninstallDisplayIcon={app}\{#AppExe}
OutputDir=dist\installer
OutputBaseFilename=PlumblineSetup
WizardStyle=modern dynamic
SetupIconFile=app\static\plumbline.ico
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Asks whether to install for this user or, with administrator rights, for everyone.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
LicenseFile=LICENSE
DisableWelcomePage=no
DisableDirPage=no
DisableProgramGroupPage=yes

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; Patera loads what it finds in the folder, so files of the version before must go.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\desktop\Plumbline\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

; The user's data in %APPDATA%\Plumbline stays when the program is uninstalled.
