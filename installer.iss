; Inno Setup script of the Windows installer.
; "patera cli installer:build" packages the program and compiles this script.
; Paths are relative to the folder of this file.

#define AppName "Plumbline"
; Identifies the program to later installers. Never change it.
#define AppGuid "{810FE0F4-9DD4-42AC-8B8A-16ECA633EBC2}"
#define AppExe "Plumbline.exe"
; Windows remembers icons by their path, so the shortcuts name the icon file: with
; the icon of the program they would keep showing the one of the version before.
#define AppIcon "{app}\_internal\app\static\plumbline.ico"
; The command passes the version of pyproject.toml.
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{#AppGuid}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Marko Šterk
DefaultDirName={autopf}\{#AppName}
UninstallDisplayIcon={#AppIcon}
; Makes Windows load changed icons again after installing.
ChangesAssociations=yes
OutputDir=dist\installer
OutputBaseFilename=PlumblineSetup-{#AppVersion}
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
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{#AppIcon}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; IconFilename: "{#AppIcon}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

; The user's data in %APPDATA%\Plumbline stays when the program is uninstalled.

[Code]
{ Asks before an older version replaces a newer one. }
function InitializeSetup: Boolean;
var
  Installed: String;
  InstalledVersion, NewVersion: Int64;
begin
  Result := True;
  if RegQueryStringValue(HKA, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#AppGuid}_is1', 'DisplayVersion', Installed)
    and StrToVersion(Installed, InstalledVersion) and StrToVersion('{#AppVersion}', NewVersion)
    and (ComparePackedVersion(InstalledVersion, NewVersion) > 0) then
    Result := SuppressibleMsgBox('The newer version ' + Installed + ' is installed. Do you want to replace it with version {#AppVersion}?' + #13#10#13#10 +
      'Your data stays. If it was changed for the newer version, Plumbline tells you at the start how to continue.',
      mbConfirmation, MB_YESNO, IDYES) = IDYES;
end;
