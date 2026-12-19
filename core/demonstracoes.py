"""Consolidação e validação das demonstrações lidas."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .formatacao import numero
from .leitura import ErroLeitura, ler_tabela
from .plano_contas import (
    CONTAS_BP,
    CONTAS_DESPESA,
    CONTAS_DRE,
    GRUPOS_OBRIGATORIOS,
    GRUPOS_OPCIONAIS,
    codigo_pai,
)

# Diferença aceita entre totais, para absorver arredondamentos.
TOLERANCIA = 1.0


@dataclass
class Demonstracoes:
    bp: pd.DataFrame
    dre: pd.DataFrame
    periodos: list  # períodos presentes no BP e na DRE, em ordem cronológica
    descricoes: dict
    avisos: list

    def conta(self, codigo: str) -> pd.Series:
        """Valores da conta nos períodos analisados (NaN quando não disponível)."""
        tabela = self.dre if codigo.startswith("3") else self.bp
        if codigo not in tabela.index:
            return pd.Series(np.nan, index=self.periodos, dtype=float)
        return tabela.loc[codigo, self.periodos].astype(float)

    def saldo_medio(self, codigo: str) -> pd.Series:
        """Média entre o saldo do período e o do balanço anterior (NaN sem período anterior)."""
        if codigo not in self.bp.index:
            return pd.Series(np.nan, index=self.periodos, dtype=float)
        linha = self.bp.loc[codigo]
        return ((linha + linha.shift(1)) / 2)[self.periodos].astype(float)

    def saldo_anterior(self, codigo: str) -> pd.Series:
        if codigo not in self.bp.index:
            return pd.Series(np.nan, index=self.periodos, dtype=float)
        return self.bp.loc[codigo].shift(1)[self.periodos].astype(float)


def _ordenar_codigos(codigos) -> list:
    return sorted(codigos, key=lambda c: [int(p) for p in c.split(".")])


def _divergencias(rotulo, informado: pd.Series, calculado: pd.Series) -> list:
    avisos = []
    for periodo in informado.index:
        a, b = informado[periodo], calculado[periodo]
        if pd.notna(a) and pd.notna(b) and abs(a - b) > TOLERANCIA:
            avisos.append(
                f"{rotulo} em {periodo}: o total informado ({numero(a)}) difere da soma das contas "
                f"({numero(b)}). Foi mantido o valor informado."
            )
    return avisos


def consolidar_bp(tabela: pd.DataFrame) -> tuple[pd.DataFrame, list]:
    """Calcula os grupos sintéticos e valida os totais do balanço."""
    avisos = []
    codigos = set(tabela.index) | set(CONTAS_BP)
    for codigo in list(codigos):
        while codigo_pai(codigo):
            codigo = codigo_pai(codigo)
            codigos.add(codigo)
    bp = tabela.reindex(_ordenar_codigos(codigos))

    fora_do_plano = [c for c in tabela.index if c not in CONTAS_BP and c.count(".") == 2]
    if fora_do_plano:
        avisos.append(
            f"Contas fora do plano padrão, somadas ao respectivo grupo: {', '.join(fora_do_plano)}."
        )

    grupos = {codigo_pai(c) for c in codigos if codigo_pai(c)}
    for grupo in sorted(grupos, key=lambda c: c.count("."), reverse=True):
        filhos = [c for c in bp.index if codigo_pai(c) == grupo]
        soma = bp.loc[filhos].sum(min_count=1)
        informado = bp.loc[grupo]
        if grupo in tabela.index:
            avisos += _divergencias(f"Conta {grupo}", informado, soma)
        bp.loc[grupo] = informado.fillna(soma)
        # Com o grupo detalhado, a conta não informada equivale a zero. Os grupos
        # principais (1.1, 2.3 etc.) não são zerados aqui: são validados adiante.
        if "." in grupo:
            for periodo in bp.columns[soma.notna()]:
                bp.loc[filhos, periodo] = bp.loc[filhos, periodo].fillna(0.0)

    for grupo in GRUPOS_OPCIONAIS:
        ausentes = bp.columns[bp.loc[grupo].isna()]
        if len(ausentes):
            avisos.append(f"{CONTAS_BP[grupo]} não informado em {', '.join(ausentes)}; considerado zero.")
            filhos = [c for c in bp.index if c.startswith(grupo + ".")]
            bp.loc[[grupo, *filhos], ausentes] = 0.0

    for grupo in GRUPOS_OBRIGATORIOS:
        ausentes = bp.columns[bp.loc[grupo].isna()]
        if len(ausentes):
            raise ErroLeitura(
                f"Balanço Patrimonial: não foi possível determinar o {CONTAS_BP[grupo]} (código {grupo}) "
                f"em {', '.join(ausentes)}. Informe o total ou as contas do grupo."
            )

    for periodo in bp.columns:
        diferenca = bp.loc["1", periodo] - bp.loc["2", periodo]
        if abs(diferenca) > TOLERANCIA:
            avisos.append(
                f"O balanço não fecha em {periodo}: Ativo {numero(bp.loc['1', periodo])}, Passivo + PL "
                f"{numero(bp.loc['2', periodo])}, diferença {numero(diferenca)}."
            )
    return bp, avisos


def consolidar_dre(tabela: pd.DataFrame) -> tuple[pd.DataFrame, list]:
    """Padroniza os sinais, calcula os subtotais ausentes e valida os informados."""
    avisos = []
    tabela = tabela.copy()

    # Subcontas (ex.: 3.06.01) são somadas à conta principal quando esta não é informada.
    subcontas = [c for c in tabela.index if c.count(".") >= 2]
    for conta in sorted({".".join(c.split(".")[:2]) for c in subcontas}):
        soma = tabela.loc[[c for c in subcontas if c.startswith(conta + ".")]].sum(min_count=1)
        tabela.loc[conta] = tabela.loc[conta].fillna(soma) if conta in tabela.index else soma
    tabela = tabela.drop(index=subcontas)

    desconhecidas = [c for c in tabela.index if c not in CONTAS_DRE]
    if desconhecidas:
        avisos.append(f"DRE: contas fora do plano ignoradas: {', '.join(desconhecidas)}.")
    dre = tabela.reindex(list(CONTAS_DRE))

    # Convenção de sinais: despesas podem vir positivas ou negativas na planilha.
    sinais = dre.loc[[c for c in CONTAS_DESPESA if c != "3.13"]]
    if (sinais > 0).any().any() and (sinais < 0).any().any():
        avisos.append("DRE: há despesas com sinais positivos e negativos; confira o sinal de cada conta.")
    if sinais.sum().sum() < 0:
        dre.loc[list(CONTAS_DESPESA)] = -dre.loc[list(CONTAS_DESPESA)]

    def zero(codigo):
        return dre.loc[codigo].fillna(0.0)

    def definir(codigo, calculado):
        avisos.extend(_divergencias(f"DRE, {CONTAS_DRE[codigo]}", dre.loc[codigo], calculado))
        dre.loc[codigo] = dre.loc[codigo].fillna(calculado)

    definir("3.03", dre.loc["3.01"] - zero("3.02"))
    if dre.loc["3.03"].isna().any():
        raise ErroLeitura(
            "DRE: não foi possível determinar a Receita Operacional Líquida (código 3.03 ou 3.01) "
            "em todos os períodos."
        )

    custo_derivado = dre.loc["3.03"] - dre.loc["3.05"]
    dre.loc["3.04"] = dre.loc["3.04"].fillna(custo_derivado)
    sem_custo = dre.columns[dre.loc["3.04"].isna()]
    detalhada = dre.loc[["3.04", "3.06", "3.07", "3.08"]].notna().any()
    if len(sem_custo):
        avisos.append(f"DRE: custo não informado em {', '.join(sem_custo)}; considerado zero.")
    definir("3.05", (dre.loc["3.03"] - zero("3.04")).where(detalhada))

    ebit = dre.loc["3.05"] - zero("3.06") + zero("3.07") - zero("3.08")
    definir("3.09", ebit.where(detalhada))
    definir("3.12", dre.loc["3.09"] + zero("3.10") - zero("3.11"))
    definir("3.14", dre.loc["3.12"] - zero("3.13"))

    if dre.loc["3.14"].isna().any():
        raise ErroLeitura(
            "DRE: não foi possível determinar o Lucro Líquido. Informe o código 3.14 ou as contas de "
            "custos e despesas."
        )
    for codigo in ("3.04", "3.06", "3.07", "3.10", "3.11", "3.13"):
        dre.loc[codigo] = dre.loc[codigo].fillna(0.0)
    if dre.loc["3.08"].isna().any():
        avisos.append("Depreciação e Amortização (3.08) não informada: EBITDA não calculado nesses períodos.")
    return dre, avisos


def montar(fonte_bp, fonte_dre, nome_bp=None, nome_dre=None) -> Demonstracoes:
    """Lê os dois arquivos e devolve as demonstrações consolidadas."""
    lido_bp = ler_tabela(fonte_bp, "BP", nome_bp)
    lido_dre = ler_tabela(fonte_dre, "DRE", nome_dre)
    periodos = [p for p in lido_bp.valores.columns if p in lido_dre.valores.columns]
    if not periodos:
        raise ErroLeitura(
            "O Balanço Patrimonial e a DRE não têm períodos em comum. Períodos do BP: "
            f"{', '.join(lido_bp.valores.columns)}; períodos da DRE: {', '.join(lido_dre.valores.columns)}."
        )
    bp, avisos_bp = consolidar_bp(lido_bp.valores)
    dre, avisos_dre = consolidar_dre(lido_dre.valores[periodos])

    avisos = lido_bp.avisos + lido_dre.avisos + avisos_bp + avisos_dre
    sem_par = sorted(set(lido_dre.valores.columns) - set(periodos))
    if sem_par:
        avisos.append(f"Períodos da DRE sem balanço correspondente foram ignorados: {', '.join(sem_par)}.")

    descricoes = {**CONTAS_BP, **CONTAS_DRE}
    for codigo, texto in {**lido_bp.descricoes, **lido_dre.descricoes}.items():
        if codigo not in descricoes:
            descricoes[codigo] = texto or codigo
    return Demonstracoes(bp, dre, periodos, descricoes, avisos)
