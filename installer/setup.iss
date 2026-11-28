; ============================================================================
; Atalaia — Instalador Windows
; Requer: Inno Setup 6.x  (https://jrsoftware.org/isinfo.php)
; ============================================================================

#define AppName      "Atalaia"
#define AppVersion   "1.0.0"
#define AppPublisher "Sua Empresa"
#define AppURL       "https://seusite.com.br"
#define AppExeName   "atalaia.exe"
#define SetupExe     "atalaia_setup.exe"

[Setup]
AppId={{A7F3B2C1-9E4D-4F8A-B6C5-D2E1F0A3B8C7}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}
AppUpdatesURL={#AppURL}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
OutputDir=..\dist\installer
OutputBaseFilename=Atalaia_Instalador_v{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
WizardImageFile=compiler:WizClassicImage.bmp
WizardSmallImageFile=compiler:WizClassicSmallImage.bmp
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayName={#AppName}
UninstallDisplayIcon={app}\{#AppExeName}
SetupLogging=yes

; Pasta onde o instalador ficara
[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

; ── Arquivos incluídos ────────────────────────────────────────────────────────
[Files]
; Aplicação principal (build PyInstaller)
Source: "..\dist\atalaia\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

; Setup utility (build PyInstaller separado)
Source: "..\dist\atalaia_setup\*"; DestDir: "{app}\_setup"; Flags: ignoreversion recursesubdirs createallsubdirs

; Scripts PowerShell
Source: "scripts\instalar_mysql.ps1"; DestDir: "{app}\_setup\scripts"; Flags: ignoreversion

; ── Atalho na Área de Trabalho ───────────────────────────────────────────────
[Icons]
Name: "{autodesktop}\{#AppName}";   Filename: "{app}\{#AppExeName}"; Tasks: desktopicon
Name: "{group}\{#AppName}";         Filename: "{app}\{#AppExeName}"
Name: "{group}\Desinstalar {#AppName}"; Filename: "{uninstallexe}"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na Área de Trabalho"; GroupDescription: "Atalhos:"

; ── Código Pascal — wizard customizado ───────────────────────────────────────
[Code]

var
  // Páginas customizadas
  PageModo:        TInputOptionWizardPage;
  PageServidor:    TInputQueryWizardPage;
  PageCliente:     TInputQueryWizardPage;
  PageXLSM:        TInputFileWizardPage;

  // Valores coletados
  ModoServidor:    Boolean;
  DbHost:          String;
  DbPort:          String;
  DbUser:          String;
  DbPass:          String;
  DbName:          String;
  SenhaRoot:       String;
  XLSMPath:        String;

// ── Inicialização das páginas ─────────────────────────────────────────────────
procedure InitializeWizard;
begin
  // Página 1 — Modo: Servidor ou Cliente
  PageModo := CreateInputOptionPage(
    wpSelectDir,
    'Tipo de instalação',
    'Esta máquina será o servidor principal ou um cliente da rede?',
    'Selecione o tipo de instalação adequado ao papel desta máquina na rede.',
    True, False
  );
  PageModo.Add('Servidor  —  instalar MySQL, criar banco e configurar sistema');
  PageModo.Add('Cliente   —  conectar ao servidor existente na rede');
  PageModo.Values[0] := True;  // servidor selecionado por padrão

  // Página 2a — Configuração do Servidor
  PageServidor := CreateInputQueryPage(
    PageModo.ID,
    'Configuração do Servidor',
    'Defina as credenciais do banco de dados',
    'Escolha senhas seguras. A senha do aplicativo será salva na configuração do sistema.'
  );
  PageServidor.Add('Senha root do MySQL (nova):', True);
  PageServidor.Add('Senha do usuário do sistema (atalaia_app):', True);
  PageServidor.Add('Nome do banco de dados:', False);
  PageServidor.Values[0] := '';
  PageServidor.Values[1] := '';
  PageServidor.Values[2] := 'atalaia';

  // Página 2b — Configuração do Cliente
  PageCliente := CreateInputQueryPage(
    PageModo.ID,
    'Configuração do Cliente',
    'Informe os dados de conexão com o servidor',
    'Peça ao administrador do servidor os dados de conexão.'
  );
  PageCliente.Add('IP ou nome do servidor na rede:', False);
  PageCliente.Add('Porta MySQL (padrão 3306):', False);
  PageCliente.Add('Nome do banco de dados:', False);
  PageCliente.Add('Usuário do banco:', False);
  PageCliente.Add('Senha do banco:', True);
  PageCliente.Values[0] := '';
  PageCliente.Values[1] := '3306';
  PageCliente.Values[2] := 'atalaia';
  PageCliente.Values[3] := 'atalaia_app';
  PageCliente.Values[4] := '';

  // Página 3 — Importar planilha XLSM (somente servidor, opcional)
  PageXLSM := CreateInputFilePage(
    PageServidor.ID,
    'Importar dados da planilha (opcional)',
    'Se desejar, selecione a planilha atual para importar os cadastros',
    'Selecione a planilha Excel (.xlsm) com o cadastro de produtos e fornecedores para importar automaticamente durante a instalação. Deixe em branco para pular.'
  );
  PageXLSM.Add('Planilha de cadastro (xlsm):', 'Arquivos Excel|*.xlsm;*.xlsx|Todos|*.*', '.xlsm');
end;

// ── Controla visibilidade das páginas ─────────────────────────────────────────
function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := False;

  ModoServidor := PageModo.Values[0];

  // Pular página de servidor se modo cliente, e vice-versa
  if (PageID = PageServidor.ID) and (not ModoServidor) then
    Result := True;
  if (PageID = PageCliente.ID) and ModoServidor then
    Result := True;

  // Pular importação XLSM se modo cliente
  if (PageID = PageXLSM.ID) and (not ModoServidor) then
    Result := True;
end;

// ── Validação antes de avançar ────────────────────────────────────────────────
function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;

  if CurPageID = PageServidor.ID then begin
    if Length(PageServidor.Values[0]) < 6 then begin
      MsgBox('A senha root do MySQL deve ter pelo menos 6 caracteres.', mbError, MB_OK);
      Result := False; Exit;
    end;
    if Length(PageServidor.Values[1]) < 6 then begin
      MsgBox('A senha do sistema deve ter pelo menos 6 caracteres.', mbError, MB_OK);
      Result := False; Exit;
    end;
    if PageServidor.Values[2] = '' then begin
      MsgBox('Informe o nome do banco de dados.', mbError, MB_OK);
      Result := False; Exit;
    end;
  end;

  if CurPageID = PageCliente.ID then begin
    if PageCliente.Values[0] = '' then begin
      MsgBox('Informe o IP ou nome do servidor.', mbError, MB_OK);
      Result := False; Exit;
    end;
    if PageCliente.Values[4] = '' then begin
      MsgBox('Informe a senha do banco de dados.', mbError, MB_OK);
      Result := False; Exit;
    end;
  end;
end;

// ── Coleta dos valores antes da instalação ────────────────────────────────────
procedure CurStepChanged(CurStep: TSetupStep);
var
  ResultCode:    Integer;
  SetupExePath:  String;
  SetupArgs:     String;
  ScriptPath:    String;
  PSArgs:        String;
begin
  if CurStep = ssInstall then begin
    // Salvar valores das páginas
    ModoServidor := PageModo.Values[0];

    if ModoServidor then begin
      SenhaRoot := PageServidor.Values[0];
      DbPass    := PageServidor.Values[1];
      DbName    := PageServidor.Values[2];
      DbHost    := 'localhost';
      DbPort    := '3306';
      DbUser    := 'atalaia_app';
      XLSMPath  := PageXLSM.Values[0];
    end else begin
      DbHost   := PageCliente.Values[0];
      DbPort   := PageCliente.Values[1];
      DbName   := PageCliente.Values[2];
      DbUser   := PageCliente.Values[3];
      DbPass   := PageCliente.Values[4];
      XLSMPath := '';
    end;
  end;

  if CurStep = ssPostInstall then begin
    // ── Passo 1: Instalar MySQL (somente servidor) ───────────────────────────
    if ModoServidor then begin
      ScriptPath := ExpandConstant('{app}\_setup\scripts\instalar_mysql.ps1');
      PSArgs := '-NonInteractive -ExecutionPolicy Bypass -File "' + ScriptPath + '"'
              + ' -SenhaRoot "' + SenhaRoot + '"'
              + ' -SenhaApp "' + DbPass + '"'
              + ' -NomeBanco "' + DbName + '"';

      WizardForm.StatusLabel.Caption := 'Instalando MySQL Server...';
      if not Exec('powershell.exe', PSArgs, '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then begin
        MsgBox('Falha ao instalar o MySQL. Verifique os logs em: %TEMP%\Setup Log*.txt', mbError, MB_OK);
        Exit;
      end;
    end;

    // ── Passo 2: Configurar banco e importar dados ───────────────────────────
    SetupExePath := ExpandConstant('{app}\_setup\atalaia_setup.exe');
    if ModoServidor then
      SetupArgs := '--modo servidor'
    else
      SetupArgs := '--modo cliente';
    SetupArgs := SetupArgs
                  + ' --db-host "' + DbHost + '"'
                  + ' --db-port "' + DbPort + '"'
                  + ' --db-user "' + DbUser + '"'
                  + ' --db-pass "' + DbPass + '"'
                  + ' --db-name "' + DbName + '"';

    if (XLSMPath <> '') and ModoServidor then
      SetupArgs := SetupArgs + ' --xlsm "' + XLSMPath + '"';

    WizardForm.StatusLabel.Caption := 'Configurando banco de dados...';
    if not Exec(SetupExePath, SetupArgs, ExpandConstant('{app}'), SW_SHOW, ewWaitUntilTerminated, ResultCode) then begin
      MsgBox('Falha na configuração do banco de dados.' + #13#10 +
             'Código de erro: ' + IntToStr(ResultCode), mbError, MB_OK);
      Exit;
    end;

    if ResultCode <> 0 then begin
      MsgBox('A configuração do banco retornou erro.' + #13#10 +
             'Verifique a conexão com o servidor e tente novamente.', mbError, MB_OK);
    end else begin
      WizardForm.StatusLabel.Caption := 'Configuração concluída!';
    end;
  end;
end;

// ── Mensagem de conclusão personalizada ──────────────────────────────────────
function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo,
  MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
var
  Resumo: String;
begin
  ModoServidor := PageModo.Values[0];
  Resumo := '';

  if ModoServidor then begin
    Resumo := 'Modo: SERVIDOR' + NewLine
            + Space + 'Banco:   ' + PageServidor.Values[2] + NewLine
            + Space + 'Usuário: atalaia_app' + NewLine;
    if PageXLSM.Values[0] <> '' then
      Resumo := Resumo + Space + 'Importar: ' + PageXLSM.Values[0] + NewLine;
  end else begin
    Resumo := 'Modo: CLIENTE' + NewLine
            + Space + 'Servidor: ' + PageCliente.Values[0] + ':' + PageCliente.Values[1] + NewLine
            + Space + 'Banco:    ' + PageCliente.Values[2] + NewLine;
  end;

  Result := MemoDirInfo + NewLine + NewLine
          + 'Configuração do banco:' + NewLine
          + Space + Resumo + NewLine
          + MemoTasksInfo;
end;

// ── Verificação de requisitos do sistema ──────────────────────────────────────
function InitializeSetup(): Boolean;
begin
  Result := True;
  // Verificar Windows 10+
  if not IsWin64 then begin
    MsgBox('O Atalaia requer Windows 10 de 64 bits ou superior.', mbError, MB_OK);
    Result := False;
  end;
end;
