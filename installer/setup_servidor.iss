[Setup]
AppName=Atalaia
AppVersion=1.0.0
AppPublisher=Atalaia Cyber e Papelaria
DefaultDirName={autopf}\Atalaia
DefaultGroupName=Atalaia
OutputBaseFilename=Atalaia_Servidor_Setup
Compression=lzma
SolidCompression=yes
PrivilegesRequired=admin
SetupIconFile=..\src\atalaia\assets\icon.ico
WizardStyle=modern

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar ícone na Área de Trabalho"; GroupDescription: "Ícones adicionais:"

[Files]
Source: "..\dist\Atalaia\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\Atalaia"; Filename: "{app}\Atalaia.exe"
Name: "{autodesktop}\Atalaia"; Filename: "{app}\Atalaia.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Atalaia.exe"; Description: "Executar Atalaia"; Flags: nowait postinstall skipifsilent
