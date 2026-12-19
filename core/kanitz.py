"""Termômetro de insolvência de Kanitz.

FI = 0,05 X1 + 1,65 X2 + 3,55 X3 - 1,06 X4 - 0,33 X5

A Liquidez Geral (X2) segue a definição original do modelo, com o Realizável a
Longo Prazo. Difere do indicador de Liquidez Geral do sistema, que segue o PDF.
"""

import pandas as pd

from .demonstracoes import Demonstracoes
from .indicadores import dividir

LINHAS = (
    ("X1 - Lucro Líquido / PL", "índice"),
    ("X2 - (AC + RLP) / (PC + PNC)", "índice"),
    ("X3 - (AC - Estoques) / PC", "índice"),
    ("X4 - AC / PC", "índice"),
    ("X5 - (PC + PNC) / PL", "índice"),
    ("Fator de Insolvência (FI)", "índice"),
)
FI = LINHAS[5][0]
PESOS = (0.05, 1.65, 3.55, -1.06, -0.33)


def classificar(fator: float) -> str:
    """Solvente (FI >= 0), Penumbra (-3 <= FI < 0) ou Insolvente (FI < -3)."""
    if pd.isna(fator):
        return "n/d"
    if fator >= 0:
        return "Solvente"
    return "Penumbra" if fator >= -3 else "Insolvente"


def calcular(dem: Demonstracoes) -> pd.DataFrame:
    c = dem.conta
    ac, pc = c("1.1"), c("2.1")
    terceiros = pc + c("2.2")
    pl = c("2.3").where(c("2.3") > 0)  # o modelo não se aplica a PL negativo ou nulo
    x = [
        dividir(c("3.14"), pl),
        dividir(ac + c("1.2.1"), terceiros),
        dividir(ac - c("1.1.4"), pc),
        dividir(ac, pc),
        dividir(terceiros, pl),
    ]
    fator = sum(peso * serie for peso, serie in zip(PESOS, x))
    tabela = pd.DataFrame([*x, fator], index=[nome for nome, _ in LINHAS])
    tabela.columns = dem.periodos
    return tabela
