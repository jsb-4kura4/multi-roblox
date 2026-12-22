#ifndef AppVer
  #define AppVer "1.0.2"
#endif

[Setup]
AppId={{6F2B1C4E-8A3D-4E7B-9C21-5D0A7E3F9B11}
AppName=Multi Roblox
AppVersion={#AppVer}
AppVerName=Multi Roblox {#AppVer}
AppPublisher=n1kyo
VersionInfoVersion={#AppVer}
DefaultDirName={autopf}\Multi Roblox
DefaultGroupName=Multi Roblox
DisableDirPage=no
DisableWelcomePage=no
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=Output
OutputBaseFilename=MultiRoblox_Setup
SetupIconFile=MultiRoblox.ico
UninstallDisplayIcon={app}\MultiRoblox.exe
UninstallDisplayName=Multi Roblox
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
WizardSizePercent=110
WizardImageFile=wizard\big_100.bmp,wizard\big_125.bmp,wizard\big_150.bmp,wizard\big_200.bmp
WizardSmallImageFile=wizard\small_100.bmp,wizard\small_125.bmp,wizard\small_150.bmp,wizard\small_200.bmp
ShowLanguageDialog=auto
CloseApplications=force
RestartApplications=no

[Languages]
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Messages]
polish.WelcomeLabel1=Witaj w Multi Roblox
polish.WelcomeLabel2=Ten instalator zainstaluje Multi Roblox [ver] na Twoim komputerze.%n%nMulti Roblox pozwala uruchamiać kilka kont Roblox naraz, zapamiętuje logowania i uruchamia grupy kont jednym kliknięciem.%n%nZamknij Roblox przed kontynuowaniem.
english.WelcomeLabel1=Welcome to Multi Roblox
english.WelcomeLabel2=This will install Multi Roblox [ver] on your computer.%n%nMulti Roblox runs several Roblox accounts at once, remembers your logins and launches groups of accounts with one click.%n%nPlease close Roblox before continuing.
polish.FinishedHeadingLabel=Gotowe!
english.FinishedHeadingLabel=All set!

[CustomMessages]
polish.Desktop=Utwórz skrót na pulpicie
english.Desktop=Create a desktop shortcut
polish.Launch=Uruchom Multi Roblox
english.Launch=Launch Multi Roblox
polish.Shortcuts=Skróty:
english.Shortcuts=Shortcuts:

[Tasks]
Name: "desktopicon"; Description: "{cm:Desktop}"; GroupDescription: "{cm:Shortcuts}"

[Dirs]
Name: "{app}\data"; Permissions: users-modify; Check: IsAdminInstallMode

[InstallDelete]
; old program files from the previous version (never the data folder)
Type: filesandordirs; Name: "{app}\_internal"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\MultiRoblox\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Multi Roblox"; Filename: "{app}\MultiRoblox.exe"
Name: "{autodesktop}\Multi Roblox"; Filename: "{app}\MultiRoblox.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\MultiRoblox.exe"; Description: "{cm:Launch}"; Flags: nowait postinstall skipifsilent
; after an update from inside the app: start it again
Filename: "{app}\MultiRoblox.exe"; Flags: nowait; Check: WizardSilent
