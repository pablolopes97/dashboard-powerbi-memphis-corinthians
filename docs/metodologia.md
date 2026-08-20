# Metodologia

## 1. Definição do escopo

O recorte considera somente as partidas disputadas por Memphis Depay pelo Corinthians em sua primeira passagem. O modelo não utiliza estimativas financeiras, vendas de camisas, retorno de marketing ou direitos de imagem.

## 2. Coleta

Os registros foram consolidados a partir de fontes públicas especializadas e históricas. A relação das fontes, URLs, usos e datas de corte está disponível em `dados/dim_fontes.csv`.

## 3. Tratamento

O script Python padroniza datas, competições, adversários e resultados; calcula campos derivados; cria dimensões e fatos; gera agregações; e executa testes de consistência.

## 4. Modelagem

O modelo SQL Server utiliza estrutura em estrela, com a tabela `fato_jogos_memphis` conectada às dimensões de data, temporada, competição e adversário. Views analíticas simplificam o consumo no Power BI.

## 5. Indicadores

Os principais indicadores são jogos, minutos, gols, assistências, G+A, G+A/90, pontos por jogo, aproveitamento, saldo de gols e participação nos gols do time.

## 6. Validação

Foram verificados totais de partidas, temporadas, competições, resultados, minutos, gols, assistências e consistência entre campos relacionados. A revisão final aprovou 15 de 15 testes.

## 7. Limitações

- A análise é descritiva e não estabelece causalidade individual.
- Assistências podem variar conforme o critério adotado por diferentes provedores.
- O recorte compara contextos esportivos diferentes ao longo do tempo.
- A data de corte da pesquisa é 17/08/2026.
