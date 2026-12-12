#define AppName "معرض البغدادي"
#define AppVersion "0.1.0"
#define AppExeName "BaghdadiMobileERP.exe"
#ifndef TargetArch
  #define TargetArch "x64"
#endif
#define AppDataDir "{app}\.baghdadi_runtime"
#if TargetArch == "x86"
  #define SetupName "Baghdadi-Windows7-x86-0.1.0"
#else
  #define SetupName "Baghdadi-Windows7-x64-0.1.0"
#endif
[Setup]
AppId={{D84A4C29-8C51-4B2E-9A73-7F12C1D0B701}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=معرض البغدادي
DefaultDirName={autopf}\معرض البغدادي
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=..\dist\installer
OutputBaseFilename={#SetupName}
SetupIconFile=..\assets\icons\baghdadi.ico
UninstallDisplayIcon={#AppDataDir}\{#AppExeName}
ArchitecturesAllowed={#TargetArch}
#if TargetArch == "x64"
ArchitecturesInstallIn64BitMode=x64
#endif
MinVersion=6.1sp1
PrivilegesRequired=admin
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
Uninstallable=yes
[Languages]
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"
[Tasks]
Name: "desktopicon"; Description: "إنشاء اختصار على سطح المكتب"; GroupDescription: "اختصارات إضافية:"; Flags: checkedonce
[Files]
Source: "..\dist\BaghdadiMobileERP-Windows7\*"; DestDir: "{#AppDataDir}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\runtime\NDP48-x86-x64-AllOS-ENU.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall
Source: "..\runtime\MicrosoftEdgeWebView2RuntimeInstaller.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall
[Dirs]
Name: "{#AppDataDir}"; Attribs: hidden
[Icons]
Name: "{group}\{#AppName}"; Filename: "{#AppDataDir}\{#AppExeName}"; WorkingDir: "{#AppDataDir}"
Name: "{autodesktop}\{#AppName}"; Filename: "{#AppDataDir}\{#AppExeName}"; WorkingDir: "{#AppDataDir}"; Tasks: desktopicon
[Run]
Filename: "{tmp}\NDP48-x86-x64-AllOS-ENU.exe"; Parameters: "/q /norestart"; StatusMsg: "جارٍ تثبيت .NET Framework 4.8..."; Flags: waituntilterminated runhidden; Check: not IsNet48Installed
Filename: "{tmp}\MicrosoftEdgeWebView2RuntimeInstaller.exe"; Parameters: "/silent /install"; StatusMsg: "جارٍ تثبيت WebView2..."; Flags: waituntilterminated runhidden; Check: not IsWebView2Installed
Filename: "{#AppDataDir}\{#AppExeName}"; Description: "تشغيل معرض البغدادي"; Flags: nowait postinstall skipifsilent
[Code]
function IsNet48Installed: Boolean;
var Release: Cardinal;
begin
  Result := RegQueryDWordValue(HKLM, 'SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full', 'Release', Release) and (Release >= 528040);
  if (not Result) and IsWin64 then Result := RegQueryDWordValue(HKLM64, 'SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full', 'Release', Release) and (Release >= 528040);
  if (not Result) and IsWin64 then Result := RegQueryDWordValue(HKLM32, 'SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full', 'Release', Release) and (Release >= 528040);
end;
function IsWebView2Installed: Boolean;
var Version: String;
begin
  Result := RegQueryStringValue(HKLM, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0');
  if (not Result) and IsWin64 then Result := RegQueryStringValue(HKLM64, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0');
  if (not Result) then Result := RegQueryStringValue(HKCU, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', Version) and (Version <> '') and (Version <> '0.0.0.0');
end;
procedure CurStepChanged(CurStep: TSetupStep);
var Code: Integer;
begin
  if CurStep = ssPostInstall then Exec(ExpandConstant('{sys}\attrib.exe'), '+h +s "' + ExpandConstant('{#AppDataDir}') + '"', '', SW_HIDE, ewWaitUntilTerminated, Code);
end;
