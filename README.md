# Dashboard Power BI | Memphis no Corinthians

Análise esportiva da primeira passagem de **Memphis Depay pelo Corinthians**, transformando dados públicos de partidas em uma visão sobre produção individual, desempenho coletivo e evolução ao longo do vínculo.

![Dashboard Memphis no Corinthians](assets/dashboard_final.png)

## Objetivo

O projeto busca responder uma pergunta central:

> O que os dados esportivos revelam sobre o impacto de Memphis no Corinthians?

O escopo é exclusivamente esportivo. Informações financeiras, comerciais e de marketing não fazem parte desta versão.

## Principais resultados

- **79 jogos**, **5.441 minutos**, **20 gols** e **15 assistências**.
- **35 participações em gols** e **0,579 G+A por 90 minutos**.
- Campanha do Corinthians no período: **40 vitórias, 18 empates e 21 derrotas**.
- Média de **1,75 ponto por jogo** durante o vínculo, contra **1,20** nos 15 jogos anteriores.
- Em mata-matas: **2,13 pontos por jogo** e 8 participações em gols em 16 partidas.
- Quando Memphis marcou ou deu assistência: **22 vitórias, 7 empates e 2 derrotas**, com **2,35 pontos por jogo**.
- A eficiência individual caiu de **0,999 G+A/90 em 2024** para **0,550 em 2025** e **0,212 em 2026**.
- Participação em um ciclo de **três títulos**: Paulista, Copa do Brasil e Supercopa.

## Processo do projeto

```mermaid
flowchart LR
    A[Fontes públicas] --> B[Python: tratamento]
    B --> C[SQL Server: modelo]
    C --> D[Power BI + DAX]
    D --> E[Dashboard final]
```

1. Coleta e conferência dos dados públicos.
2. Tratamento, padronização e testes com Python.
3. Organização em modelo analítico para SQL Server.
4. Criação dos indicadores e medidas DAX.
5. Desenvolvimento do dashboard em Power BI.
6. Revisão dos resultados e validação antes da publicação.

## Ferramentas utilizadas

- **Power BI:** visualização, modelagem e storytelling.
- **DAX:** indicadores esportivos e comparações.
- **Python:** tratamento, validação e geração dos recortes analíticos.
- **SQL Server:** modelo estrela e views de consumo.
- **Excel/CSV:** base consolidada e arquivos de intercâmbio.
- **LLMs:** apoio na pesquisa, estruturação, geração e revisão de código, sempre com conferência dos dados e resultados.

## Estrutura do repositório

```text
├── assets/       # Imagens utilizadas no projeto
├── dashboard/    # PDF e versão visual editável
├── dados/        # Base consolidada, fato principal, fontes e análises
├── docs/         # Metodologia, dicionário e texto do LinkedIn
├── powerbi/      # Tema, medidas DAX e guia de montagem
└── scripts/      # ETL em Python e modelo SQL Server
```

## Acesso rápido

- [Dashboard em PDF](dashboard/Dashboard_Memphis_Corinthians.pdf)
- [Metodologia](docs/metodologia.md)
- [Dicionário de dados](docs/dicionario_de_dados.md)
- [Medidas DAX](powerbi/medidas_dax.dax)
- [Guia de montagem no Power BI](powerbi/guia_montagem.md)

## Como reproduzir a etapa de dados

Requisitos: Python 3.10 ou superior.

```bash
pip install -r requirements.txt
python scripts/python/etl_modelagem.py
```

Os arquivos gerados serão salvos na pasta `outputs/`.

Para utilizar o modelo SQL Server:

1. Execute `scripts/sql/01_criar_modelo_sql_server.sql`.
2. Ajuste o caminho dos CSVs em `scripts/sql/03_carga_csv_exemplo.sql`.
3. Execute `scripts/sql/02_views_analiticas.sql` após a carga.
4. Conecte o Power BI às views criadas no schema `dw`.
5. Importe `powerbi/tema_corinthians.json` e utilize as medidas de `powerbi/medidas_dax.dax`.

## Fontes e período

- Dados de partidas e produção individual consolidados a partir de fontes públicas listadas em `dados/dim_fontes.csv`.
- Partidas analisadas: **21/09/2024 a 27/05/2026**.
- Data de corte da pesquisa: **17/08/2026**.

## Observação metodológica

A análise é descritiva. Comparações entre períodos ajudam a contextualizar a passagem, mas não provam que as mudanças no desempenho coletivo foram causadas exclusivamente pelo atleta.

## Autor

**Pablo Lopes**  
Engenheiro de Produção | Dados, processos e IA aplicada
