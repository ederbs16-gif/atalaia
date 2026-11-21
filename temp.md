# PROMPT — PDV: Recuperação de Venda via Arquivo JSON Local

## Contexto
Projeto Atalaia em `C:\atalaia`. Stack: Python 3.11+, PySide6, MySQL, SQLAlchemy 2.x.
Ambiente: `.venv` ativado, `$env:PYTHONPATH = "src"` obrigatório. Rode `@CLAUDE.md` antes de começar.

Leia antes de qualquer edição:
- `src/atalaia/modules/pdv/ui/tela_pdv.py`
- `src/atalaia/modules/pdv/service.py`
- `src/atalaia/config_local.py`

---

## CONTEXTO

Sistema com 3 PCs em rede usando MySQL compartilhado. Cada PC tem seu PDV
independente. O rascunho de venda deve ser LOCAL por PC, não no banco compartilhado.

**Solução: arquivo JSON local por PC.**

- Ao lançar/alterar item: sobrescreve `pdv_rascunho.json` localmente
- Ao finalizar ou cancelar venda: deleta o arquivo
- Ao abrir o PDV: verifica se o arquivo existe e tem itens → pergunta recuperar

O arquivo fica na mesma pasta do `config.ini` (pasta local do sistema, ex: `C:\atalaia\`).

---

## PARTE 1 — Utilitário de rascunho local

Criar `src/atalaia/modules/pdv/rascunho.py`:

```python
"""
Rascunho local do PDV — persiste itens da venda em arquivo JSON local.
Cada PC tem seu próprio arquivo, independente dos outros PCs na rede.
"""
from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime


def _caminho_rascunho() -> Path:
    """Retorna o caminho do arquivo de rascunho local."""
    from atalaia.config_local import get_pasta_config
    return get_pasta_config() / "pdv_rascunho.json"


def rascunho_salvar(itens: list[dict]) -> None:
    """
    Sobrescreve o arquivo de rascunho com o estado atual da venda.
    Chamado a cada modificação na lista de itens (lançamento, cancelamento).
    """
    caminho = _caminho_rascunho()
    dados = {
        "salvo_em": datetime.now().isoformat(),
        "itens": itens,
    }
    caminho.write_text(
        json.dumps(dados, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )


def rascunho_limpar() -> None:
    """
    Remove o arquivo de rascunho.
    Chamado ao finalizar ou cancelar a venda.
    """
    caminho = _caminho_rascunho()
    if caminho.exists():
        caminho.unlink()


def rascunho_existe() -> bool:
    """Retorna True se há um rascunho com itens salvo."""
    caminho = _caminho_rascunho()
    if not caminho.exists():
        return False
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        return len(dados.get("itens", [])) > 0
    except Exception:
        return False


def rascunho_carregar() -> list[dict]:
    """
    Lê e retorna os itens do rascunho.
    Retorna lista vazia se arquivo não existir ou estiver corrompido.
    """
    caminho = _caminho_rascunho()
    if not caminho.exists():
        return []
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        return dados.get("itens", [])
    except Exception:
        # Arquivo corrompido: limpar e retornar vazio
        rascunho_limpar()
        return []


def rascunho_info() -> dict | None:
    """
    Retorna metadados do rascunho (qtd de itens, horário do último save).
    Retorna None se não houver rascunho.
    """
    caminho = _caminho_rascunho()
    if not caminho.exists():
        return None
    try:
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        itens = dados.get("itens", [])
        if not itens:
            return None
        return {
            "qtd_itens": len(itens),
            "salvo_em": dados.get("salvo_em", ""),
            "total": sum(i.get("total", 0) for i in itens),
        }
    except Exception:
        return None
```

### Garantir que `get_pasta_config()` existe em `config_local.py`

Verificar se `get_pasta_config()` já existe. Se não:

```python
def get_pasta_config() -> Path:
    """Retorna a pasta onde o config.ini está salvo (pasta local do sistema)."""
    from pathlib import Path
    # Mesma lógica usada para encontrar o config.ini
    # Normalmente: pasta do executável ou C:\atalaia\
    return Path(__file__).parent.parent.parent  # ajustar conforme estrutura real
```

Leia `config_local.py` para entender onde o `config.ini` é salvo e usar
o mesmo caminho base para o `pdv_rascunho.json`.

---

## PARTE 2 — Integração no PDV

### 2.1 Ao lançar item
Em `_lancar_item()`, após adicionar à lista `self._itens`:

```python
from atalaia.modules.pdv.rascunho import rascunho_salvar
rascunho_salvar(self._itens)
```

### 2.2 Ao cancelar item (F4)
Em `_cancelar_item()`, após remover da lista:

```python
from atalaia.modules.pdv.rascunho import rascunho_salvar
rascunho_salvar(self._itens)
```

### 2.3 Ao cancelar venda inteira (F5)
Em `_cancelar_venda()`, após limpar `self._itens`:

```python
from atalaia.modules.pdv.rascunho import rascunho_limpar
rascunho_limpar()
```

### 2.4 Ao finalizar venda com sucesso
Em `_confirmar_venda()`, após baixar estoque e salvar a venda no banco:

```python
from atalaia.modules.pdv.rascunho import rascunho_limpar
rascunho_limpar()
```

### 2.5 Ao abrir o PDV — verificação e recuperação
Em `tela_pdv.py`, no `showEvent`:

```python
from PySide6.QtCore import QTimer

def showEvent(self, event):
    super().showEvent(event)
    if not getattr(self, "_verificacao_rascunho_feita", False):
        self._verificacao_rascunho_feita = True
        QTimer.singleShot(300, self._verificar_rascunho)

def _verificar_rascunho(self):
    from atalaia.modules.pdv.rascunho import (
        rascunho_existe, rascunho_carregar,
        rascunho_limpar, rascunho_info
    )

    if not rascunho_existe():
        return

    info = rascunho_info()
    qtd = info["qtd_itens"]
    total = info["total"]
    salvo_em = info["salvo_em"][:16].replace("T", " ") if info["salvo_em"] else ""

    resp = QMessageBox.question(
        self,
        "Venda Não Finalizada",
        f"Existe uma venda anterior não finalizada:\n\n"
        f"  Itens: {qtd}\n"
        f"  Total: R$ {total:.2f}\n"
        f"  Salva em: {salvo_em}\n\n"
        "Deseja recuperá-la?",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.Yes,
    )

    if resp == QMessageBox.StandardButton.Yes:
        self._itens = rascunho_carregar()
        self._atualizar_lista_itens()
        self._atualizar_totais()
    else:
        rascunho_limpar()
        self._itens = []
        self._atualizar_lista_itens()
        self._atualizar_totais()
```

---

## PARTE 3 — Remover implementação anterior

Localizar e remover qualquer código de recuperação baseado em:
- `buscar_venda_pendente()` via banco
- `status='em_andamento'` ou `status='em_finalizacao'` para recuperação
- `_restaurar_venda(venda)` baseado em objeto do banco

Manter o campo `status` na tabela de vendas se já existir — apenas
parar de usá-lo para recuperação de rascunho. A nova lógica usa
exclusivamente o arquivo JSON local.

Também remover (se existir) qualquer migration `add_table_pdv_rascunho`
que tenha criado tabela no banco compartilhado para esse fim.
Se a migration já foi aplicada, criar nova migration para dropar a tabela:
```bash
alembic revision -m "drop_table_pdv_rascunho"
# Editar manualmente: op.drop_table('pdv_rascunho')
alembic upgrade head
```

---

## Critérios de aceite
- [ ] `pdv_rascunho.json` criado na pasta local ao lançar primeiro item
- [ ] Arquivo atualizado a cada item lançado ou cancelado
- [ ] Arquivo deletado ao finalizar venda com sucesso
- [ ] Arquivo deletado ao cancelar venda (F5)
- [ ] Ao abrir PDV com arquivo existente: dialog com qtd de itens, total e horário
- [ ] Recuperar: lista de itens restaurada corretamente com quantidades e preços
- [ ] Descartar: arquivo deletado, PDV abre limpo
- [ ] Ao abrir PDV sem arquivo: nenhuma mensagem exibida
- [ ] Arquivo corrompido: tratado silenciosamente, PDV abre limpo
- [ ] Três PCs simultâneos: cada um tem seu próprio arquivo local independente
- [ ] Zero regressões nos testes existentes

## Testes
Criar `tests/test_pdv_rascunho.py`:

```python
import json
from pathlib import Path
import pytest

def test_salvar_e_carregar(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "atalaia.modules.pdv.rascunho._caminho_rascunho",
        lambda: tmp_path / "rascunho.json"
    )
    from atalaia.modules.pdv.rascunho import rascunho_salvar, rascunho_carregar
    itens = [{"nome": "Produto A", "quantidade": 2, "total": 10.0}]
    rascunho_salvar(itens)
    assert rascunho_carregar() == itens

def test_limpar(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "atalaia.modules.pdv.rascunho._caminho_rascunho",
        lambda: tmp_path / "rascunho.json"
    )
    from atalaia.modules.pdv.rascunho import rascunho_salvar, rascunho_limpar, rascunho_existe
    rascunho_salvar([{"nome": "X", "quantidade": 1, "total": 5.0}])
    assert rascunho_existe()
    rascunho_limpar()
    assert not rascunho_existe()

def test_arquivo_corrompido(tmp_path, monkeypatch):
    caminho = tmp_path / "rascunho.json"
    caminho.write_text("conteudo invalido json {{{{", encoding="utf-8")
    monkeypatch.setattr(
        "atalaia.modules.pdv.rascunho._caminho_rascunho",
        lambda: caminho
    )
    from atalaia.modules.pdv.rascunho import rascunho_carregar
    # Não deve lançar exceção, retorna lista vazia
    assert rascunho_carregar() == []

def test_sem_arquivo(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "atalaia.modules.pdv.rascunho._caminho_rascunho",
        lambda: tmp_path / "inexistente.json"
    )
    from atalaia.modules.pdv.rascunho import rascunho_existe, rascunho_carregar
    assert not rascunho_existe()
    assert rascunho_carregar() == []
```

Após tudo: `python -m pytest -v` — zero regressões.

## Restrições
- Arquivo JSON sempre na pasta LOCAL do PC, nunca em pasta de rede compartilhada
- Nunca usar o banco MySQL compartilhado para o rascunho
- `rascunho_limpar()` chamado em TODOS os caminhos de encerramento da venda
- Arquivo corrompido nunca deve impedir a abertura do PDV
- Manter padrões do CLAUDE.md
