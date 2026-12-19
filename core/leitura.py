"""Leitura de planilhas de BP e DRE em Excel ou CSV."""

import csv
import io
import math
import re
import unicodedata
import zipfile
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook


class ErroLeitura(ValueError):
    """Problema no arquivo enviado, descrito em linguagem para o usuário."""


@dataclass
class TabelaLida:
    valores: pd.DataFrame  # índice: código; colunas: períodos
    descricoes: dict = field(default_factory=dict)
    avisos: list = field(default_factory=list)


ROTULOS_CODIGO = {"codigo", "cod", "cod.", "codigo conta", "codigo da conta"}
ROTULOS_DESCRICAO = {"descricao", "conta", "nome", "nome da conta", "descricao da conta"}
ROTULOS_IGNORADOS = {"nota", "notas", "obs", "observacao", "observacoes", "av", "ah", "av%", "ah%", "%"}
NOMES_ABA = {"BP": {"bp", "balanco", "balanco patrimonial"}, "DRE": {"dre", "resultado"}}
NOMES_TIPO = {"BP": "Balanço Patrimonial", "DRE": "Demonstração do Resultado"}


def _normalizar(texto) -> str:
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(texto.lower().split())


def converter_numero(valor) -> float:
    """Converte célula em número. Vazio -> NaN; '-' -> 0; aceita formato brasileiro."""
    if valor is None:
        return math.nan
    if isinstance(valor, (bool, date, datetime)):
        raise ValueError(valor)
    if isinstance(valor, (int, float)):
        if math.isinf(valor):
            raise ValueError(valor)
        return float(valor)
    texto = str(valor).replace("R$", "").replace("\xa0", "").replace(" ", "")
    if not texto:
        return math.nan
    if texto in {"-", "–", "—"}:
        return 0.0
    negativo = texto.startswith("(") and texto.endswith(")")
    if negativo:
        texto = texto[1:-1]
    if "," in texto and "." in texto:
        if texto.rfind(",") > texto.rfind("."):  # 1.234,56
            texto = texto.replace(".", "").replace(",", ".")
        else:  # 1,234.56
            texto = texto.replace(",", "")
    elif "," in texto:
        texto = texto.replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", texto):  # 1.234 = mil duzentos e trinta e quatro
        texto = texto.replace(".", "")
    resultado = float(texto)
    if not math.isfinite(resultado):
        raise ValueError(valor)
    return -resultado if negativo else resultado


def normalizar_codigo(valor, tipo: str) -> str:
    """Padroniza o código, inclusive quando o Excel o armazenou como número."""
    if valor is None:
        return ""
    if isinstance(valor, float):
        if valor.is_integer():
            return str(int(valor))
        # Na DRE o número 3,1 corresponde ao código 3.10.
        return f"{valor:.2f}" if tipo == "DRE" else str(round(valor, 4))
    return str(valor).strip().rstrip(".")


def _rotulo_periodo(valor) -> str:
    if isinstance(valor, (datetime, date)):
        return valor.strftime("%d/%m/%Y")
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor).strip()


def chave_periodo(rotulo: str):
    """Chave cronológica (ano, mês, dia) ou None quando o rótulo não é uma data."""
    padroes = (
        (r"(\d{1,2})/(\d{1,2})/(\d{4})", lambda g: (g[2], g[1], g[0])),
        (r"(\d{4})-(\d{1,2})-(\d{1,2})", lambda g: (g[0], g[1], g[2])),
        (r"(\d{1,2})/(\d{4})", lambda g: (g[1], g[0], 0)),
        (r"(\d{4})", lambda g: (g[0], 0, 0)),
    )
    for padrao, ordem in padroes:
        achado = re.fullmatch(padrao, rotulo)
        if achado:
            return tuple(int(x) for x in ordem(achado.groups()))
    return None


def _linhas_csv(dados: bytes) -> list:
    try:
        texto = dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = dados.decode("cp1252", errors="replace")  # padrão do Excel em português
    # O separador é escolhido pela linha de cabeçalho, para não confundir com a vírgula decimal.
    cabecalho = next(
        (l for l in texto.splitlines() if "codigo" in _normalizar(l) or _normalizar(l).startswith("cod")),
        texto.split("\n", 1)[0],
    )
    separador = max((";", "\t", ","), key=cabecalho.count)
    return [list(linha) for linha in csv.reader(io.StringIO(texto), delimiter=separador)]


def _linhas_excel(dados: bytes, tipo: str, nome: str) -> list:
    try:
        pasta = load_workbook(io.BytesIO(dados), read_only=True, data_only=True)
    except (zipfile.BadZipFile, KeyError, OSError) as erro:
        raise ErroLeitura(
            f"Não foi possível abrir '{nome}'. O arquivo pode estar corrompido ou protegido por senha."
        ) from erro
    aba = next((n for n in pasta.sheetnames if _normalizar(n) in NOMES_ABA[tipo]), pasta.sheetnames[0])
    linhas = [list(linha) for linha in pasta[aba].iter_rows(values_only=True)]
    pasta.close()
    return linhas


def _carregar(fonte, nome):
    if isinstance(fonte, (str, Path)):
        caminho = Path(fonte)
        return caminho.read_bytes(), nome or caminho.name
    dados = fonte.getvalue() if hasattr(fonte, "getvalue") else fonte.read()
    return dados, nome or getattr(fonte, "name", "arquivo.csv")


def _localizar_cabecalho(linhas, tipo, nome):
    for numero, linha in enumerate(linhas[:30]):
        rotulos = [_normalizar(c) for c in linha]
        if any(r in ROTULOS_CODIGO for r in rotulos):
            return numero, rotulos
    raise ErroLeitura(
        f"{NOMES_TIPO[tipo]} ('{nome}'): não encontrei a linha de cabeçalho. "
        "A planilha precisa de uma coluna chamada 'Código', seguida de uma coluna por período."
    )


def ler_tabela(fonte, tipo: str, nome: str | None = None) -> TabelaLida:
    """Lê uma demonstração ('BP' ou 'DRE') e devolve valores por código e período."""
    dados, nome = _carregar(fonte, nome)
    extensao = Path(nome).suffix.lower()
    if extensao in {".csv", ".txt"}:
        linhas = _linhas_csv(dados)
    elif extensao in {".xlsx", ".xlsm"}:
        linhas = _linhas_excel(dados, tipo, nome)
    else:
        raise ErroLeitura(
            f"Formato '{extensao or 'desconhecido'}' não suportado. Envie um arquivo .xlsx ou .csv "
            "(arquivos .xls antigos devem ser salvos como .xlsx)."
        )

    inicio, rotulos = _localizar_cabecalho(linhas, tipo, nome)
    cabecalho = linhas[inicio]
    corpo = linhas[inicio + 1:]
    col_codigo = next(i for i, r in enumerate(rotulos) if r in ROTULOS_CODIGO)
    col_descricao = next((i for i, r in enumerate(rotulos) if r in ROTULOS_DESCRICAO), None)

    colunas = {}  # índice da coluna -> rótulo do período
    for i, bruto in enumerate(cabecalho):
        if i in (col_codigo, col_descricao) or not rotulos[i] or rotulos[i] in ROTULOS_IGNORADOS:
            continue
        periodo = _rotulo_periodo(bruto)
        if periodo in colunas.values():
            raise ErroLeitura(f"{NOMES_TIPO[tipo]}: o período '{periodo}' aparece em mais de uma coluna.")
        colunas[i] = periodo
    if not colunas:
        raise ErroLeitura(f"{NOMES_TIPO[tipo]}: nenhuma coluna de período foi encontrada.")

    valores, descricoes, avisos = {}, {}, []
    for deslocamento, linha in enumerate(corpo):
        numero_linha = inicio + 2 + deslocamento
        celula = lambda i: linha[i] if i < len(linha) else None
        codigo = normalizar_codigo(celula(col_codigo), tipo)
        descricao = str(celula(col_descricao) or "").strip() if col_descricao is not None else ""
        tem_valor = any(str(celula(i) if celula(i) is not None else "").strip() for i in colunas)
        if not codigo:
            if tem_valor:
                avisos.append(f"{tipo}, linha {numero_linha}: linha sem código ignorada ({descricao or 'sem descrição'}).")
            continue
        prefixos = ("1", "2") if tipo == "BP" else ("3",)
        if not re.fullmatch(r"\d+(\.\d+)*", codigo) or codigo.split(".")[0] not in prefixos:
            avisos.append(f"{tipo}, linha {numero_linha}: código '{codigo}' não pertence ao plano de contas e foi ignorado.")
            continue
        if codigo in valores:
            raise ErroLeitura(f"{NOMES_TIPO[tipo]}: o código {codigo} está repetido (linha {numero_linha}).")
        convertidos = {}
        for i, periodo in colunas.items():
            try:
                convertidos[periodo] = converter_numero(celula(i))
            except ValueError:
                raise ErroLeitura(
                    f"{NOMES_TIPO[tipo]}: valor inválido '{celula(i)}' na conta {codigo}, "
                    f"período {periodo} (linha {numero_linha})."
                ) from None
        valores[codigo] = convertidos
        descricoes[codigo] = descricao

    if not valores:
        raise ErroLeitura(
            f"{NOMES_TIPO[tipo]} ('{nome}'): nenhuma conta foi encontrada. Verifique se o arquivo correto "
            "foi enviado e se os códigos seguem o plano de contas."
        )
    tabela = pd.DataFrame.from_dict(valores, orient="index", columns=list(colunas.values())).astype(float)

    vazios = [p for p in tabela.columns if tabela[p].isna().all()]
    if len(vazios) == len(tabela.columns):
        raise ErroLeitura(
            f"{NOMES_TIPO[tipo]}: as colunas de período estão vazias. Se a planilha usa fórmulas, "
            "abra-a no Excel e salve novamente antes de enviar."
        )
    if vazios:
        avisos.append(f"{tipo}: coluna(s) sem valores ignorada(s): {', '.join(vazios)}.")
        tabela = tabela.drop(columns=vazios)

    chaves = {p: chave_periodo(p) for p in tabela.columns}
    if all(chaves.values()):
        tabela = tabela[sorted(tabela.columns, key=chaves.get)]
    elif len(tabela.columns) > 1:
        avisos.append(f"{tipo}: períodos sem data reconhecível; assumida a ordem cronológica da esquerda para a direita.")
    return TabelaLida(tabela, descricoes, avisos)
