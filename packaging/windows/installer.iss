#ifndef BundleDir
  #error BundleDir is required
#endif
#ifndef OutputDirPath
  #error OutputDirPath is required
#endif
#ifndef AppVersion
  #define AppVersion "0.10.0"
#endif
[Setup]
AppId={{7BA2439B-C9ED-47B5-B3E9-F705CFB09CB3}
AppName=PyleMetrics Development Preview
AppVersion={#AppVersion}
AppPublisher=PyleMetrics
DefaultDirName={localappdata}\Programs\PyleMetrics Preview
DefaultGroupName=PyleMetrics Preview
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0.22000
OutputDir={#OutputDirPath}
OutputBaseFilename=PyleMetrics-{#AppVersion}-windows-x64-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
AppMutex=Local\PyleMetrics.Preview.Running
CloseApplications=no
RestartApplications=no
UninstallDisplayIcon={app}\PyleMetrics.exe
DisableProgramGroupPage=yes
; Only files enumerated below are removed. No project directories/recursive delete rules.
[Files]
Source: "{#BundleDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\PyleMetrics Preview"; Filename: "{app}\PyleMetrics.exe"
Name: "{group}\Uninstall PyleMetrics Preview"; Filename: "{uninstallexe}"
[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if FileExists(ExpandConstant('{app}\manifest.json')) or
     (CompareText(ExtractFileExt(ExpandConstant('{app}')), '.pmetrics') = 0) then
    Result := 'Choose a program folder, never a managed .pmetrics project directory.';
end;
