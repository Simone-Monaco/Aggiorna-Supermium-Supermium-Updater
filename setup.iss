[Setup]
AppName=Aggiorna Supermium
AppVersion=2.1
AppVerName=Aggiorna Supermium v2.1 / Supermium Updater v2.1
AppPublisher=SIMONE MONACO
DefaultDirName={pf}\Aggiorna Supermium
DefaultGroupName=Aggiorna Supermium
AllowNoIcons=yes
OutputDir=output_setup
OutputBaseFilename=Setup_AggiornaSupermium_v2.1_XP
UninstallDisplayIcon={app}\AggiornaSupermium.exe
Compression=zip
MinVersion=0,5.1

[CustomMessages]
TaskDesktop=Crea un'icona sul desktop / Create a desktop icon
GroupIcons=Icone aggiuntive: / Additional icons:
TaskStartup=Avvia all'accesso di Windows / Start at Windows sign-in
GroupStartup=Avvio automatico: / Startup:
LaunchApp=Avvia Aggiorna Supermium / Launch Supermium Updater

[Tasks]
Name: "desktopicon"; Description: "Crea un'icona sul desktop / Create a desktop icon"; GroupDescription: "Icone aggiuntive: / Additional icons:"; Flags: unchecked
Name: "startupentry"; Description: "Avvia all'accesso di Windows / Start at Windows sign-in"; GroupDescription: "Avvio automatico: / Startup:"; Flags: unchecked

[Files]
Source: "AggiornaSupermium.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "supermium_hd.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Aggiorna Supermium"; Filename: "{app}\AggiornaSupermium.exe"; IconFilename: "{app}\supermium_hd.ico"
Name: "{group}\Disinstalla Aggiorna Supermium"; Filename: "{uninstallexe}"
Name: "{commondesktop}\Aggiorna Supermium"; Filename: "{app}\AggiornaSupermium.exe"; IconFilename: "{app}\supermium_hd.ico"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "AggiornaSupermium"; ValueData: """{app}\AggiornaSupermium.exe"""; Tasks: startupentry; Flags: uninsdeletevalue

[Run]
Filename: "{app}\AggiornaSupermium.exe"; Description: "Avvia Aggiorna Supermium / Launch Supermium Updater"; Flags: nowait postinstall skipifsilent
