"""Capital de giro (modelo Fleuriet)."""

import pandas as pd

from .demonstracoes import Demonstracoes

LINHAS = (
    ("Ativo Circulante Operacional (ACO)", "R$"),
    ("Passivo Circulante Operacional (PCO)", "R$"),
    ("Necessidade de Capital de Giro (NCG = ACO - PCO)", "R$"),
    ("Ativo Circulante Financeiro (ACF)", "R$"),
    ("Passivo Circulante Financeiro (PCF)", "R$"),
    ("Saldo em Tesouraria (ST = ACF - PCF)", "R$"),
    ("Capital Permanente Líquido (CPL = PNC + PL - ANC)", "R$"),
    ("Capital de Giro Líquido (CGL = AC - PC)", "R$"),
)
NCG, ST, CPL = LINHAS[2][0], LINHAS[5][0], LINHAS[6][0]

# (CPL positivo, NCG positiva, ST positivo) -> situação financeira
SITUACOES = {
    (True, False, True): "Tipo I - Excelente",
    (True, True, True): "Tipo II - Sólida",
    (True, True, False): "Tipo III - Insatisfatória",
    (False, True, False): "Tipo IV - Péssima",
    (False, False, False): "Tipo V - Muito ruim",
    (False, False, True): "Tipo VI - Alto risco",
}


def calcular(dem: Demonstracoes) -> pd.DataFrame:
    c = dem.conta
    acf = c("1.1.1") + c("1.1.2")
    pcf = c("2.1.2")
    aco = c("1.1") - acf
    pco = c("2.1") - pcf
    cpl = c("2.2") + c("2.3") - c("1.2")
    valores = [aco, pco, aco - pco, acf, pcf, acf - pcf, cpl, c("1.1") - c("2.1")]
    tabela = pd.DataFrame(valores, index=[nome for nome, _ in LINHAS])
    tabela.columns = dem.periodos
    return tabela


def situacao(tabela: pd.DataFrame) -> dict:
    """Classifica cada período conforme os sinais de CPL, NCG e ST."""
    resultado = {}
    for periodo in tabela.columns:
        cpl, ncg, st = tabela.loc[[CPL, NCG, ST], periodo]
        if pd.isna([cpl, ncg, st]).any():
            resultado[periodo] = "n/d"
        else:
            # Valores nulos são tratados como não negativos.
            resultado[periodo] = SITUACOES.get((cpl >= 0, ncg >= 0, st >= 0), "Situação atípica")
    return resultado
