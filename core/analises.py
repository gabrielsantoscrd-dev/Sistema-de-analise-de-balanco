"""Análises vertical e horizontal."""

import pandas as pd

from .demonstracoes import Demonstracoes


def _sem_linhas_vazias(tabela: pd.DataFrame) -> pd.DataFrame:
    return tabela[tabela.notna().any(axis=1) & (tabela.fillna(0) != 0).any(axis=1)]


def vertical_bp(dem: Demonstracoes) -> pd.DataFrame:
    """Conta / Total do Ativo (grupo 1) ou Total do Passivo e PL (grupo 2), em %."""
    bp = _sem_linhas_vazias(dem.bp)
    linhas = {}
    for codigo, linha in bp.iterrows():
        total = dem.bp.loc[codigo.split(".")[0]]
        linhas[codigo] = linha / total.where(total != 0) * 100
    return pd.DataFrame.from_dict(linhas, orient="index", columns=bp.columns)


def vertical_dre(dem: Demonstracoes) -> pd.DataFrame:
    """Conta de resultado / Receita Operacional Líquida, em %."""
    dre = _sem_linhas_vazias(dem.dre)
    receita = dem.dre.loc["3.03"]
    return dre.div(receita.where(receita != 0), axis=1) * 100


def horizontal(tabela: pd.DataFrame) -> pd.DataFrame:
    """Variação em relação ao período anterior: (atual / anterior - 1) x 100.

    Sem valor quando a base é zero ou negativa, pois o percentual seria enganoso.
    """
    tabela = _sem_linhas_vazias(tabela)
    colunas = {}
    for anterior, atual in zip(tabela.columns, tabela.columns[1:]):
        base = tabela[anterior]
        colunas[f"{atual} / {anterior}"] = (tabela[atual] / base.where(base > 0) - 1) * 100
    return pd.DataFrame(colunas, index=tabela.index)
