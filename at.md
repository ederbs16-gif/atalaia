# PROMPT — Atualização Automática via GitHub Releases

## Contexto
Projeto Atalaia em `C:\atalaia`. Stack: Python 3.11+, PySide6, MySQL, SQLAlchemy 2.x.
Ambiente: `.venv` ativado, `$env:PYTHONPATH = "src"` obrigatório.

**Pré-requisito:** Prompt de PyInstaller já executado.
`src/atalaia/version.py` com `__version__` já existe.
`src/atalaia/paths.py` com utilitários de caminho já existe.

Leia antes de qualquer edição:
- `src/atalaia/version.py`
- `src/atalaia/main.py`
- `src/atalaia/ui/main_window.py`
- `requirements.txt`

---

## CONTEXTO

Repositório GitHub público. A atualização automática funciona assim:
1. Em background (QThread), consulta a API pública do GitHub Releases
2. Compara versão atual com a mais recente
3. Se houver versão nova: exibe banner discreto na MainWindow
4. Operador clica "Atualizar": baixa o novo instalador em %TEMP%
5. Sistema fecha o próprio processo e executa o instalador
6. Instalador sobrescreve os arquivos e o sistema reabre na nova versão

Repositório: configurável em `config.ini` para não hardcodar owner/repo.
Atualmente público; no futuro pode se tornar privado (token opcional).

---

## PARTE 1 — Configuração do repositório

Em `config_local.py`, adicionar seção `[atualizacao]`:

```python
"atualizacao": {
    "owner": "",           # dono do repositório GitHub (ex: meuusuario)
    "repo": "",            # nome do repositório (ex: atalaia)
    "token": "",           # opcional, para repositório privado futuro
    "verificar_ao_iniciar": "true",
    "ultimo_check": "",    # ISO datetime do último check
}

def get_config_atualizacao() -> dict:
    """Retorna configurações de atualização."""
    # ler seção [atualizacao] do config.ini
```

Adicionar campos na aba de Configurações (seção existente, ou nova aba
"🔄 Atualização"):
- Owner do GitHub (QLineEdit)
- Nome do repositório (QLineEdit)
- Token (QLineEdit, EchoMode Password, opcional)
- Checkbox "Verificar atualizações ao iniciar" (marcado por padrão)

---

## PARTE 2 — Utilitário de atualização

Criar `src/atalaia/utils/atualizacao.py`:

```python
"""
Verificação e download de atualizações via GitHub Releases API.
Repositório público: sem necessidade de token.
Repositório privado: token opcional em config.ini.
"""
from __future__ import annotations
import json
import sys
import os
import subprocess
import tempfile
from pathlib import Path
from packaging.version import Version  # ou usar comparação manual


def _url_latest(owner: str, repo: str) -> str:
    return f"https://api.github.com/repos/{owner}/{repo}/releases/latest"


def verificar_atualizacao() -> dict | None:
    """
    Consulta a API do GitHub e retorna informações sobre nova versão,
    ou None se já estiver na versão mais recente ou ocorrer erro.

    Retorno quando há atualização:
    {
        "versao": "1.1.0",
        "url_download": "https://github.com/.../Atalaia_Setup_1.1.0.exe",
        "nome_arquivo": "Atalaia_Setup_1.1.0.exe",
        "tamanho_bytes": 12345678,
        "notas": "O que há de novo nesta versão...",
    }
    """
    import urllib.request
    from atalaia.version import __version__
    from atalaia.config_local import get_config_atualizacao

    cfg = get_config_atualizacao()
    owner = cfg.get("owner", "").strip()
    repo = cfg.get("repo", "").strip()
    token = cfg.get("token", "").strip()

    if not owner or not repo:
        return None  # não configurado

    try:
        url = _url_latest(owner, repo)
        req = urllib.request.Request(url)
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("User-Agent", f"Atalaia/{__version__}")
        if token:
            req.add_header("Authorization", f"Bearer {token}")

        with urllib.request.urlopen(req, timeout=10) as resp:
            dados = json.loads(resp.read())

        versao_remota = dados.get("tag_name", "").lstrip("v")
        if not versao_remota:
            return None

        # Comparar versões: se remota > local, há atualização
        if not _versao_mais_nova(versao_remota, __version__):
            return None

        # Encontrar o asset correto (instalador Windows)
        assets = dados.get("assets", [])
        asset = _encontrar_asset_windows(assets)
        if not asset:
            return None

        return {
            "versao": versao_remota,
            "url_download": asset["browser_download_url"],
            "nome_arquivo": asset["name"],
            "tamanho_bytes": asset.get("size", 0),
            "notas": dados.get("body", ""),
        }

    except Exception:
        return None  # erro de rede ou API: falha silenciosa


def _versao_mais_nova(remota: str, local: str) -> bool:
    """Compara versões semânticas X.Y.Z sem dependência externa."""
    def parse(v: str) -> tuple:
        try:
            return tuple(int(x) for x in v.split(".")[:3])
        except ValueError:
            return (0, 0, 0)
    return parse(remota) > parse(local)


def _encontrar_asset_windows(assets: list) -> dict | None:
    """
    Localiza o instalador Windows na lista de assets do release.
    Procura por arquivo .exe com 'setup' ou 'cliente' no nome (case-insensitive).
    """
    for asset in assets:
        nome = asset.get("name", "").lower()
        if nome.endswith(".exe") and ("setup" in nome or "cliente" in nome or "atalaia" in nome):
            return asset
    # Fallback: qualquer .exe
    for asset in assets:
        if asset.get("name", "").lower().endswith(".exe"):
            return asset
    return None


def baixar_e_instalar(info: dict, callback_progresso=None) -> None:
    """
    Baixa o instalador em %TEMP%, fecha o sistema e executa o instalador.
    callback_progresso(bytes_baixados, total_bytes): chamado durante download.

    ATENÇÃO: esta função encerra o processo atual via sys.exit().
    Chamar apenas após confirmação do usuário.
    """
    import urllib.request

    url = info["url_download"]
    nome = info["nome_arquivo"]
    token = ""
    try:
        from atalaia.config_local import get_config_atualizacao
        token = get_config_atualizacao().get("token", "")
    except Exception:
        pass

    caminho_temp = Path(tempfile.gettempdir()) / nome

    # Download com progresso
    req = urllib.request.Request(url)
    req.add_header("User-Agent", "Atalaia-Updater")
    if token:
        req.add_header("Authorization", f"Bearer {token}")

    with urllib.request.urlopen(req, timeout=60) as resp:
        total = int(resp.headers.get("Content-Length", 0))
        baixado = 0
        with open(caminho_temp, "wb") as f:
            while True:
                chunk = resp.read(8192)
                if not chunk:
                    break
                f.write(chunk)
                baixado += len(chunk)
                if callback_progresso:
                    callback_progresso(baixado, total)

    # Executar instalador e sair
    subprocess.Popen([str(caminho_temp)], shell=True)
    sys.exit(0)
```

---

## PARTE 3 — Worker de verificação em background

Criar `src/atalaia/ui/update_checker.py`:

```python
from PySide6.QtCore import QThread, Signal


class UpdateCheckerWorker(QThread):
    """
    Verifica atualizações em background sem bloquear a UI.
    Emite `atualizacao_disponivel` se houver nova versão.
    """
    atualizacao_disponivel = Signal(dict)

    def run(self):
        from atalaia.utils.atualizacao import verificar_atualizacao
        info = verificar_atualizacao()
        if info:
            self.atualizacao_disponivel.emit(info)
```

---

## PARTE 4 — Banner de atualização na MainWindow

Em `main_window.py`, adicionar banner discreto no topo:

```python
def _iniciar_verificacao_atualizacao(self):
    from atalaia.config_local import get_config_atualizacao
    cfg = get_config_atualizacao()
    if cfg.get("verificar_ao_iniciar", "true") != "true":
        return
    if not cfg.get("owner") or not cfg.get("repo"):
        return  # não configurado

    from atalaia.ui.update_checker import UpdateCheckerWorker
    self._update_worker = UpdateCheckerWorker()
    self._update_worker.atualizacao_disponivel.connect(
        self._on_atualizacao_disponivel
    )
    self._update_worker.start()

def _on_atualizacao_disponivel(self, info: dict):
    """Exibe banner de atualização disponível."""
    # Banner no topo da janela (QWidget oculto que aparece)
    self._banner_update.setText(
        f"🔄 Nova versão disponível: {info['versao']}  "
        f"[Atualizar agora]  [Ignorar]"
    )
    self._banner_update.setVisible(True)
    self._info_atualizacao = info

def _on_clicar_atualizar(self):
    from atalaia.utils.atualizacao import baixar_e_instalar
    info = self._info_atualizacao

    tamanho_mb = info["tamanho_bytes"] / 1024 / 1024
    resp = QMessageBox.question(
        self, "Atualizar Atalaia",
        f"Nova versão: {info['versao']}\n"
        f"Tamanho do download: {tamanho_mb:.1f} MB\n\n"
        f"O sistema será fechado durante a instalação.\n"
        f"Deseja continuar?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
    )
    if resp != QMessageBox.StandardButton.Yes:
        return

    # Dialog de progresso
    from PySide6.QtWidgets import QProgressDialog
    progresso = QProgressDialog(
        "Baixando atualização...", "Cancelar", 0, 100, self
    )
    progresso.setWindowModality(Qt.WindowModality.WindowModal)
    progresso.show()

    def on_progresso(baixado, total):
        if total > 0:
            pct = int(baixado / total * 100)
            progresso.setValue(pct)
            QApplication.processEvents()

    try:
        baixar_e_instalar(info, callback_progresso=on_progresso)
        # baixar_e_instalar chama sys.exit() — nunca chega aqui em sucesso
    except Exception as e:
        progresso.close()
        QMessageBox.critical(
            self, "Erro na atualização",
            f"Não foi possível baixar a atualização.\n\nErro: {e}"
        )
```

Chamar `_iniciar_verificacao_atualizacao()` no `__init__` da MainWindow,
após a janela estar configurada, usando `QTimer.singleShot(2000, ...)` para
não atrasar a abertura do sistema:

```python
QTimer.singleShot(2000, self._iniciar_verificacao_atualizacao)
```

---

## PARTE 5 — Workflow GitHub Actions para release automático

Criar `.github/workflows/release.yml`:

```yaml
name: Build e Release

on:
  push:
    tags:
      - 'v*.*.*'   # disparado ao criar tag como v1.1.0

jobs:
  build:
    runs-on: windows-latest

    steps:
      - uses: actions/checkout@v4

      - name: Instalar Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Instalar dependências
        run: |
          pip install -r requirements.txt
          pip install pyinstaller

      - name: Build executável
        env:
          PYTHONPATH: src
        run: |
          pyinstaller atalaia_cliente.spec --noconfirm

      - name: Criar Release
        uses: softprops/action-gh-release@v2
        with:
          files: dist/Atalaia/Atalaia.exe
          name: "Atalaia ${{ github.ref_name }}"
          body: |
            ## O que há de novo
            ${{ github.event.head_commit.message }}
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

**Como usar:** ao querer lançar uma nova versão:
1. Atualizar `__version__` em `version.py` (ex: "1.1.0")
2. Commitar e criar tag: `git tag v1.1.0 && git push origin v1.1.0`
3. O GitHub Actions builda automaticamente e cria o release com o `.exe`
4. Os clientes recebem o banner de atualização ao abrir o sistema

---

## Critérios de aceite
- [ ] `get_config_atualizacao()` lê owner/repo/token do config.ini
- [ ] `verificar_atualizacao()` retorna None quando não configurado
- [ ] `verificar_atualizacao()` retorna None em erro de rede (falha silenciosa)
- [ ] `_versao_mais_nova("1.1.0", "1.0.0")` retorna True
- [ ] `_versao_mais_nova("1.0.0", "1.0.0")` retorna False
- [ ] `UpdateCheckerWorker` roda em thread sem bloquear a UI
- [ ] Banner aparece apenas quando há versão mais nova
- [ ] Clicar "Ignorar" oculta o banner
- [ ] Clicar "Atualizar" exibe progresso e executa o instalador
- [ ] Erro de download exibido via QMessageBox sem encerrar o sistema
- [ ] Verificação inicia 2 segundos após a MainWindow abrir (não atrasa abertura)
- [ ] `.github/workflows/release.yml` presente no repositório
- [ ] Zero regressões nos testes existentes

## Testes
Criar `tests/test_atualizacao.py`:
- Teste de `_versao_mais_nova` com múltiplos casos (maior, igual, menor)
- Teste de `verificar_atualizacao` sem owner/repo configurado: retorna None
- Teste de `verificar_atualizacao` com mock de `urllib.request.urlopen`
  simulando resposta de release com versão maior
- Teste de `_encontrar_asset_windows` com lista de assets variados

Após tudo: `python -m pytest -v` — zero regressões.

## Restrições
- Verificação de atualização sempre em QThread, nunca bloqueando a UI
- Falhas de rede sempre silenciosas: nunca exibir erro de conexão pro operador
- `sys.exit()` em `baixar_e_instalar` só após confirmação explícita do usuário
- Usar `urllib.request` da stdlib para download (requests já instalado mas
  urllib é suficiente e evita dependência extra)
- Manter padrões do CLAUDE.md
