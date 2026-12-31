[Setup]
AppName=Aggiorna_Supermium
AppVersion=1.0
AppVerName=1.0
DefaultDirName={pf}\Aggiorna_Supermium
DefaultGroupName=Aggiorna_Supermium
UninstallDisplayIcon={app}\Aggiorna_Supermium.exe
OutputBaseFilename=Setup_Aggiorna_Supermium_XP
MinVersion=0,5.1
Compression=zip
[Files]
Source: "Aggiorna_Supermium.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Aggiorna_Supermium"; Filename: "{app}\Aggiorna_Supermium.exe"
Name: "{commondesktop}\Aggiorna_Supermium"; Filename: "{app}\Aggiorna_Supermium.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Crea un'icona sul desktop"; GroupDescription: "Icone aggiuntive:"; Flags: unchecked
