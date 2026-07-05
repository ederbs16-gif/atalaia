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
