"""Formatação numérica no padrão brasileiro."""

import math
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd

NAO_DISPONIVEL = "n/d"


def numero(valor, casas: int = 2) -> str:
    """1234.5 -> '1.234,50'. Valores ausentes resultam em 'n/d'."""
    if valor is None or not math.isfinite(valor):
        return NAO_DISPONIVEL
    # Arredondamento comercial (1,625 -> 1,63), em vez do arredondamento binário do float.
    exato = Decimal(repr(float(valor))).quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
    texto = f"{exato:,.{casas}f}"
    texto = texto.replace(",", "§").replace(".", ",").replace("§", ".")
    # Evita a apresentação de "-0,00".
    if texto.startswith("-") and not texto.strip("-0,."):
        texto = texto[1:]
    return texto


def formatar(valor, unidade: str) -> str:
    """Formata o valor conforme a unidade: '%', 'R$', 'dias' ou 'índice'."""
    texto = numero(valor, 1 if unidade == "dias" else 2)
    if texto == NAO_DISPONIVEL:
        return texto
    if unidade == "%":
        return f"{texto}%"
    if unidade == "R$":
        return f"R$ {texto}"
    if unidade == "dias":
        return f"{texto} dias"
    return texto


def formatar_tabela(tabela: pd.DataFrame, unidade: str) -> pd.DataFrame:
    """Aplica a mesma unidade a todas as células numéricas da tabela."""
    return tabela.apply(lambda coluna: coluna.map(lambda v: formatar(v, unidade)))


def formatar_linhas(tabela: pd.DataFrame, unidades) -> pd.DataFrame:
    """Formata cada linha com a respectiva unidade (lista na ordem das linhas)."""
    linhas = [[formatar(v, u) for v in valores] for valores, u in zip(tabela.values, unidades)]
    return pd.DataFrame(linhas, index=tabela.index, columns=tabela.columns)
