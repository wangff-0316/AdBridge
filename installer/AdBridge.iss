#define AppName "AdBridge"
#ifndef AppVersion
#define AppVersion "1.1.0"
#endif
[Setup]
AppId=AdBridge.Local.Export
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={autopf}\AdBridge
DefaultGroupName=AdBridge
OutputDir=..\dist\installer
OutputBaseFilename=AdBridge-Setup-x64
SetupIconFile=..\icon.ico
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\AdBridge.exe
[Files]
Source: "..\dist\AdBridge\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\AdBridge"; Filename: "{app}\AdBridge.exe"
Name: "{autodesktop}\AdBridge"; Filename: "{app}\AdBridge.exe"
[Run]
Filename: "{app}\AdBridge.exe"; Parameters: "--register"; Flags: runhidden waituntilterminated; StatusMsg: "Registering Power BI external tool..."
[UninstallDelete]
Type: files; Name: "{commoncf32}\Microsoft Shared\Power BI Desktop\External Tools\AdBridge.pbitool.json"
