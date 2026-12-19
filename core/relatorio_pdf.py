"""Relatório em PDF: cabeçalho, resumo dos indicadores, diagnóstico e gráficos."""

import io
from datetime import date
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import simpleSplit
from reportlab.platypus import (
    CondPageBreak,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .analise import Resultado, grupos_indicadores, tabela_indicadores
from .graficos import graficos_principais

AZUL = colors.HexColor("#1F3864")
CINZA = colors.HexColor("#F2F2F2")
LARGURA_UTIL = A4[0] - 3 * cm
PERIODOS_POR_TABELA = 5


def _cabecalho(empresa: str, emissao: str):
    def desenhar(tela, documento):
        largura, altura = A4
        tela.saveState()
        tela.setFillColor(AZUL)
        tela.rect(0, altura - 2.2 * cm, largura, 2.2 * cm, stroke=0, fill=1)
        tela.setFillColor(colors.white)
        tela.setFont("Helvetica-Bold", 13)
        linhas = simpleSplit(empresa, "Helvetica-Bold", 13, LARGURA_UTIL)
        nome = linhas[0] + ("..." if len(linhas) > 1 else "")
        tela.drawString(1.5 * cm, altura - 1.1 * cm, nome)
        tela.setFont("Helvetica", 9)
        tela.drawString(1.5 * cm, altura - 1.7 * cm, "Relatório de análise de balanço")
        tela.drawRightString(largura - 1.5 * cm, altura - 1.7 * cm, f"Emitido em {emissao}")
        tela.setFillColor(colors.grey)
        tela.drawRightString(largura - 1.5 * cm, 0.9 * cm, f"Página {documento.page}")
        tela.restoreState()

    return desenhar


def _tabelas_indicadores(res: Resultado, estilos) -> list:
    """Uma tabela por bloco de períodos, para que sempre caiba na largura da página."""
    elementos = []
    periodos = res.dem.periodos
    for inicio in range(0, len(periodos), PERIODOS_POR_TABELA):
        bloco = periodos[inicio:inicio + PERIODOS_POR_TABELA]
        dados = [["Indicador", *bloco]]
        linhas_grupo = []
        for grupo in grupos_indicadores():
            linhas_grupo.append(len(dados))
            dados.append([grupo, *[""] * len(bloco)])
            tabela = tabela_indicadores(res, grupo)
            for nome, valores in tabela[bloco].iterrows():
                dados.append([Paragraph(escape(nome), estilos["celula"]), *valores])
        largura_nome = 6.5 * cm
        largura_periodo = (LARGURA_UTIL - largura_nome) / max(len(bloco), 3)
        objeto = Table(dados, colWidths=[largura_nome, *[largura_periodo] * len(bloco)], repeatRows=1, hAlign="LEFT")
        estilo = [
            ("BACKGROUND", (0, 0), (-1, 0), AZUL),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ]
        for linha in linhas_grupo:
            estilo += [
                ("BACKGROUND", (0, linha), (-1, linha), CINZA),
                ("FONTNAME", (0, linha), (-1, linha), "Helvetica-Bold"),
            ]
        objeto.setStyle(TableStyle(estilo))
        elementos += [objeto, Spacer(1, 0.4 * cm)]
    return elementos


def gerar(res: Resultado, empresa: str, emissao: date | None = None) -> bytes:
    empresa = " ".join((empresa or "").split()) or "Empresa não informada"
    emissao = (emissao or date.today()).strftime("%d/%m/%Y")
    estilos = getSampleStyleSheet()
    estilos.add(estilos["BodyText"].clone("celula", fontSize=8, leading=10, spaceBefore=0))
    saida = io.BytesIO()
    documento = SimpleDocTemplate(
        saida, pagesize=A4, leftMargin=1.5 * cm, rightMargin=1.5 * cm,
        topMargin=2.9 * cm, bottomMargin=1.6 * cm,
        title=f"Análise de balanço - {empresa}",
    )

    conteudo = [
        Paragraph("Resumo dos indicadores", estilos["Heading2"]),
        *_tabelas_indicadores(res, estilos),
        CondPageBreak(5 * cm),
        Paragraph("Diagnóstico", estilos["Heading2"]),
    ]
    for achado in res.diagnostico:
        conteudo.append(
            Paragraph(f"<b>{achado.nivel} - {achado.area}:</b> {escape(achado.mensagem)}", estilos["BodyText"])
        )
    if res.dem.avisos:
        conteudo.append(Paragraph("Avisos sobre os dados", estilos["Heading3"]))
        conteudo += [Paragraph(escape(a), estilos["celula"]) for a in res.dem.avisos]

    conteudo += [CondPageBreak(9 * cm), Paragraph("Gráficos principais", estilos["Heading2"])]
    for imagem in graficos_principais(res):
        conteudo += [Image(io.BytesIO(imagem), width=LARGURA_UTIL, height=LARGURA_UTIL * 3.0 / 7.0), Spacer(1, 0.3 * cm)]

    conteudo.append(
        Paragraph(
            "Diagnóstico gerado automaticamente por regras gerais; não substitui a avaliação de um profissional.",
            estilos["celula"],
        )
    )
    cabecalho = _cabecalho(empresa, emissao)
    documento.build(conteudo, onFirstPage=cabecalho, onLaterPages=cabecalho)
    return saida.getvalue()
