"""Gráficos estáticos (PNG) utilizados no relatório em PDF."""

import io

import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

from .analise import Resultado, serie_capital_giro, serie_contas, serie_indicadores
from .formatacao import numero

# Paleta categórica validada para daltonismo (ordem fixa).
CORES = ("#257de0", "#f47230", "#00b894")
MARCADORES = ("o", "s", "^")


def _grafico(dados: pd.DataFrame, tipo: str, titulo: str, casas: int) -> bytes:
    figura = Figure(figsize=(7.0, 3.0), dpi=180, layout="constrained")
    eixo = figura.subplots()
    posicoes = np.arange(len(dados.index))
    largura = 0.8 / len(dados.columns)
    for i, coluna in enumerate(dados.columns):
        if tipo == "barras":
            deslocamento = (i - (len(dados.columns) - 1) / 2) * largura
            eixo.bar(posicoes + deslocamento, dados[coluna], largura * 0.92, label=coluna, color=CORES[i])
        else:
            eixo.plot(posicoes, dados[coluna], marker=MARCADORES[i], linewidth=2, label=coluna, color=CORES[i])
    eixo.set_title(titulo, loc="left", fontsize=11, color="#191919")
    eixo.set_xticks(posicoes, dados.index)
    eixo.yaxis.set_major_formatter(FuncFormatter(lambda v, _: numero(v, casas)))
    eixo.tick_params(labelsize=8, colors="#666666", length=0)
    eixo.grid(axis="y", color="#e5e5e5", linewidth=0.6)
    eixo.set_axisbelow(True)
    eixo.axhline(0, color="#999999", linewidth=0.8)
    for borda in eixo.spines.values():
        borda.set_visible(False)
    figura.legend(loc="outside lower center", ncols=len(dados.columns), fontsize=8, frameon=False)
    saida = io.BytesIO()
    figura.savefig(saida, format="png")
    return saida.getvalue()


def graficos_principais(res: Resultado) -> list:
    """Lista de imagens PNG com os gráficos do relatório."""
    return [
        _grafico(
            serie_contas(res, {"3.03": "Receita Líquida", "3.14": "Lucro Líquido"}),
            "barras", "Receita Líquida e Lucro Líquido (R$)", 0,
        ),
        _grafico(serie_indicadores(res, ["mb", "mo", "ml"]), "linhas", "Margens (%)", 1),
        _grafico(serie_indicadores(res, ["lc", "ls", "li"]), "linhas", "Índices de liquidez", 2),
        _grafico(serie_capital_giro(res), "barras", "Capital de giro - modelo Fleuriet (R$)", 0),
    ]
