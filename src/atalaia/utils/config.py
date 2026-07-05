"""Shim de conveniência — re-exporta funções de config local."""
from atalaia.config_local import get_pasta_docs, set_pasta_docs

__all__ = ["get_pasta_docs", "set_pasta_docs"]
