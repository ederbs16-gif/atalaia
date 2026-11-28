# Como gerar o instalador do Atalaia

## Pré-requisitos (máquina de build — Windows 64-bit)

| Ferramenta | Versão | Link |
|---|---|---|
| Python | 3.11+ com venv do projeto | já configurado |
| Inno Setup | 6.x | https://jrsoftware.org/isinfo.php |

## Gerar o instalador

```powershell
cd C:\atalaia
powershell -ExecutionPolicy Bypass -File installer\build.ps1
```

O instalador final fica em:
```
dist\installer\Atalaia_Instalador_v1.0.0.exe
```

## O que o script de build faz

1. **PyInstaller** → `dist\atalaia\atalaia.exe` (aplicação principal)
2. **PyInstaller** → `dist\atalaia_setup\atalaia_setup.exe` (configuração pós-install)
3. **Inno Setup** → empacota tudo em um único `.exe`

## O que o instalador faz ao rodar no cliente

### Modo **Servidor**
1. Pergunta senha root do MySQL e senha do sistema
2. Baixa e instala MySQL 8.0 em `C:\AtalaiaMySql` (se não instalado)
3. Cria o banco `atalaia` e o usuário `atalaia_app`
4. Aplica todas as migrations (cria as tabelas)
5. Importa a planilha XLSM (opcional)
6. Cria atalho na Área de Trabalho

### Modo **Cliente**
1. Pergunta IP do servidor, banco, usuário e senha
2. Grava o arquivo `.env` de conexão
3. Cria atalho na Área de Trabalho

## Arquitetura dos arquivos gerados

```
C:\Program Files\Atalaia\
  atalaia.exe           ← executa o sistema
  .env                  ← criado pelo instalador (credenciais do banco)
  alembic\              ← migrations (incluídas no bundle)
  alembic.ini
  tools\                ← ferramentas (migrar_planilha.py)
  _setup\               ← utilitário de configuração (removível após install)
    atalaia_setup.exe
    scripts\
      instalar_mysql.ps1
```

## Notas importantes

- **MySQL** é instalado em `C:\AtalaiaMySql` somente na máquina servidor.
  Clientes só precisam do atalaia.exe e do .env com o IP do servidor.
- O instalador requer **conexão com internet** na máquina servidor
  para baixar o MySQL (≈200 MB). Se a rede não tiver internet,
  baixe o ZIP `mysql-8.0.40-winx64.zip` manualmente e coloque em
  `installer\mysql-8.0.40-winx64.zip` antes de rodar o build —
  o script de instalação detectará o arquivo local e não tentará baixar.
- A senha do `.env` fica em texto plano no arquivo de configuração.
  Restrinja as permissões da pasta de instalação se necessário.
