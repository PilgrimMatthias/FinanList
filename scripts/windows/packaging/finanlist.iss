; FinanList – Inno Setup script (requires Inno Setup 6.3+)
;
; Normally compiled by scripts/windows/package.py, which passes the values below
; with /D. The defaults let you also open and compile this file in the Inno IDE.

#ifndef AppVersion
  #define AppVersion "0.0.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\..\..\build\main.dist"
#endif
#ifndef OutputDir
  #define OutputDir "..\dist"
#endif
#ifndef AppIcon
  #define AppIcon "..\..\..\assets\images\app_logo.ico"
#endif

#define AppName "FinanList"
#define AppExe "FinanList.exe"
#define AppPublisher "Maciej"

[Setup]
; AppId identifies the app for upgrades/uninstall. NEVER change it after the first
; release. If your old build_inno.iss had an AppId, copy that one here instead.
AppId={{B6CCE887-87C4-49A1-8316-DDBB78E3B0C2}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
VersionInfoVersion={#AppVersion}

; Per-user install by default (no admin prompt); user can choose "all users".
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes

ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0

OutputDir={#OutputDir}
OutputBaseFilename={#AppName}-{#AppVersion}-setup
SetupIconFile={#AppIcon}
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}

Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
; Close a running FinanList before upgrading files.
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Whole Nuitka output, keeping the folder structure.
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[CustomMessages]
english.OldVersionFound=%1 %2 is already installed.%n%nUninstall it before installing version %3?%n%nYour data (accounts, transactions, settings) will be kept.
polish.OldVersionFound=%1 %2 jest już zainstalowany.%n%nCzy odinstalować go przed instalacją wersji %3?%n%nTwoje dane (konta, transakcje, ustawienia) zostaną zachowane.
english.UninstallFailed=The previous version could not be uninstalled (code %1).%nSetup will continue and install over it.
polish.UninstallFailed=Nie udało się odinstalować poprzedniej wersji (kod %1).%nInstalacja będzie kontynuowana.

[Code]
const
  // Same key Inno Setup writes for this AppId ("{{GUID}" expands to "{GUID}").
  UninstallKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#emit SetupSetting("AppId")}_is1';

// Looks for an existing install: per-user first, then per-machine (64- and 32-bit views).
function FindPreviousInstall(var UninstallString, Version: String): Boolean;
var
  RootKeys: array[0..2] of Integer;
  I: Integer;
  Key: String;
begin
  Result := False;
  Key := ExpandConstant(UninstallKey);
  RootKeys[0] := HKCU;
  RootKeys[1] := HKLM64;
  RootKeys[2] := HKLM32;
  for I := 0 to 2 do
    if RegQueryStringValue(RootKeys[I], Key, 'UninstallString', UninstallString) then
    begin
      if not RegQueryStringValue(RootKeys[I], Key, 'DisplayVersion', Version) then
        Version := '';
      Result := True;
      Exit;
    end;
end;

// ShellExec (not Exec) so an admin-installed old version can prompt for UAC.
procedure UninstallPrevious(const UninstallString: String);
var
  ResultCode: Integer;
begin
  if not ShellExec('', RemoveQuotes(UninstallString),
      '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '', SW_HIDE,
      ewWaitUntilTerminated, ResultCode) or (ResultCode <> 0) then
    SuppressibleMsgBox(FmtMessage(CustomMessage('UninstallFailed'), [IntToStr(ResultCode)]),
      mbError, MB_OK, IDOK);
end;

// Runs after the user clicks Install, right before files are copied.
procedure CurStepChanged(CurStep: TSetupStep);
var
  UninstallString, Version: String;
begin
  if (CurStep = ssInstall) and FindPreviousInstall(UninstallString, Version) then
    // Note: in Inno, a line must not START with "[" – it's read as a section tag.
    if SuppressibleMsgBox(FmtMessage(CustomMessage('OldVersionFound'), ['{#AppName}',
        Version, '{#AppVersion}']), mbConfirmation, MB_YESNO, IDYES) = IDYES then
      UninstallPrevious(UninstallString);
end;
