"""Diagnóstico automático baseado em regras.

Os limites abaixo são referências gerais de mercado, não constam do PDF de
fórmulas e não substituem a comparação com empresas do mesmo setor.
"""

from dataclasses import dataclass

import pandas as pd

from .capital_giro import CPL, NCG, ST
from .demonstracoes import Demonstracoes
from .formatacao import formatar, numero
from .kanitz import FI, classificar

CRITICO, ATENCAO, POSITIVO, INFORMATIVO = "Crítico", "Atenção", "Positivo", "Informativo"
ORDEM = {CRITICO: 0, ATENCAO: 1, POSITIVO: 2, INFORMATIVO: 3}

LIQUIDEZ_CORRENTE_CONFORTAVEL = 1.5
LIQUIDEZ_SECA_MINIMA = 0.7
CAPITAL_TERCEIROS_ATENCAO, CAPITAL_TERCEIROS_CRITICO = 100.0, 200.0
CURTO_PRAZO_ATENCAO = 60.0
IMOBILIZACAO_ATENCAO = 100.0
QUEDA_MARGEM_ATENCAO = 2.0  # pontos percentuais
ALTA_CICLO_ATENCAO = 10.0  # dias


@dataclass
class Achado:
    nivel: str
    area: str
    mensagem: str


def gerar(
    dem: Demonstracoes, ind: pd.DataFrame, giro: pd.DataFrame, fator: pd.DataFrame
) -> list:
    """Analisa o último período e a sua variação em relação ao anterior."""
    atual = dem.periodos[-1]
    anterior = dem.periodos[-2] if len(dem.periodos) > 1 else None
    achados = []

    def valor(chave, periodo=atual):
        return ind.loc[chave, periodo]

    def variacao(chave):
        return valor(chave) - valor(chave, anterior) if anterior else float("nan")

    def add(nivel, area, mensagem):
        achados.append(Achado(nivel, area, mensagem))

    pl = dem.conta("2.3")[atual]
    if pl <= 0:
        add(CRITICO, "Estrutura", f"Patrimônio Líquido não positivo em {atual} (passivo a descoberto).")

    lc = valor("lc")
    if lc < 1:
        add(CRITICO, "Liquidez", f"Liquidez Corrente de {numero(lc)}: o Ativo Circulante não cobre as dívidas de curto prazo.")
    elif lc < LIQUIDEZ_CORRENTE_CONFORTAVEL:
        add(ATENCAO, "Liquidez", f"Liquidez Corrente de {numero(lc)}: folga reduzida no curto prazo.")
    elif lc >= LIQUIDEZ_CORRENTE_CONFORTAVEL:
        add(POSITIVO, "Liquidez", f"Liquidez Corrente de {numero(lc)}: boa capacidade de pagamento no curto prazo.")

    ls = valor("ls")
    if ls < LIQUIDEZ_SECA_MINIMA:
        add(ATENCAO, "Liquidez", f"Liquidez Seca de {numero(ls)}: o pagamento das dívidas depende da venda dos estoques.")

    pct = valor("pct")
    if pct > CAPITAL_TERCEIROS_CRITICO:
        add(CRITICO, "Estrutura", f"Capital de terceiros equivale a {formatar(pct, '%')} do PL: endividamento elevado.")
    elif pct > CAPITAL_TERCEIROS_ATENCAO:
        add(ATENCAO, "Estrutura", f"Capital de terceiros ({formatar(pct, '%')} do PL) supera o capital próprio.")
    elif pct <= CAPITAL_TERCEIROS_ATENCAO:
        add(POSITIVO, "Estrutura", f"Capital próprio supera o de terceiros ({formatar(pct, '%')} do PL).")

    if valor("ce") > CURTO_PRAZO_ATENCAO:
        add(ATENCAO, "Estrutura", f"{formatar(valor('ce'), '%')} das dívidas vencem no curto prazo.")
    if valor("ipl") > IMOBILIZACAO_ATENCAO:
        add(ATENCAO, "Estrutura", "O Patrimônio Líquido não financia todo o ativo permanente.")

    ml = valor("ml")
    if ml < 0:
        add(CRITICO, "Rentabilidade", f"Prejuízo em {atual}: Margem Líquida de {formatar(ml, '%')}.")
    elif ml > 0:
        add(POSITIVO, "Rentabilidade", f"Lucro em {atual}: Margem Líquida de {formatar(ml, '%')}.")
    if variacao("ml") < -QUEDA_MARGEM_ATENCAO:
        add(
            ATENCAO, "Rentabilidade",
            f"A Margem Líquida caiu de {formatar(valor('ml', anterior), '%')} para {formatar(ml, '%')}.",
        )

    if anterior:
        receita = dem.conta("3.03")
        if receita[anterior] > 0:
            crescimento = (receita[atual] / receita[anterior] - 1) * 100
            nivel = POSITIVO if crescimento >= 0 else ATENCAO
            verbo = "cresceu" if crescimento >= 0 else "caiu"
            add(nivel, "Vendas", f"A Receita Líquida {verbo} {formatar(abs(crescimento), '%')} em relação a {anterior}.")

    cpl, ncg, st = giro.loc[[CPL, NCG, ST], atual]
    if cpl < 0:
        add(CRITICO, "Capital de giro", "Capital Permanente Líquido negativo: recursos de curto prazo financiam ativos de longo prazo.")
    if st < 0:
        add(ATENCAO, "Capital de giro", f"Saldo em Tesouraria negativo ({formatar(st, 'R$')}): há dependência de dívidas financeiras de curto prazo.")
    if anterior and st < 0:
        alta_ncg = ncg - giro.loc[NCG, anterior]
        alta_cpl = cpl - giro.loc[CPL, anterior]
        if alta_ncg > 0 and alta_ncg > alta_cpl:
            add(CRITICO, "Capital de giro", "Efeito tesoura: a Necessidade de Capital de Giro cresce mais que o Capital Permanente Líquido.")

    if variacao("cf") > ALTA_CICLO_ATENCAO:
        add(ATENCAO, "Prazos", f"O Ciclo Financeiro aumentou {formatar(variacao('cf'), 'dias')} em relação a {anterior}.")

    fi = fator.loc[FI, atual]
    situacao = classificar(fi)
    if situacao != "n/d":
        nivel = {"Solvente": POSITIVO, "Penumbra": ATENCAO, "Insolvente": CRITICO}[situacao]
        add(nivel, "Solvência", f"Kanitz: fator {numero(fi)}, faixa '{situacao}'.")

    if not anterior:
        add(INFORMATIVO, "Dados", "Há apenas um período: não é possível avaliar tendências nem calcular prazos médios.")
    if ind[atual].isna().any():
        add(INFORMATIVO, "Dados", f"Alguns indicadores de {atual} não puderam ser calculados (exibidos como 'n/d').")

    return sorted(achados, key=lambda a: ORDEM[a.nivel])
