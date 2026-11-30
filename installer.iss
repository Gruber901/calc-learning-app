; Inno Setup script for the Windows installer. build.ps1 runs it after PyInstaller:
;   iscc /DAppVersion=0.1.0 installer.iss
; Output: dist\CalcLearningApp-Setup-<version>.exe

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
; Keep this AppId the same forever, so new versions upgrade the old install.
AppId={{6C1F4E2A-8B7D-4F3A-9C2E-5D8A1B3F7E40}
AppName=Calculus Practice
AppVersion={#AppVersion}
AppPublisher=Alex Gruber
AppPublisherURL=https://github.com/Gruber901/calc-learning-app
DefaultDirName={autopf}\Calculus Practice
DefaultGroupName=Calculus Practice
DisableProgramGroupPage=yes
; Installs just for the current user by default, so students don't need admin rights.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=dist
OutputBaseFilename=CalcLearningApp-Setup-{#AppVersion}
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\CalcLearningApp.exe
LicenseFile=LICENSE
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "dist\CalcLearningApp\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; Shortcuts from before the rename (the app was called Calc Learning App).
Type: files; Name: "{autoprograms}\Calc Learning App.lnk"
Type: files; Name: "{autodesktop}\Calc Learning App.lnk"

[Icons]
Name: "{autoprograms}\Calculus Practice"; Filename: "{app}\CalcLearningApp.exe"
Name: "{autodesktop}\Calculus Practice"; Filename: "{app}\CalcLearningApp.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\CalcLearningApp.exe"; Description: "{cm:LaunchProgram,Calculus Practice}"; Flags: nowait postinstall skipifsilent
