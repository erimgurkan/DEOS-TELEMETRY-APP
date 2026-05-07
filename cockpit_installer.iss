; --- DEOS TELEMETRY OFFICIAL INSTALLER SCRIPT (PREMIUM v1) ---
; Required: Inno Setup 6+

[Setup]
AppId={{DEOS-TELEMETRY-OFFICIAL-V1}}
AppName=DEOS Telemetry
AppVersion=1.0
DefaultDirName={pf}\DEOS Telemetry
DefaultGroupName=DEOS Telemetry
OutputDir=Output
OutputBaseFilename=deos_car_setup
Compression=lzma
SolidCompression=yes
; Application Icon and Uninstaller Icon
SetupIconFile=app_icon.ico
UninstallDisplayIcon={app}\DEOS_Telemetry.exe
; Branded Wizard Images
WizardImageFile=wizard_logo.bmp
WizardSmallImageFile=wizard_logo.bmp

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Main Binary (Officially Branded with Icon)
Source: "dist\DEOS_Telemetry.exe"; DestDir: "{app}"; Flags: ignoreversion
; Branded Assets
Source: "enyenilogo.png"; DestDir: "{app}"; Flags: ignoreversion
Source: "app_icon.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "wizard_logo.bmp"; DestDir: "{app}"; Flags: ignoreversion
Source: "settings.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "EnYeniFont\*"; DestDir: "{app}\EnYeniFont"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\DEOS Telemetry"; Filename: "{app}\DEOS_Telemetry.exe"; IconFilename: "{app}\app_icon.ico"
Name: "{commondesktop}\DEOS Telemetry"; Filename: "{app}\DEOS_Telemetry.exe"; Tasks: desktopicon; IconFilename: "{app}\app_icon.ico"

[Run]
Filename: "{app}\DEOS_Telemetry.exe"; Description: "{cm:LaunchProgram,DEOS Telemetry}"; Flags: nowait postinstall skipifsilent
