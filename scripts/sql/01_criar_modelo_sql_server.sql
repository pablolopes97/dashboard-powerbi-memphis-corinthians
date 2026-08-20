/*
  Memphis no Corinthians — Etapa 3
  Modelo em estrela para SQL Server 2019+.
  Escopo exclusivo: partidas e desempenho esportivo.
*/

SET NOCOUNT ON;
SET XACT_ABORT ON;
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'dw')
    EXEC(N'CREATE SCHEMA dw');
GO

DROP TABLE IF EXISTS dw.fato_eventos_ga;
DROP TABLE IF EXISTS dw.fato_janelas_corinthians;
DROP TABLE IF EXISTS dw.fato_jogos_memphis;
DROP TABLE IF EXISTS dw.dim_fonte;
DROP TABLE IF EXISTS dw.dim_status_periodo;
DROP TABLE IF EXISTS dw.dim_janela;
DROP TABLE IF EXISTS dw.dim_adversario;
DROP TABLE IF EXISTS dw.dim_competicao;
DROP TABLE IF EXISTS dw.dim_temporada;
DROP TABLE IF EXISTS dw.dim_data;
GO

CREATE TABLE dw.dim_data (
    data_id            int           NOT NULL PRIMARY KEY,
    data               date          NOT NULL UNIQUE,
    ano                smallint      NOT NULL,
    mes                tinyint       NOT NULL,
    nome_mes           nvarchar(20)  NOT NULL,
    trimestre          char(2)       NOT NULL,
    dia_semana_num     tinyint       NOT NULL,
    dia_semana         nvarchar(20)  NOT NULL,
    CONSTRAINT CK_dim_data_mes CHECK (mes BETWEEN 1 AND 12),
    CONSTRAINT CK_dim_data_dia_semana CHECK (dia_semana_num BETWEEN 1 AND 7)
);
GO

CREATE TABLE dw.dim_temporada (
    temporada_id       smallint      NOT NULL PRIMARY KEY,
    temporada          smallint      NOT NULL UNIQUE,
    status_temporada   nvarchar(60)  NOT NULL
);
GO

CREATE TABLE dw.dim_competicao (
    competicao_id      smallint      NOT NULL PRIMARY KEY,
    competicao         nvarchar(60)  NOT NULL UNIQUE,
    tipo_competicao    nvarchar(30)  NOT NULL
);
GO

CREATE TABLE dw.dim_adversario (
    adversario_id      smallint       NOT NULL PRIMARY KEY,
    adversario         nvarchar(100)  NOT NULL UNIQUE,
    classico           bit            NOT NULL
);
GO

CREATE TABLE dw.dim_janela (
    janela_id          tinyint        NOT NULL PRIMARY KEY,
    janela             nvarchar(60)   NOT NULL UNIQUE,
    ordem              tinyint        NOT NULL,
    status_amostra     nvarchar(60)   NOT NULL
);
GO

CREATE TABLE dw.dim_status_periodo (
    evento_id          varchar(20)     NOT NULL PRIMARY KEY,
    data               date            NOT NULL,
    evento             nvarchar(200)   NOT NULL,
    vinculo            varchar(20)     NULL,
    status_na_data     nvarchar(60)    NOT NULL,
    impacto_no_modelo  nvarchar(300)   NULL,
    fonte_id           varchar(100)    NULL,
    observacao         nvarchar(500)   NULL
);
GO

CREATE TABLE dw.dim_fonte (
    fonte_id           varchar(20)      NOT NULL PRIMARY KEY,
    fonte              nvarchar(160)    NOT NULL,
    tipo               nvarchar(80)     NULL,
    nivel              varchar(10)      NULL,
    uso                nvarchar(300)    NULL,
    status             nvarchar(40)     NULL,
    url                nvarchar(1000)   NULL,
    data_corte         date             NULL
);
GO

CREATE TABLE dw.fato_jogos_memphis (
    jogo_id                       varchar(30)      NOT NULL PRIMARY KEY,
    vinculo_id                    varchar(20)      NOT NULL,
    data                           date             NOT NULL,
    temporada                     smallint         NOT NULL,
    competicao                    nvarchar(60)     NOT NULL,
    mando                          nvarchar(10)     NOT NULL,
    adversario                     nvarchar(100)    NOT NULL,
    gols_pro                       tinyint          NOT NULL,
    gols_contra                    tinyint          NOT NULL,
    resultado                      char(1)          NOT NULL,
    pontos                         tinyint          NOT NULL,
    titular                        bit              NOT NULL,
    minutos                        smallint         NOT NULL,
    gols_memphis                   tinyint          NOT NULL,
    assistencias_memphis           tinyint          NOT NULL,
    participacoes_gol              tinyint          NOT NULL,
    observacao                     nvarchar(500)    NULL,
    fonte_id                       varchar(100)     NULL,
    ordem_jogo                     smallint         NOT NULL,
    data_id                        int              NOT NULL,
    ano_mes                        char(7)          NOT NULL,
    saldo_gols                     smallint         NOT NULL,
    entrou_como                    nvarchar(10)     NOT NULL,
    teve_participacao_gol          bit              NOT NULL,
    classico                       bit              NOT NULL,
    mata_mata                      bit              NOT NULL,
    aproveitamento_jogo_pct        decimal(6,2)     NOT NULL,
    participacao_nos_gols_pct      decimal(7,2)     NOT NULL,
    competicao_id                  smallint         NOT NULL,
    adversario_id                  smallint         NOT NULL,
    temporada_id                   smallint         NOT NULL,
    CONSTRAINT CK_fato_jogos_resultado CHECK (resultado IN ('V','E','D')),
    CONSTRAINT CK_fato_jogos_mando CHECK (mando IN (N'Casa',N'Fora')),
    CONSTRAINT CK_fato_jogos_pontos CHECK (pontos IN (0,1,3)),
    CONSTRAINT FK_fato_jogos_data FOREIGN KEY (data_id) REFERENCES dw.dim_data(data_id),
    CONSTRAINT FK_fato_jogos_temporada FOREIGN KEY (temporada_id) REFERENCES dw.dim_temporada(temporada_id),
    CONSTRAINT FK_fato_jogos_competicao FOREIGN KEY (competicao_id) REFERENCES dw.dim_competicao(competicao_id),
    CONSTRAINT FK_fato_jogos_adversario FOREIGN KEY (adversario_id) REFERENCES dw.dim_adversario(adversario_id)
);
GO

CREATE TABLE dw.fato_janelas_corinthians (
    jogo_janela_id                 varchar(20)      NOT NULL PRIMARY KEY,
    data                           date             NOT NULL,
    janela                         nvarchar(60)     NOT NULL,
    competicao                     nvarchar(60)     NOT NULL,
    mando                          nvarchar(10)     NOT NULL,
    adversario                     nvarchar(100)    NOT NULL,
    gols_pro                       tinyint          NOT NULL,
    gols_contra                    tinyint          NOT NULL,
    resultado                      char(1)          NOT NULL,
    pontos                         tinyint          NOT NULL,
    observacao                     nvarchar(500)    NULL,
    fonte_id                       varchar(100)     NULL,
    data_id                        int              NOT NULL,
    janela_id                      tinyint          NOT NULL,
    competicao_id                  smallint         NOT NULL,
    adversario_id                  smallint         NOT NULL,
    saldo_gols                     smallint         NOT NULL,
    aproveitamento_jogo_pct        decimal(6,2)     NOT NULL,
    CONSTRAINT CK_fato_janelas_resultado CHECK (resultado IN ('V','E','D')),
    CONSTRAINT CK_fato_janelas_mando CHECK (mando IN (N'Casa',N'Fora')),
    CONSTRAINT CK_fato_janelas_pontos CHECK (pontos IN (0,1,3)),
    CONSTRAINT FK_fato_janelas_data FOREIGN KEY (data_id) REFERENCES dw.dim_data(data_id),
    CONSTRAINT FK_fato_janelas_janela FOREIGN KEY (janela_id) REFERENCES dw.dim_janela(janela_id),
    CONSTRAINT FK_fato_janelas_competicao FOREIGN KEY (competicao_id) REFERENCES dw.dim_competicao(competicao_id),
    CONSTRAINT FK_fato_janelas_adversario FOREIGN KEY (adversario_id) REFERENCES dw.dim_adversario(adversario_id)
);
GO

CREATE TABLE dw.fato_eventos_ga (
    evento_id          varchar(20)      NOT NULL PRIMARY KEY,
    jogo_id            varchar(30)      NOT NULL,
    data               date             NOT NULL,
    competicao         nvarchar(60)     NOT NULL,
    adversario         nvarchar(100)    NOT NULL,
    tipo               nvarchar(20)     NOT NULL,
    quantidade         tinyint          NOT NULL,
    fonte_id           varchar(100)     NULL,
    status             nvarchar(40)     NULL,
    data_id            int              NOT NULL,
    tipo_evento_id     tinyint          NOT NULL,
    temporada_id       smallint         NOT NULL,
    competicao_id      smallint         NOT NULL,
    adversario_id      smallint         NOT NULL,
    mando              nvarchar(10)     NOT NULL,
    resultado          char(1)          NOT NULL,
    CONSTRAINT CK_fato_eventos_tipo CHECK (tipo IN (N'Gol',N'Assistência')),
    CONSTRAINT CK_fato_eventos_quantidade CHECK (quantidade > 0),
    CONSTRAINT FK_fato_eventos_jogo FOREIGN KEY (jogo_id) REFERENCES dw.fato_jogos_memphis(jogo_id),
    CONSTRAINT FK_fato_eventos_data FOREIGN KEY (data_id) REFERENCES dw.dim_data(data_id),
    CONSTRAINT FK_fato_eventos_temporada FOREIGN KEY (temporada_id) REFERENCES dw.dim_temporada(temporada_id),
    CONSTRAINT FK_fato_eventos_competicao FOREIGN KEY (competicao_id) REFERENCES dw.dim_competicao(competicao_id),
    CONSTRAINT FK_fato_eventos_adversario FOREIGN KEY (adversario_id) REFERENCES dw.dim_adversario(adversario_id)
);
GO

CREATE INDEX IX_fato_jogos_data ON dw.fato_jogos_memphis(data_id);
CREATE INDEX IX_fato_jogos_competicao ON dw.fato_jogos_memphis(competicao_id);
CREATE INDEX IX_fato_jogos_adversario ON dw.fato_jogos_memphis(adversario_id);
CREATE INDEX IX_fato_janelas_janela_data ON dw.fato_janelas_corinthians(janela_id, data_id);
CREATE INDEX IX_fato_eventos_jogo ON dw.fato_eventos_ga(jogo_id);
GO

