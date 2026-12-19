"""Plano de contas padrão, identificado por código."""

CONTAS_BP = {
    "1": "Ativo Total",
    "1.1": "Ativo Circulante",
    "1.1.1": "Caixa e Equivalentes de Caixa",
    "1.1.2": "Aplicações Financeiras de Curto Prazo",
    "1.1.3": "Contas a Receber",
    "1.1.4": "Estoques",
    "1.1.5": "Outros Ativos Circulantes",
    "1.2": "Ativo Não Circulante",
    "1.2.1": "Realizável a Longo Prazo",
    "1.2.2": "Investimentos",
    "1.2.3": "Imobilizado",
    "1.2.4": "Intangível",
    "2": "Passivo e Patrimônio Líquido",
    "2.1": "Passivo Circulante",
    "2.1.1": "Fornecedores",
    "2.1.2": "Empréstimos e Financiamentos de Curto Prazo",
    "2.1.3": "Obrigações Trabalhistas",
    "2.1.4": "Obrigações Tributárias",
    "2.1.5": "Outros Passivos Circulantes",
    "2.2": "Passivo Não Circulante",
    "2.2.1": "Empréstimos e Financiamentos de Longo Prazo",
    "2.2.2": "Outras Obrigações de Longo Prazo",
    "2.3": "Patrimônio Líquido",
    "2.3.1": "Capital Social",
    "2.3.2": "Reservas",
    "2.3.3": "Lucros ou Prejuízos Acumulados",
}

CONTAS_DRE = {
    "3.01": "Receita Operacional Bruta",
    "3.02": "Deduções da Receita",
    "3.03": "Receita Operacional Líquida",
    "3.04": "Custo das Mercadorias e Serviços Vendidos",
    "3.05": "Lucro Bruto",
    "3.06": "Despesas Operacionais",
    "3.07": "Outras Receitas Operacionais",
    "3.08": "Depreciação e Amortização",
    "3.09": "Lucro Operacional (EBIT)",
    "3.10": "Receitas Financeiras",
    "3.11": "Despesas Financeiras",
    "3.12": "Lucro Antes dos Tributos",
    "3.13": "IR e CSLL",
    "3.14": "Lucro Líquido",
}

# Contas de despesa: armazenadas internamente como valores positivos.
CONTAS_DESPESA = ("3.02", "3.04", "3.06", "3.08", "3.11", "3.13")

# Grupos indispensáveis e grupos que podem não existir na empresa.
GRUPOS_OBRIGATORIOS = ("1.1", "2.1", "2.3")
GRUPOS_OPCIONAIS = ("1.2", "2.2")


def codigo_pai(codigo: str) -> str:
    """Retorna o código do grupo imediatamente superior ('' na raiz)."""
    return codigo.rsplit(".", 1)[0] if "." in codigo else ""
