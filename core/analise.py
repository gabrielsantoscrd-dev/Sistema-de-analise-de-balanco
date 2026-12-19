"""Executa todas as análises e prepara as tabelas de apresentação."""

from dataclasses import dataclass

import pandas as pd

from . import analises, capital_giro, diagnostico, dupont, indicadores, kanitz
from .demonstracoes import Demonstracoes, montar
from .formatacao import formatar_linhas, formatar_tabela


@dataclass
class Resultado:
    dem: Demonstracoes
    indicadores: pd.DataFrame
    vertical_bp: pd.DataFrame
    horizontal_bp: pd.DataFrame
    vertical_dre: pd.DataFrame
    horizontal_dre: pd.DataFrame
    dupont: pd.DataFrame
    capital_giro: pd.DataFrame
    situacao_giro: dict
    kanitz: pd.DataFrame
    situacao_kanitz: dict
    diagnostico: list


def analisar(dem: Demonstracoes, dias: int = 360) -> Resultado:
    ind = indicadores.calcular(dem, dias)
    giro = capital_giro.calcular(dem)
    fator = kanitz.calcular(dem)
    return Resultado(
        dem=dem,
        indicadores=ind,
        vertical_bp=analises.vertical_bp(dem),
        horizontal_bp=analises.horizontal(dem.bp),
        vertical_dre=analises.vertical_dre(dem),
        horizontal_dre=analises.horizontal(dem.dre),
        dupont=dupont.calcular(dem),
        capital_giro=giro,
        situacao_giro=capital_giro.situacao(giro),
        kanitz=fator,
        situacao_kanitz={p: kanitz.classificar(fator.loc[kanitz.FI, p]) for p in dem.periodos},
        diagnostico=diagnostico.gerar(dem, ind, giro, fator),
    )


def analisar_arquivos(fonte_bp, fonte_dre, dias: int = 360, nome_bp=None, nome_dre=None) -> Resultado:
    return analisar(montar(fonte_bp, fonte_dre, nome_bp, nome_dre), dias)


def _com_descricao(tabela: pd.DataFrame, dem: Demonstracoes, formatada: pd.DataFrame) -> pd.DataFrame:
    formatada.insert(0, "Conta", [dem.descricoes.get(c, c) for c in tabela.index])
    formatada.index.name = "Código"
    return formatada.reset_index()


def tabela_contas(tabela: pd.DataFrame, dem: Demonstracoes, unidade: str) -> pd.DataFrame:
    """Tabela por conta (código, nome e valores formatados)."""
    return _com_descricao(tabela, dem, formatar_tabela(tabela, unidade))


def tabela_indicadores(res: Resultado, grupo: str) -> pd.DataFrame:
    selecionados = [i for i in indicadores.INDICADORES if i.grupo == grupo]
    tabela = res.indicadores.loc[[i.chave for i in selecionados]]
    tabela = formatar_linhas(tabela, [i.unidade for i in selecionados])
    tabela.index = [i.nome for i in selecionados]
    return tabela


def tabela_linhas(tabela: pd.DataFrame, linhas) -> pd.DataFrame:
    """Formata tabelas cujas linhas seguem a lista (nome, unidade) do módulo."""
    return formatar_linhas(tabela, [unidade for _, unidade in linhas])


def grupos_indicadores() -> list:
    return list(dict.fromkeys(i.grupo for i in indicadores.INDICADORES))


def serie_indicadores(res: Resultado, chaves) -> pd.DataFrame:
    """Dados para gráficos: períodos nas linhas, indicadores nas colunas."""
    dados = res.indicadores.loc[list(chaves)].T
    dados.columns = [indicadores.POR_CHAVE[c].nome for c in chaves]
    return dados


def serie_contas(res: Resultado, codigos: dict) -> pd.DataFrame:
    """Dados para gráficos a partir de contas: {código: rótulo}."""
    return pd.DataFrame({rotulo: res.dem.conta(codigo) for codigo, rotulo in codigos.items()})


def serie_capital_giro(res: Resultado) -> pd.DataFrame:
    dados = res.capital_giro.loc[[capital_giro.CPL, capital_giro.NCG, capital_giro.ST]].T
    dados.columns = ["Capital Permanente Líquido", "Necessidade de Capital de Giro", "Saldo em Tesouraria"]
    return dados
