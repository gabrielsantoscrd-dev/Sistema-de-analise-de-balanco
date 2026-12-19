import io
from datetime import date

from conftest import BP_MINIMO, DRE_MINIMA, RAIZ, analisar_contas
from openpyxl import load_workbook
from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

from core import relatorio_excel, relatorio_pdf


def _texto_pdf(dados: bytes) -> str:
    return "\n".join(pagina.extract_text() for pagina in PdfReader(io.BytesIO(dados)).pages)


def test_excel(resultado):
    pasta = load_workbook(io.BytesIO(relatorio_excel.gerar(resultado, "=Empresa <Teste>")))
    assert {"Indicadores", "DuPont", "Capital de Giro", "Kanitz", "Diagnóstico", "BP", "DRE"} <= set(pasta.sheetnames)
    titulo = pasta["Indicadores"]["A1"]
    assert titulo.data_type == "s" and "=Empresa" in titulo.value  # não vira fórmula


def test_pdf(resultado):
    dados = relatorio_pdf.gerar(resultado, "Comércio & <Filhos> Ltda.", date(2026, 1, 31))
    texto = _texto_pdf(dados)
    assert dados.startswith(b"%PDF")
    for trecho in ("Comércio & <Filhos> Ltda.", "31/01/2026", "Resumo dos indicadores", "Liquidez Corrente",
                   "1,33", "Diagnóstico", "Efeito tesoura", "Gráficos principais"):
        assert trecho in texto


def test_pdf_e_excel_com_dados_incompletos():
    res = analisar_contas(BP_MINIMO, DRE_MINIMA)
    assert relatorio_pdf.gerar(res, "").startswith(b"%PDF")
    assert relatorio_excel.gerar(res, "")


def test_pdf_com_muitos_periodos():
    periodos = tuple(str(a) for a in range(2014, 2026))
    res = analisar_contas(
        {c: [v] * 12 for c, v in BP_MINIMO.items()}, {c: [v] * 12 for c, v in DRE_MINIMA.items()}, periodos
    )
    assert "2025" in _texto_pdf(relatorio_pdf.gerar(res, "Empresa"))


def test_aplicacao_com_dados_de_exemplo():
    app = AppTest.from_file(str(RAIZ / "app.py"), default_timeout=60).run()
    assert not app.exception
    assert [aba.label for aba in app.tabs] == [
        "Indicadores", "Vertical e Horizontal", "DuPont", "Capital de Giro", "Kanitz", "Diagnóstico",
    ]
    assert all(len(aba.children) for aba in app.tabs)
    app.radio[0].set_value("DRE").run()
    app.selectbox[0].set_value("Mensal").run()
    assert not app.exception
