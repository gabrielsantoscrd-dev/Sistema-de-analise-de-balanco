"""Cada indicador tem o valor conferido manualmente a partir dos dados de exemplo.

2025: AC 480.000; ANC 320.000; AT 800.000; PC 360.000; PNC 110.000; PL 330.000;
Estoques 180.000 (2024: 130.000); Receber 210.000 (2024: 150.000);
Fornecedores 120.000 (2024: 100.000); Receita 1.300.000; CMV 830.000;
Lucro Bruto 470.000; EBIT 106.000; D&A 24.000; Lucro Líquido 39.600.
"""

import math

import pytest

from core.indicadores import INDICADORES, calcular

ESPERADO_2025 = {
    "mb": 470 / 1300 * 100,  # 36,15%
    "mo": 106 / 1300 * 100,  # 8,15%
    "ml": 39.6 / 1300 * 100,  # 3,05%
    "mebitda": 10.0,  # (106 + 24) / 1300
    "cgl": 120_000,  # 480.000 - 360.000
    "lg": 800 / 470,  # (480 + 320) / (360 + 110) = 1,70
    "lc": 480 / 360,
    "ls": 300 / 360,  # (480 - 180) / 360
    "li": 60 / 360,  # (40 + 20) / 360
    "gs": 800 / 470 * 100,  # 170,21%
    "ipl": 280 / 330 * 100,  # (20 + 240 + 20) / 330 = 84,85%
    "pct": 470 / 330 * 100,  # 142,42%
    "ce": 360 / 470 * 100,  # 76,60%
    "roe": 12.0,  # 39,6 / 330
    "roa": 4.95,  # 39,6 / 800
    "ga": 1.625,  # 1300 / 800
    "pmre": 155 / 830 * 360,  # estoque médio (130+180)/2 = 67,23 dias
    "pmrv": 180 / 1300 * 360,  # recebíveis médios (150+210)/2 = 49,85 dias
    "pmpf": 45.0,  # compras 830-130+180 = 880; fornecedores médios 110
    "co": 155 / 830 * 360 + 180 / 1300 * 360,  # 117,08 dias
    "cf": 155 / 830 * 360 + 180 / 1300 * 360 - 45,  # 72,08 dias
}


def test_todos_os_indicadores_tem_valor_conferido():
    assert set(ESPERADO_2025) == {i.chave for i in INDICADORES}


@pytest.mark.parametrize("chave", ESPERADO_2025)
def test_indicador_2025(resultado, chave):
    assert resultado.indicadores.loc[chave, "2025"] == pytest.approx(ESPERADO_2025[chave])


def test_prazos_de_2024(resultado):
    ind = resultado.indicadores["2024"]
    assert ind["pmre"] == pytest.approx(115 / 730 * 360)  # 56,71
    assert ind["pmrv"] == pytest.approx(40.5)  # 135 / 1200
    assert ind["pmpf"] == pytest.approx(90 / 760 * 360)  # 42,63


def test_primeiro_periodo_nao_tem_prazos(resultado):
    for chave in ("pmre", "pmrv", "pmpf", "co", "cf"):
        assert math.isnan(resultado.indicadores.loc[chave, "2023"])


def test_periodicidade_altera_os_prazos(resultado):
    trimestral = calcular(resultado.dem, dias=90)
    assert trimestral.loc["pmpf", "2025"] == pytest.approx(45.0 / 4)
