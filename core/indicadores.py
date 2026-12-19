"""Indicadores de análise de balanço.

Referência: principais_fórmulas_análise_balanço.pdf. Percentuais são devolvidos
em pontos percentuais (12,0 = 12%). Valores não calculáveis são NaN.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .demonstracoes import Demonstracoes

# Dias de cada período, para os prazos médios (ano comercial de 360 dias).
DIAS_POR_PERIODICIDADE = {"Anual": 360, "Semestral": 180, "Trimestral": 90, "Mensal": 30}


@dataclass(frozen=True)
class Indicador:
    chave: str
    nome: str
    grupo: str
    unidade: str  # '%', 'R$', 'dias' ou 'índice'
    formula: str


INDICADORES = (
    Indicador("mb", "Margem Bruta", "Margens", "%", "Lucro Bruto / Receita Líquida x 100"),
    Indicador("mo", "Margem Operacional", "Margens", "%", "Lucro Operacional (EBIT) / Receita Líquida x 100"),
    Indicador("ml", "Margem Líquida", "Margens", "%", "Lucro Líquido / Receita Líquida x 100"),
    Indicador("mebitda", "Margem EBITDA", "Margens", "%", "(EBIT + Depreciação e Amortização) / Receita Líquida x 100"),
    Indicador("cgl", "Capital de Giro Líquido", "Liquidez", "R$", "Ativo Circulante - Passivo Circulante"),
    Indicador("lg", "Liquidez Geral", "Liquidez", "índice", "(Ativo Circulante + Ativo Não Circulante) / (PC + PNC)"),
    Indicador("lc", "Liquidez Corrente", "Liquidez", "índice", "Ativo Circulante / Passivo Circulante"),
    Indicador("ls", "Liquidez Seca", "Liquidez", "índice", "(Ativo Circulante - Estoques) / Passivo Circulante"),
    Indicador("li", "Liquidez Imediata", "Liquidez", "índice", "(Caixa + Aplicações de Curto Prazo) / Passivo Circulante"),
    Indicador("gs", "Grau de Solvência", "Liquidez", "%", "Ativo Total / (PC + PNC) x 100"),
    Indicador("ipl", "Imobilização do Patrimônio Líquido", "Estrutura", "%", "(Investimentos + Imobilizado + Intangível) / PL x 100"),
    Indicador("pct", "Participação de Capital de Terceiros", "Estrutura", "%", "(PC + PNC) / PL x 100"),
    Indicador("ce", "Composição do Endividamento", "Estrutura", "%", "PC / (PC + PNC) x 100"),
    Indicador("roe", "Retorno sobre o Patrimônio Líquido (ROE)", "Rentabilidade", "%", "Lucro Líquido / PL x 100"),
    Indicador("roa", "Retorno sobre o Ativo (ROA)", "Rentabilidade", "%", "Lucro Líquido / Ativo Total x 100"),
    Indicador("ga", "Giro do Ativo", "Rentabilidade", "índice", "Receita Líquida / Ativo Total"),
    Indicador("pmre", "Prazo Médio de Renovação de Estoques", "Rotatividade", "dias", "Estoque Médio / CMV x dias"),
    Indicador("pmrv", "Prazo Médio de Recebimento de Vendas", "Rotatividade", "dias", "Contas a Receber Médio / Receita Líquida x dias"),
    Indicador("pmpf", "Prazo Médio de Pagamento a Fornecedores", "Rotatividade", "dias", "Fornecedores Médio / Compras x dias"),
    Indicador("co", "Ciclo Operacional", "Rotatividade", "dias", "PMRE + PMRV"),
    Indicador("cf", "Ciclo Financeiro", "Rotatividade", "dias", "Ciclo Operacional - PMPF"),
)

POR_CHAVE = {i.chave: i for i in INDICADORES}


def dividir(numerador: pd.Series, denominador: pd.Series) -> pd.Series:
    """Divisão que devolve NaN quando o denominador é zero ou não está disponível."""
    return numerador / denominador.where(denominador != 0)


def _prazo(saldo_medio: pd.Series, fluxo: pd.Series, dias: int) -> pd.Series:
    """Prazo médio em dias. Saldo médio zero resulta em prazo zero."""
    prazo = dividir(saldo_medio, fluxo.where(fluxo > 0)) * dias
    return prazo.mask(saldo_medio == 0, 0.0)


def calcular(dem: Demonstracoes, dias: int = 360) -> pd.DataFrame:
    """Devolve uma tabela com um indicador por linha e um período por coluna."""
    c = dem.conta
    at, ac, anc = c("1"), c("1.1"), c("1.2")
    pc, pnc, pl = c("2.1"), c("2.2"), c("2.3")
    terceiros = pc + pnc
    pl_positivo = pl.where(pl > 0)  # índices sobre PL negativo não têm significado
    receita, lucro, ebit = c("3.03"), c("3.14"), c("3.09")

    v = {}
    v["mb"] = dividir(c("3.05"), receita) * 100
    v["mo"] = dividir(ebit, receita) * 100
    v["ml"] = dividir(lucro, receita) * 100
    v["mebitda"] = dividir(ebit + c("3.08"), receita) * 100

    v["cgl"] = ac - pc
    v["lg"] = dividir(ac + anc, terceiros)
    v["lc"] = dividir(ac, pc)
    v["ls"] = dividir(ac - c("1.1.4"), pc)
    v["li"] = dividir(c("1.1.1") + c("1.1.2"), pc)
    v["gs"] = dividir(at, terceiros) * 100

    v["ipl"] = dividir(c("1.2.2") + c("1.2.3") + c("1.2.4"), pl_positivo) * 100
    v["pct"] = dividir(terceiros, pl_positivo) * 100
    v["ce"] = dividir(pc, terceiros) * 100

    v["roe"] = dividir(lucro, pl_positivo) * 100
    v["roa"] = dividir(lucro, at) * 100
    v["ga"] = dividir(receita, at)

    custo = c("3.04")
    compras = custo - dem.saldo_anterior("1.1.4") + c("1.1.4")
    v["pmre"] = _prazo(dem.saldo_medio("1.1.4"), custo, dias)
    v["pmrv"] = _prazo(dem.saldo_medio("1.1.3"), receita, dias)
    v["pmpf"] = _prazo(dem.saldo_medio("2.1.1"), compras, dias)
    v["co"] = v["pmre"] + v["pmrv"]
    v["cf"] = v["co"] - v["pmpf"]

    tabela = pd.DataFrame([v[i.chave] for i in INDICADORES], index=[i.chave for i in INDICADORES])
    tabela.columns = dem.periodos
    return tabela.astype(float).replace([np.inf, -np.inf], np.nan)
