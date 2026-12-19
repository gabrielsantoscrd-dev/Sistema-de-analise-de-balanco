"""Relatório em Excel."""

import io
import math

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import capital_giro, dupont, kanitz
from .analise import Resultado
from .formatacao import NAO_DISPONIVEL
from .indicadores import INDICADORES

COR_CABECALHO = PatternFill("solid", fgColor="1F3864")
FONTE_CABECALHO = Font(bold=True, color="FFFFFF")
FORMATO_NUMERO = "#,##0.00"


def _escrever(aba, linha: list):
    aba.append([NAO_DISPONIVEL if isinstance(v, float) and not math.isfinite(v) else v for v in linha])
    for celula in aba[aba.max_row]:
        if isinstance(celula.value, str):
            # Textos vindos do arquivo do usuário nunca são interpretados como fórmula.
            celula.data_type = "s"
        elif isinstance(celula.value, float):
            celula.number_format = FORMATO_NUMERO


def _aba(pasta, titulo: str, cabecalho: list, linhas: list, larguras: list | None = None):
    aba = pasta.create_sheet(titulo)
    _escrever(aba, cabecalho)
    for celula in aba[1]:
        celula.fill, celula.font = COR_CABECALHO, FONTE_CABECALHO
    for linha in linhas:
        _escrever(aba, linha)
    larguras = larguras or [12, 46]
    for i in range(1, len(cabecalho) + 1):
        aba.column_dimensions[get_column_letter(i)].width = larguras[i - 1] if i <= len(larguras) else 18
    aba.freeze_panes = "B2"
    return aba


def _por_conta(pasta, titulo, tabela, descricoes):
    linhas = [[c, descricoes.get(c, c), *map(float, v)] for c, v in zip(tabela.index, tabela.values)]
    _aba(pasta, titulo, ["Código", "Conta", *tabela.columns], linhas)


def _por_linha(pasta, titulo, tabela, linhas_modulo, extra=None):
    linhas = [
        [nome, unidade, *map(float, v)]
        for (nome, unidade), v in zip(linhas_modulo, tabela.values)
    ]
    if extra:
        linhas.append(extra)
    _aba(pasta, titulo, ["Item", "Unidade", *tabela.columns], linhas, [52, 10])


def gerar(res: Resultado, empresa: str) -> bytes:
    """Gera a pasta de trabalho completa e devolve o conteúdo do arquivo."""
    dem = res.dem
    pasta = Workbook()
    pasta.remove(pasta.active)

    linhas = [
        [i.grupo, i.nome, i.unidade, *map(float, res.indicadores.loc[i.chave]), i.formula]
        for i in INDICADORES
    ]
    resumo = _aba(
        pasta, "Indicadores", ["Grupo", "Indicador", "Unidade", *dem.periodos, "Fórmula"], linhas, [16, 42, 10]
    )
    resumo.column_dimensions[get_column_letter(resumo.max_column)].width = 70
    resumo.insert_rows(1, 2)
    resumo["A1"] = f"Análise de balanço - {empresa}"
    resumo["A1"].data_type = "s"
    resumo["A1"].font = Font(bold=True, size=14)
    resumo.freeze_panes = "D4"

    _por_conta(pasta, "Vertical BP", res.vertical_bp, dem.descricoes)
    _por_conta(pasta, "Horizontal BP", res.horizontal_bp, dem.descricoes)
    _por_conta(pasta, "Vertical DRE", res.vertical_dre, dem.descricoes)
    _por_conta(pasta, "Horizontal DRE", res.horizontal_dre, dem.descricoes)
    _por_linha(pasta, "DuPont", res.dupont, dupont.LINHAS)
    _por_linha(
        pasta, "Capital de Giro", res.capital_giro, capital_giro.LINHAS,
        ["Situação financeira", "", *res.situacao_giro.values()],
    )
    _por_linha(
        pasta, "Kanitz", res.kanitz, kanitz.LINHAS,
        ["Classificação", "", *res.situacao_kanitz.values()],
    )
    diagnostico = _aba(
        pasta, "Diagnóstico", ["Nível", "Área", "Mensagem"],
        [[a.nivel, a.area, a.mensagem] for a in res.diagnostico], [14, 18, 110],
    )
    for linha in diagnostico.iter_rows(min_row=2):
        linha[2].alignment = Alignment(wrap_text=True, vertical="top")
    _por_conta(pasta, "BP", dem.bp, dem.descricoes)
    _por_conta(pasta, "DRE", dem.dre, dem.descricoes)
    if dem.avisos:
        _aba(pasta, "Avisos", ["Aviso"], [[a] for a in dem.avisos], [130])

    saida = io.BytesIO()
    pasta.save(saida)
    return saida.getvalue()
