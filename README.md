# Sistema de análise de balanço

Envie o Balanço Patrimonial e a DRE (Excel ou CSV) e obtenha indicadores, análises vertical e
horizontal, DuPont, capital de giro (Fleuriet), termômetro de Kanitz, diagnóstico automático e
relatórios em Excel e PDF.

## Instalação e execução

Requer Python 3.12. No PowerShell, na pasta do projeto:

```powershell
py -3.12 -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```

Testes:

```powershell
.venv\Scripts\python.exe -m pytest
```

## Formato das planilhas

Uma coluna `Código`, uma coluna opcional `Descrição` e uma coluna por período. Os modelos estão em
`dados/` e podem ser baixados na barra lateral. Em Excel, o BP e a DRE podem estar em um único arquivo,
em abas chamadas `BP` e `DRE` (envie-o nos dois campos).

| Código | Conta | Código | Conta |
|---|---|---|---|
| 1.1.1 | Caixa | 2.1.1 | Fornecedores |
| 1.1.2 | Aplicações de curto prazo | 2.1.2 | Empréstimos de curto prazo |
| 1.1.3 | Contas a receber | 2.1.3 a 2.1.5 | Trabalhistas, tributárias e outras |
| 1.1.4 | Estoques | 2.2.1 e 2.2.2 | Passivo não circulante |
| 1.1.5 | Outros circulantes | 2.3.1 a 2.3.3 | Patrimônio líquido |
| 1.2.1 | Realizável a longo prazo | 3.01 a 3.03 | Receita bruta, deduções e líquida |
| 1.2.2 | Investimentos | 3.04 e 3.05 | Custo e lucro bruto |
| 1.2.3 | Imobilizado | 3.06 a 3.09 | Despesas, outras receitas, depreciação e EBIT |
| 1.2.4 | Intangível | 3.10 a 3.14 | Resultado financeiro, tributos e lucro líquido |

As premissas de cálculo estão em `CLAUDE.md`.

## Limitações conhecidas

- As contas precisam seguir os códigos acima; não há conversão automática de outro plano de contas.
- Não há leitura de PDF ou de demonstrações digitalizadas, nem de arquivos `.xls` antigos.
- Todos os períodos devem ter a mesma duração. Fora do regime anual, ROE, ROA e giro não são anualizados.
- A margem EBITDA exige a depreciação em conta separada (3.08).
- Os prazos médios precisam do balanço do período anterior.
- O diagnóstico usa limites fixos, sem comparação setorial, e não considera a qualidade dos lançamentos.
- As fórmulas do PDF para empresas sem balanço (base mensal) e o Limite Técnico (NCG - SIBA) não foram
  implementados.

## Antes de comercializar

- Não há autenticação, controle de clientes nem política de dados (LGPD). A execução atual é local.
- O PDF de fórmulas é material de terceiros e não deve ser distribuído com o produto.
- Recomenda-se a validação das fórmulas e do diagnóstico por um contador.
