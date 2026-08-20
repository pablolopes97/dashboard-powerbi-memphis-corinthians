/* Views de consumo para Power BI. Execute após a carga dos CSVs. */

CREATE OR ALTER VIEW dw.vw_desempenho_memphis
AS
SELECT
    COUNT_BIG(*)                                                   AS jogos,
    SUM(CONVERT(bigint, titular))                                  AS titularidades,
    SUM(CONVERT(bigint, minutos))                                  AS minutos,
    SUM(CONVERT(bigint, gols_memphis))                             AS gols,
    SUM(CONVERT(bigint, assistencias_memphis))                     AS assistencias,
    SUM(CONVERT(bigint, participacoes_gol))                        AS participacoes_gol,
    CAST(90.0 * SUM(participacoes_gol) / NULLIF(SUM(minutos), 0)
         AS decimal(10,3))                                         AS participacoes_por_90,
    SUM(CONVERT(bigint, pontos))                                   AS pontos,
    CAST(1.0 * SUM(pontos) / NULLIF(COUNT_BIG(*), 0)
         AS decimal(10,3))                                         AS pontos_por_jogo,
    SUM(CASE WHEN resultado = 'V' THEN 1 ELSE 0 END)               AS vitorias,
    SUM(CASE WHEN resultado = 'E' THEN 1 ELSE 0 END)               AS empates,
    SUM(CASE WHEN resultado = 'D' THEN 1 ELSE 0 END)               AS derrotas,
    SUM(CONVERT(bigint, gols_pro))                                 AS gols_pro,
    SUM(CONVERT(bigint, gols_contra))                              AS gols_contra,
    SUM(CONVERT(bigint, teve_participacao_gol))                    AS jogos_com_participacao
FROM dw.fato_jogos_memphis;
GO

CREATE OR ALTER VIEW dw.vw_desempenho_por_temporada
AS
SELECT
    temporada,
    COUNT_BIG(*) AS jogos,
    SUM(minutos) AS minutos,
    SUM(gols_memphis) AS gols,
    SUM(assistencias_memphis) AS assistencias,
    SUM(participacoes_gol) AS participacoes_gol,
    CAST(90.0 * SUM(participacoes_gol) / NULLIF(SUM(minutos), 0) AS decimal(10,3)) AS participacoes_por_90,
    CAST(1.0 * SUM(pontos) / NULLIF(COUNT_BIG(*), 0) AS decimal(10,3)) AS pontos_por_jogo
FROM dw.fato_jogos_memphis
GROUP BY temporada;
GO

CREATE OR ALTER VIEW dw.vw_desempenho_por_competicao
AS
SELECT
    competicao,
    COUNT_BIG(*) AS jogos,
    SUM(minutos) AS minutos,
    SUM(gols_memphis) AS gols,
    SUM(assistencias_memphis) AS assistencias,
    SUM(participacoes_gol) AS participacoes_gol,
    CAST(90.0 * SUM(participacoes_gol) / NULLIF(SUM(minutos), 0) AS decimal(10,3)) AS participacoes_por_90,
    CAST(1.0 * SUM(pontos) / NULLIF(COUNT_BIG(*), 0) AS decimal(10,3)) AS pontos_por_jogo
FROM dw.fato_jogos_memphis
GROUP BY competicao;
GO

CREATE OR ALTER VIEW dw.vw_janelas_antes_durante_depois
AS
WITH janelas_externas AS (
    SELECT janela_id, janela, COUNT_BIG(*) AS jogos,
           SUM(pontos) AS pontos, SUM(gols_pro) AS gols_pro, SUM(gols_contra) AS gols_contra
    FROM dw.fato_janelas_corinthians
    GROUP BY janela_id, janela
), periodo_memphis AS (
    SELECT CAST(2 AS tinyint) AS janela_id, N'Com Memphis — 79 jogos' AS janela,
           COUNT_BIG(*) AS jogos, SUM(pontos) AS pontos,
           SUM(gols_pro) AS gols_pro, SUM(gols_contra) AS gols_contra
    FROM dw.fato_jogos_memphis
), uniao AS (
    SELECT * FROM janelas_externas
    UNION ALL
    SELECT * FROM periodo_memphis
)
SELECT
    u.janela_id,
    u.janela,
    d.ordem,
    d.status_amostra,
    u.jogos,
    u.pontos,
    CAST(1.0 * u.pontos / NULLIF(u.jogos, 0) AS decimal(10,3)) AS pontos_por_jogo,
    u.gols_pro,
    u.gols_contra,
    u.gols_pro - u.gols_contra AS saldo_gols
FROM uniao u
JOIN dw.dim_janela d ON d.janela_id = u.janela_id;
GO

CREATE OR ALTER VIEW dw.vw_qualidade_modelo
AS
SELECT N'Jogos de Memphis' AS indicador, COUNT_BIG(*) AS valor FROM dw.fato_jogos_memphis
UNION ALL SELECT N'Eventos G+A', SUM(quantidade) FROM dw.fato_eventos_ga
UNION ALL SELECT N'Jogos antes', COUNT_BIG(*) FROM dw.fato_janelas_corinthians WHERE janela_id = 1
UNION ALL SELECT N'Jogos depois', COUNT_BIG(*) FROM dw.fato_janelas_corinthians WHERE janela_id = 3;
GO

