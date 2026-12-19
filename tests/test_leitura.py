import io
import math

import pytest
from conftest import BP_MINIMO, DRE_MINIMA, analisar_contas, arquivo_csv, montar_csv
from openpyxl import Workbook

from core.demonstracoes import montar
from core.formatacao import formatar, numero
from core.leitura import ErroLeitura, converter_numero, ler_tabela


@pytest.mark.parametrize(
    "texto, valor",
    [
        ("1.234.567,89", 1234567.89), ("1.234", 1234.0), ("1234.56", 1234.56), ("1,234.56", 1234.56),
        ("(1.000,50)", -1000.5), ("R$ 2.000,00", 2000.0), ("-", 0.0), (15, 15.0),
    ],
)
def test_conversao_de_numeros(texto, valor):
    assert converter_numero(texto) == pytest.approx(valor)


def test_celula_vazia():
    assert math.isnan(converter_numero("")) and math.isnan(converter_numero(None))


def test_formatacao_brasileira():
    assert numero(1234567.891) == "1.234.567,89"
    assert numero(-0.001) == "0,00"
    assert numero(1.625) == "1,63"  # arredondamento comercial
    assert formatar(float("nan"), "%") == "n/d"
    assert formatar(12.345, "dias") == "12,3 dias"


def test_csv_em_cp1252_com_titulo_e_ordem_invertida():
    texto = "Empresa X - Balanço;;;\n;;;\nCódigo;Descrição;31/12/2025;31/12/2024\n1.1;Ativo Circulante;20;10\n"
    lida = ler_tabela(arquivo_csv(texto, codificacao="cp1252"), "BP")
    assert list(lida.valores.columns) == ["31/12/2024", "31/12/2025"]
    assert lida.valores.loc["1.1", "31/12/2025"] == 20


def test_excel_com_abas_e_codigos_numericos():
    pasta = Workbook()
    pasta.active.title = "Capa"
    aba = pasta.create_sheet("DRE")
    aba.append(["Código", "Descrição", 2025, "Notas"])
    aba.append([3.01, "Receita", 100, "a"])
    aba.append([3.1, "Receitas financeiras", 7, "b"])  # 3,10 gravado como número
    saida = io.BytesIO()
    pasta.save(saida)
    saida.name = "dre.xlsx"
    lida = ler_tabela(saida, "DRE")
    assert list(lida.valores.index) == ["3.01", "3.10"]
    assert list(lida.valores.columns) == ["2025"]


@pytest.mark.parametrize(
    "texto, nome, trecho",
    [
        ("Conta;2025\nCaixa;1", "bp.csv", "linha de cabeçalho"),
        ("Código;2025\n1.1;abc", "bp.csv", "valor inválido 'abc' na conta 1.1"),
        ("Código;2025\n1.1;1\n1.1;2", "bp.csv", "está repetido"),
        ("Código;2025\n3.03;1", "bp.csv", "nenhuma conta foi encontrada"),
        ("Código;2025\n1.1;", "bp.csv", "colunas de período estão vazias"),
        ("Código;2025\n1.1;1", "bp.xls", "não suportado"),
        ("isto não é excel", "bp.xlsx", "Não foi possível abrir"),
    ],
)
def test_mensagens_de_erro(texto, nome, trecho):
    with pytest.raises(ErroLeitura, match=trecho):
        ler_tabela(arquivo_csv(texto, nome), "BP")


def test_grupos_calculados_pelas_contas():
    res = analisar_contas(
        {"1.1.1": 100, "1.1.4": 50, "2.1.1": 60, "2.3.1": 90},
        {"3.01": 1000, "3.02": 100, "3.04": 500, "3.06": 200},
    )
    assert res.dem.conta("1")["2025"] == 150
    assert res.dem.conta("1.1.3")["2025"] == 0
    assert res.dem.conta("3.14")["2025"] == 200  # 1000 - 100 - 500 - 200
    assert math.isnan(res.indicadores.loc["mebitda", "2025"])  # depreciação não informada


def test_grupo_informado_apenas_pelo_total_nao_vira_zero():
    res = analisar_contas(BP_MINIMO, DRE_MINIMA)
    assert math.isnan(res.indicadores.loc["li", "2025"])
    assert math.isnan(res.indicadores.loc["ls", "2025"])


def test_grupo_obrigatorio_ausente():
    with pytest.raises(ErroLeitura, match="Patrimônio Líquido"):
        analisar_contas({"1.1": 10, "2.1": 10}, DRE_MINIMA)


def test_aviso_de_balanco_que_nao_fecha():
    res = analisar_contas({**BP_MINIMO, "2.3": 500}, DRE_MINIMA)
    assert any("não fecha" in a for a in res.dem.avisos)


def test_despesas_positivas_ou_negativas_dao_o_mesmo_resultado():
    positiva = {"3.03": 1000, "3.04": 600, "3.06": 100, "3.13": 50}
    negativa = {"3.03": 1000, "3.04": -600, "3.06": -100, "3.13": -50}
    for dre in (positiva, negativa):
        assert analisar_contas(BP_MINIMO, dre).dem.conta("3.14")["2025"] == 250


def test_periodos_sem_correspondencia():
    with pytest.raises(ErroLeitura, match="não têm períodos em comum"):
        montar(
            arquivo_csv(montar_csv(BP_MINIMO, ("2024",)), "bp.csv"),
            arquivo_csv(montar_csv(DRE_MINIMA, ("2025",)), "dre.csv"),
        )


def test_balanco_de_abertura_permite_prazos():
    bp = {"1.1": [500, 500], "1.1.3": [100, 300], "2.1": [200, 200], "2.3": [300, 300]}
    dem = montar(
        arquivo_csv(montar_csv(bp, ("2024", "2025")), "bp.csv"),
        arquivo_csv(montar_csv(DRE_MINIMA, ("2025",)), "dre.csv"),
    )
    assert dem.periodos == ["2025"]
    assert dem.saldo_medio("1.1.3")["2025"] == 200
