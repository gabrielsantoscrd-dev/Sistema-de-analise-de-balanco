"""Interface Streamlit. Contém apenas apresentação; os cálculos ficam em core/."""

import re
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from core import capital_giro, dupont, kanitz, relatorio_excel, relatorio_pdf
from core.analise import (
    analisar_arquivos,
    grupos_indicadores,
    serie_capital_giro,
    serie_indicadores,
    tabela_contas,
    tabela_indicadores,
    tabela_linhas,
)
from core.formatacao import numero
from core.indicadores import DIAS_POR_PERIODICIDADE, INDICADORES
from core.leitura import ErroLeitura

PASTA_DADOS = Path(__file__).parent / "dados"
EXEMPLO_BP, EXEMPLO_DRE = PASTA_DADOS / "exemplo_bp.csv", PASTA_DADOS / "exemplo_dre.csv"
CORES = ["#257de0", "#f47230", "#00b894"]
# Rótulos do eixo no padrão brasileiro (troca ',' e '.').
ROTULO_BR = "replace(replace(replace(format(datum.value, ',.2~f'), /,/g, '§'), '.', ','), /§/g, '.')"


def texto_seguro(texto: str) -> str:
    """Impede que o Markdown interprete '$' (fórmulas) e outros marcadores."""
    return re.sub(r"([\\`*_\[\]$<>#])", r"\\\1", texto)


def grafico(dados: pd.DataFrame, tipo: str, titulo: str):
    longo = dados.rename_axis("Período").reset_index().melt("Período", var_name="Série", value_name="Valor")
    longo = longo.dropna(subset=["Valor"])
    st.markdown(f"**{texto_seguro(titulo)}**")
    if longo.empty:
        st.info("Não há dados suficientes para este gráfico.")
        return
    longo["Texto"] = longo["Valor"].map(numero)
    periodos = list(dados.index)
    base = alt.Chart(longo)
    marca = base.mark_bar() if tipo == "barras" else base.mark_line(point=alt.OverlayMarkDef(size=64), strokeWidth=2)
    codificacao = {
        "x": alt.X("Período:N", sort=periodos, title=None, axis=alt.Axis(labelAngle=0)),
        "y": alt.Y("Valor:Q", title=None, axis=alt.Axis(labelExpr=ROTULO_BR)),
        "color": alt.Color(
            "Série:N", title=None, sort=list(dados.columns),
            scale=alt.Scale(domain=list(dados.columns), range=CORES[: len(dados.columns)]),
            legend=alt.Legend(orient="bottom", labelLimit=320),
        ),
        "tooltip": ["Período:N", "Série:N", alt.Tooltip("Texto:N", title="Valor")],
    }
    if tipo == "barras":
        codificacao["xOffset"] = alt.XOffset("Série:N", sort=list(dados.columns))
    st.altair_chart(marca.encode(**codificacao), width="stretch")


def aba_indicadores(res):
    for grupo in grupos_indicadores():
        st.subheader(grupo)
        st.dataframe(tabela_indicadores(res, grupo), width="stretch")
    grafico(serie_indicadores(res, ["mb", "mo", "ml"]), "linhas", "Margens (%)")
    grafico(serie_indicadores(res, ["lc", "ls", "li"]), "linhas", "Índices de liquidez")
    with st.expander("Fórmulas utilizadas"):
        for i in INDICADORES:
            st.markdown(f"**{i.nome}:** {texto_seguro(i.formula)}")


def aba_vertical_horizontal(res):
    demonstracao = st.radio("Demonstração", ["Balanço Patrimonial", "DRE"], horizontal=True)
    bp = demonstracao == "Balanço Patrimonial"
    st.subheader("Análise vertical (%)")
    st.dataframe(
        tabela_contas(res.vertical_bp if bp else res.vertical_dre, res.dem, "%"),
        width="stretch", hide_index=True,
    )
    st.subheader("Análise horizontal (%)")
    horizontal = res.horizontal_bp if bp else res.horizontal_dre
    if horizontal.columns.empty:
        st.info("A análise horizontal exige pelo menos dois períodos.")
    else:
        st.dataframe(tabela_contas(horizontal, res.dem, "%"), width="stretch", hide_index=True)
        st.caption("'n/d' indica base nula, negativa ou não informada.")


def aba_dupont(res):
    st.subheader("Análise DuPont")
    st.markdown("ROE = Margem Líquida × Giro do Ativo × Multiplicador de Alavancagem")
    st.dataframe(tabela_linhas(res.dupont, dupont.LINHAS), width="stretch")


def aba_capital_giro(res):
    st.subheader("Capital de giro (modelo Fleuriet)")
    st.dataframe(tabela_linhas(res.capital_giro, capital_giro.LINHAS), width="stretch")
    st.markdown("**Situação financeira**")
    st.dataframe(pd.DataFrame([res.situacao_giro], index=["Classificação"]), width="stretch")
    grafico(serie_capital_giro(res), "barras", "CPL, NCG e Saldo em Tesouraria (R$)")


def aba_kanitz(res):
    st.subheader("Termômetro de insolvência de Kanitz")
    atual = res.dem.periodos[-1]
    st.metric(f"Fator de Insolvência em {atual}", numero(res.kanitz.loc[kanitz.FI, atual]))
    st.dataframe(tabela_linhas(res.kanitz, kanitz.LINHAS), width="stretch")
    st.dataframe(pd.DataFrame([res.situacao_kanitz], index=["Classificação"]), width="stretch")
    st.caption(
        "Solvente: fator igual ou superior a zero. Penumbra: de -3 até zero. Insolvente: abaixo de -3. "
        "A Liquidez Geral deste modelo considera apenas o Realizável a Longo Prazo."
    )


def aba_diagnostico(res):
    st.subheader(f"Diagnóstico de {res.dem.periodos[-1]}")
    caixas = {"Crítico": st.error, "Atenção": st.warning, "Positivo": st.success, "Informativo": st.info}
    for achado in res.diagnostico:
        caixas[achado.nivel](f"**{achado.nivel} - {achado.area}:** {texto_seguro(achado.mensagem)}")
    st.caption("Regras gerais, sem comparação setorial. Não substitui a avaliação de um profissional.")


ABAS = (
    ("Indicadores", aba_indicadores),
    ("Vertical e Horizontal", aba_vertical_horizontal),
    ("DuPont", aba_dupont),
    ("Capital de Giro", aba_capital_giro),
    ("Kanitz", aba_kanitz),
    ("Diagnóstico", aba_diagnostico),
)


def main():
    st.set_page_config(page_title="Análise de Balanço", page_icon="📊", layout="wide")
    with st.sidebar:
        st.header("Dados")
        arquivo_bp = st.file_uploader("Balanço Patrimonial (.xlsx ou .csv)", type=["xlsx", "xlsm", "csv", "txt"])
        arquivo_dre = st.file_uploader("DRE (.xlsx ou .csv)", type=["xlsx", "xlsm", "csv", "txt"])
        exemplo = not arquivo_bp and not arquivo_dre
        nome = st.text_input("Nome da empresa", placeholder="Ex.: Comércio XYZ Ltda.")
        empresa = nome.strip() or ("Empresa Exemplo Ltda." if exemplo else "Empresa não informada")
        periodicidade = st.selectbox("Duração de cada período", list(DIAS_POR_PERIODICIDADE))
        st.caption("Modelos de planilha")
        st.download_button("Modelo de BP", EXEMPLO_BP.read_bytes(), "modelo_bp.csv", "text/csv", on_click="ignore")
        st.download_button("Modelo de DRE", EXEMPLO_DRE.read_bytes(), "modelo_dre.csv", "text/csv", on_click="ignore")

    st.title("Análise de Balanço")
    if exemplo:
        st.info("Exibindo dados fictícios de exemplo. Envie o BP e a DRE na barra lateral.")
    elif not (arquivo_bp and arquivo_dre):
        st.info("Envie os dois arquivos, BP e DRE, para iniciar a análise.")
        return

    try:
        res = analisar_arquivos(
            arquivo_bp or EXEMPLO_BP, arquivo_dre or EXEMPLO_DRE, DIAS_POR_PERIODICIDADE[periodicidade]
        )
    except ErroLeitura as erro:
        st.error(texto_seguro(str(erro)))
        return
    except Exception as erro:  # última barreira: o usuário não deve ver o rastreamento do erro
        st.error("Não foi possível processar os arquivos. Verifique se seguem os modelos da barra lateral.")
        with st.expander("Detalhes técnicos"):
            st.code(f"{type(erro).__name__}: {erro}")
        return

    if res.dem.avisos:
        with st.expander(f"Avisos sobre os dados ({len(res.dem.avisos)})", expanded=True):
            for aviso in res.dem.avisos:
                st.markdown(f"- {texto_seguro(aviso)}")

    coluna_excel, coluna_pdf, _ = st.columns([1, 1, 3])
    coluna_excel.download_button(
        "Baixar Excel",
        lambda: relatorio_excel.gerar(res, empresa),
        "analise_de_balanco.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        on_click="ignore",
    )
    coluna_pdf.download_button(
        "Baixar PDF",
        lambda: relatorio_pdf.gerar(res, empresa),
        "analise_de_balanco.pdf",
        "application/pdf",
        on_click="ignore",
    )

    for aba, (_, desenhar) in zip(st.tabs([nome for nome, _ in ABAS]), ABAS):
        with aba:
            desenhar(res)


main()
