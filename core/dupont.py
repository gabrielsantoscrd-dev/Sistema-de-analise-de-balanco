"""Análise DuPont (três fatores): ROE = Margem Líquida x Giro x Alavancagem."""

import pandas as pd

from .demonstracoes import Demonstracoes
from .indicadores import dividir

LINHAS = (
    ("Margem Líquida", "%"),
    ("Giro do Ativo", "índice"),
    ("Retorno sobre o Ativo (ROA)", "%"),
    ("Multiplicador de Alavancagem (Ativo / PL)", "índice"),
    ("Retorno sobre o PL (ROE)", "%"),
)


def calcular(dem: Demonstracoes) -> pd.DataFrame:
    receita, lucro, ativo = dem.conta("3.03"), dem.conta("3.14"), dem.conta("1")
    pl = dem.conta("2.3")
    margem = dividir(lucro, receita)
    giro = dividir(receita, ativo)
    multiplicador = dividir(ativo, pl.where(pl > 0))
    valores = [margem * 100, giro, margem * giro * 100, multiplicador, margem * giro * multiplicador * 100]
    tabela = pd.DataFrame(valores, index=[nome for nome, _ in LINHAS])
    tabela.columns = dem.periodos
    return tabela
