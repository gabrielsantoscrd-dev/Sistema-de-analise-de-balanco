# Sistema de análise de balanço

Python 3.12, Streamlit, pandas, openpyxl, reportlab e matplotlib. Recebe BP e DRE (Excel/CSV) e gera
indicadores, análises vertical e horizontal, DuPont, capital de giro, Kanitz, diagnóstico e relatórios
em Excel e PDF.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `app.py` | Interface com seis abas. Somente apresentação. |
| `core/plano_contas.py` | Códigos do BP (1, 2) e da DRE (3.01 a 3.14). |
| `core/leitura.py` | Leitura de Excel/CSV, conversão de números, mensagens de erro (`ErroLeitura`). |
| `core/demonstracoes.py` | Totais por hierarquia, sinais da DRE, validações e avisos. |
| `core/indicadores.py` | Registro `INDICADORES` e cálculo. |
| `core/analises.py`, `dupont.py`, `capital_giro.py`, `kanitz.py`, `diagnostico.py` | Demais análises. |
| `core/analise.py` | Orquestra tudo (`Resultado`) e prepara tabelas para a interface. |
| `core/formatacao.py` | Formato numérico brasileiro. |
| `core/relatorio_excel.py`, `relatorio_pdf.py`, `graficos.py` | Relatórios. |
| `dados/` | Exemplo fictício, também oferecido como modelo de planilha. |
| `tests/` | pytest, incluindo teste da interface com `AppTest`. |

## Comandos (PowerShell, na raiz)

```powershell
py -3.12 -m venv .venv
```

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```powershell
.venv\Scripts\python.exe -m pytest
```

```powershell
.venv\Scripts\python.exe -m streamlit run app.py
```

## Convenções

- Código, comentários e textos em português, em tom formal.
- Nenhuma regra de negócio em `app.py`; cálculos ficam em `core/`.
- Contas são identificadas pelo código, nunca pelo nome.
- Números são `float` sem arredondamento; formatar apenas na apresentação (`formatacao.py`), no padrão
  `1.234,56`, com arredondamento comercial. Percentuais são guardados em pontos (12,0 = 12%).
- Valor não calculável é `NaN` e aparece como `n/d`. Nunca substituir por zero.
- Cada indicador novo ou alterado exige teste com valor conferido manualmente
  (`test_todos_os_indicadores_tem_valor_conferido` falha se faltar).
- Texto vindo do arquivo do usuário deve ser escapado no PDF e no Markdown e gravado como texto no Excel.
- Mudanças grandes de estrutura: apresentar o plano e aguardar confirmação.
- Alteração de fórmula: comparar com o PDF, propor e aguardar aprovação.

## Premissas de cálculo

Referência: `principais_fórmulas_análise_balanço.pdf` (material de terceiros, fora do versionamento).

- Prazos médios: ano comercial de 360 dias (semestre 180, trimestre 90, mês 30) e **saldo médio**
  (anterior + atual) / 2. Sem balanço anterior, resultam em `n/d`. Saldo médio zero resulta em prazo zero.
- Compras = CMV - estoque inicial + estoque final.
- ROE, ROA, Giro do Ativo e DuPont usam **saldo final**.
- Lucro Operacional = EBIT, antes do resultado financeiro. EBITDA = EBIT + 3.08; sem a conta 3.08, `n/d`.
  A depreciação informada em 3.08 não pode estar também em 3.04 ou 3.06.
- **Liquidez Geral segue o PDF**: (AC + todo o ANC) / (PC + PNC), por decisão do responsável (19/12/2026).
  Numericamente igual ao Grau de Solvência / 100.
- **Capital Permanente Líquido = PNC + PL - ANC**: divergência do PDF (que omite o PL), aprovada em
  19/12/2026. Assim, CPL = NCG + Saldo em Tesouraria quando o balanço fecha.
- Fleuriet: ACF = 1.1.1 + 1.1.2; PCF = 2.1.2; ACO = AC - ACF; PCO = PC - PCF.
- Kanitz usa a Liquidez Geral original do modelo, com Realizável a Longo Prazo (não a do PDF).
  Solvente se FI >= 0; Penumbra de -3 a 0; Insolvente abaixo de -3.
- PL menor ou igual a zero: ROE, PCT, IPL e Kanitz ficam `n/d`.
- Análise horizontal: `n/d` quando a base é zero ou negativa.
- Limites do diagnóstico são referências gerais (constantes em `diagnostico.py`), não constam do PDF.

## Regras de leitura

- Cabeçalho obrigatório: coluna `Código` e uma coluna por período; linhas de título acima são aceitas.
- Períodos com data ou ano são ordenados; caso contrário, vale a ordem das colunas.
- Grupo detalhado: conta não informada vale zero. Grupo informado só pelo total: contas ficam `n/d`.
- AC (1.1), PC (2.1) e PL (2.3) são obrigatórios; ANC e PNC ausentes valem zero, com aviso.
- Despesas da DRE podem vir positivas ou negativas; internamente são positivas.
- Total informado diferente da soma (tolerância de 1,00): mantém o informado e gera aviso.
