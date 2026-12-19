"""Análises vertical e horizontal, DuPont, capital de giro, Kanitz e diagnóstico."""

import pytest
from conftest import BP_MINIMO, DRE_MINIMA, analisar_contas

from core import capital_giro, dupont, kanitz


def test_vertical(resultado):
    assert resultado.vertical_bp.loc["1.1.1", "2025"] == pytest.approx(5.0)  # 40 / 800
    assert resultado.vertical_bp.loc["2.1.2", "2025"] == pytest.approx(16.25)  # 130 / 800
    assert resultado.vertical_dre.loc["3.04", "2025"] == pytest.approx(830 / 1300 * 100)


def test_horizontal(resultado):
    assert resultado.horizontal_bp.loc["1.1.4", "2025 / 2024"] == pytest.approx(50 / 130 * 100)
    assert resultado.horizontal_dre.loc["3.03", "2025 / 2024"] == pytest.approx(100 / 1200 * 100)
    assert resultado.horizontal_dre.loc["3.03", "2024 / 2023"] == pytest.approx(20.0)


def test_dupont(resultado):
    valores = resultado.dupont["2025"].tolist()
    # margem 39,6/1300; giro 1300/800; ROA 4,95%; alavancagem 800/330; ROE 12%
    assert valores == pytest.approx([39.6 / 1300 * 100, 1.625, 4.95, 800 / 330, 12.0])
    assert resultado.dupont.index[-1] == dupont.LINHAS[-1][0]


def test_capital_de_giro(resultado):
    # ACO 480-60; PCO 360-130; NCG; ACF 40+20; PCF; ST; CPL 110+330-320; CGL 480-360
    assert resultado.capital_giro["2025"].tolist() == pytest.approx(
        [420_000, 230_000, 190_000, 60_000, 130_000, -70_000, 120_000, 120_000]
    )
    giro = resultado.capital_giro
    assert (giro.loc[capital_giro.CPL] == giro.loc[capital_giro.NCG] + giro.loc[capital_giro.ST]).all()
    assert resultado.situacao_giro["2024"] == "Tipo II - Sólida"
    assert resultado.situacao_giro["2025"] == "Tipo III - Insatisfatória"


def test_kanitz(resultado):
    # 0,05*0,12 + 1,65*(520/470) + 3,55*(300/360) - 1,06*(480/360) - 0,33*(470/330)
    assert resultado.kanitz.loc[kanitz.FI, "2025"] == pytest.approx(2.906532, abs=1e-6)
    assert resultado.situacao_kanitz["2025"] == "Solvente"


@pytest.mark.parametrize(
    "fator, faixa",
    [(0.5, "Solvente"), (0, "Solvente"), (-0.1, "Penumbra"), (-3, "Penumbra"), (-3.1, "Insolvente")],
)
def test_faixas_de_kanitz(fator, faixa):
    assert kanitz.classificar(fator) == faixa


def test_diagnostico_do_exemplo(resultado):
    mensagens = " ".join(a.mensagem for a in resultado.diagnostico)
    assert "Efeito tesoura" in mensagens
    assert "O Ciclo Financeiro aumentou 17,5 dias" in mensagens
    assert resultado.diagnostico[0].nivel == "Crítico"


def test_diagnostico_com_um_periodo():
    res = analisar_contas(BP_MINIMO, DRE_MINIMA)
    assert any("apenas um período" in a.mensagem for a in res.diagnostico)
    assert res.horizontal_bp.columns.empty


def test_passivo_a_descoberto():
    res = analisar_contas({**BP_MINIMO, "2.1": 1300, "2.3": -100}, {**DRE_MINIMA, "3.14": -100})
    assert res.indicadores.loc[["roe", "pct", "ipl"]].isna().all().all()
    assert res.situacao_kanitz["2025"] == "n/d"
    assert any("passivo a descoberto" in a.mensagem and a.nivel == "Crítico" for a in res.diagnostico)


def test_denominador_zero():
    res = analisar_contas({"1.1": 1000, "2.1": 0, "2.3": 1000}, DRE_MINIMA)
    assert res.indicadores.loc[["lg", "lc", "ls", "li", "gs", "ce"]].isna().all().all()
    assert res.indicadores.loc["cgl", "2025"] == 1000


def test_empresa_sem_estoque_tem_prazo_zero():
    bp = {"1.1": [1000, 1000], "1.1.3": [200, 200], "2.1": [500, 500], "2.3": [500, 500]}
    dre = {"3.03": [2000, 2000], "3.04": [0, 0], "3.14": [100, 100]}
    res = analisar_contas(bp, dre, ("2024", "2025"))
    assert res.indicadores.loc["pmre", "2025"] == 0
    assert res.indicadores.loc["co", "2025"] == pytest.approx(36.0)  # 200 / 2000 * 360
