import io
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from core.analise import analisar_arquivos  # noqa: E402

DADOS = RAIZ / "dados"


@pytest.fixture(scope="session")
def resultado():
    """Análise dos dados de exemplo (períodos 2023, 2024 e 2025)."""
    return analisar_arquivos(DADOS / "exemplo_bp.csv", DADOS / "exemplo_dre.csv")


def arquivo_csv(texto: str, nome: str = "teste.csv", codificacao: str = "utf-8"):
    """Arquivo em memória, como o enviado pelo Streamlit."""
    arquivo = io.BytesIO(texto.encode(codificacao))
    arquivo.name = nome
    return arquivo


def montar_csv(contas: dict, periodos=("2025",)) -> str:
    linhas = ["Código;" + ";".join(periodos)]
    for codigo, valores in contas.items():
        valores = valores if isinstance(valores, (list, tuple)) else [valores]
        linhas.append(";".join([codigo, *map(str, valores)]))
    return "\n".join(linhas)


def analisar_contas(bp: dict, dre: dict, periodos=("2025",)):
    return analisar_arquivos(
        arquivo_csv(montar_csv(bp, periodos), "bp.csv"), arquivo_csv(montar_csv(dre, periodos), "dre.csv")
    )


BP_MINIMO = {"1.1": 1000, "1.2": 500, "2.1": 600, "2.2": 300, "2.3": 600}
DRE_MINIMA = {"3.03": 2000, "3.04": 1200, "3.14": 100}
