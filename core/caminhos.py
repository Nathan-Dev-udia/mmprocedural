"""Pastas do projeto, para os módulos acharem os dados de qualquer lugar onde estejam."""

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA_DADOS = RAIZ / "dados"
PASTA_STATIC = RAIZ / "static"
