; Inno Setup script for Inyfinn Photo Resizer
#define MyAppName "Inyfinn Photo Resizer"
#define MyAppVersion "2.6.14"
#define MyAppPublisher "Inyfinn"
#define MyAppExeName "InyfinnPhotoResizer.exe"
#define MyAppMutex "InyfinnPhotoResizerAppMutex"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputDir=..\installer-output
OutputBaseFilename=InyfinnPhotoResizer-{#MyAppVersion}-setup
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
AppMutex={#MyAppMutex}
CloseApplications=force
CloseApplicationsFilter=*.exe,*.dll,*.pyd
RestartApplications=no
MinVersion=10.0
VersionInfoCompany=Inyfinn
VersionInfoCopyright=Inyfinn
VersionInfoProductName={#MyAppName}
VersionInfoProductTextVersion={#MyAppVersion}
VersionInfoVersion=2.6.14.0
UninstallDisplayName={#MyAppName}

; Podpis Authenticode: BIN/dev/scripts/sign_file.ps1 (po ISCC). Bez PFX = lokalny cert Inyfinn.
[Languages]
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\..\InyfinnPhotoResizer.exe"; DestDir: "{app}"; Flags: ignoreversion restartreplace
Source: "..\..\InyfinnPhotoResizer.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
; activity.log powstaje w czasie pracy — bez tego dezinstalator zgłasza „niektóre elementy nie mogły zostać usunięte”.
Type: filesandordirs; Name: "{app}\logs"
Type: dirifempty; Name: "{app}"

[Code]
procedure KillAppProcesses;
var
  ResultCode: Integer;
begin
  Exec(ExpandConstant('{cmd}'), '/C taskkill /F /IM {#MyAppExeName} /T', '', SW_HIDE,
    ewWaitUntilTerminated, ResultCode);
  Sleep(1500);
end;

function InitializeSetup(): Boolean;
begin
  KillAppProcesses;
  Result := True;
end;

function InitializeUninstall(): Boolean;
begin
  KillAppProcesses;
  Result := True;
end;

// 2.6.14: setup.exe na starszą wersję nie zostawia plików poprzedniej. Kasuje {app}\_internal tylko wtedy,
// gdy w {app} jest nasz EXE, a w _internal nasz pakiet (inna aplikacja PyInstallera ma też _internal).
// DelTree nie zgłasza błędu: czego nie da się usunąć, zostaje i zostanie nadpisane przez [Files].
procedure CurStepChanged(CurStep: TSetupStep);
var
  Internal: String;
begin
  if CurStep = ssInstall then
  begin
    Internal := ExpandConstant('{app}\_internal');
    if FileExists(ExpandConstant('{app}\{#MyAppExeName}')) and DirExists(Internal + '\inyfinn_resizer') then
    begin
      if not DelTree(Internal, True, True, True) then
        Log('Nie wszystkie pliki starej wersji dało się usunąć: ' + Internal);
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    if DirExists(ExpandConstant('{app}\_internal')) then
      DelTree(ExpandConstant('{app}\_internal'), True, True, True);
  end;
end;
