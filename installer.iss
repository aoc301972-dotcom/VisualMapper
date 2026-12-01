; Inno Setup script - ملف تثبيت برنامج رسّام الخرائط
[Setup]
AppId={{7B1E3C52-9A4F-4C8B-9E7D-4D1A6F2B9C11}
AppName=رسام الخرائط
AppVersion=1.1.0
AppPublisher=VisualMapper
DefaultDirName={autopf}\VisualMapper
DefaultGroupName=رسام الخرائط
OutputDir=Output
OutputBaseFilename=VisualMapper_Setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\VisualMapper.exe
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
ChangesAssociations=yes
CloseApplications=force

[Languages]
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "assoc"; Description: "فتح ملفات الخرائط (.vmap) بهذا البرنامج"; GroupDescription: "ارتباط الملفات:"

[Files]
Source: "dist\VisualMapper\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\رسام الخرائط"; Filename: "{app}\VisualMapper.exe"
Name: "{autodesktop}\رسام الخرائط"; Filename: "{app}\VisualMapper.exe"; Tasks: desktopicon

[Registry]
Root: HKA; Subkey: "Software\Classes\.vmap"; ValueType: string; ValueName: ""; ValueData: "VisualMapper.Map"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\VisualMapper.Map"; ValueType: string; ValueName: ""; ValueData: "خريطة رسام الخرائط"; Flags: uninsdeletekey; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\VisualMapper.Map\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\VisualMapper.exe,0"; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\VisualMapper.Map\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\VisualMapper.exe"" ""%1"""; Tasks: assoc

[Run]
Filename: "{app}\VisualMapper.exe"; Description: "{cm:LaunchProgram,رسام الخرائط}"; Flags: nowait postinstall skipifsilent
