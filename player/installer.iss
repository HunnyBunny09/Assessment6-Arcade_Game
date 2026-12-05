; Windows installer for the Player build. Build with:  iscc /DAppVersion=1.0.0 player\installer.iss
; Installs for the current user only (no administrator rights). The player's games, accounts and key live in
; %APPDATA%\PlayHavenArcade, which this installer and the uninstaller never touch, so an update keeps them.
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{6F0C1B84-5D2E-4A57-9C0E-3B1A7D6E2F10}
AppName=PlayHaven Arcade
AppVersion={#AppVersion}
DefaultDirName={autopf}\PlayHaven Arcade
DefaultGroupName=PlayHaven Arcade
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=PlayHavenArcade-Setup-{#AppVersion}-windows
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\PlayHavenArcade.exe

[Files]
Source: "..\dist\PlayHavenArcade\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\PlayHaven Arcade"; Filename: "{app}\PlayHavenArcade.exe"
Name: "{autodesktop}\PlayHaven Arcade"; Filename: "{app}\PlayHavenArcade.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"

[Run]
Filename: "{app}\PlayHavenArcade.exe"; Description: "Start PlayHaven Arcade"; Flags: nowait postinstall skipifsilent
