from __future__ import annotations

from pathlib import Path


def docx_para_pdf(caminho_docx: Path) -> Path:
    """
    Converte um .docx para .pdf usando o Microsoft Word via docx2pdf.

    Inicializa o COM apartment da thread antes de chamar o Word (obrigatório
    quando chamado de dentro de um QThread — COM não está inicializado por padrão
    em threads secundárias no Windows).

    Retorna o Path do PDF gerado (mesmo diretório e nome base do .docx).
    Lança FileNotFoundError se o arquivo não existir.
    Lança RuntimeError com mensagem legível em qualquer falha de conversão.
    """
    import pythoncom

    caminho_docx = Path(caminho_docx)
    if not caminho_docx.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_docx}")

    caminho_pdf = caminho_docx.with_suffix(".pdf")

    pythoncom.CoInitialize()
    try:
        from docx2pdf import convert
        convert(str(caminho_docx), str(caminho_pdf))
    except Exception as exc:
        raise RuntimeError(
            "Falha ao converter para PDF. "
            "Verifique se o Word está instalado e o arquivo não está aberto."
        ) from exc
    finally:
        pythoncom.CoUninitialize()

    return caminho_pdf
