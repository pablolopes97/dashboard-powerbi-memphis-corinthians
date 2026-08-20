/*
  Exemplo de carga. Ajuste @Pasta para um caminho acessível pelo serviço SQL Server.
  Os CSVs usam UTF-8 com BOM, separador vírgula e cabeçalho na primeira linha.
  Para produção, prefira SSIS, Fabric Data Pipeline ou Power Query com tipagem explícita.
*/

DECLARE @Pasta nvarchar(1000) = N'C:\dados\memphis\';

-- Exemplo para uma dimensão. Repita o padrão na ordem:
-- dimensões -> fatos. O uso de SQL dinâmico é necessário para parametrizar o caminho.
DECLARE @sql nvarchar(max) = N'
BULK INSERT dw.dim_competicao
FROM ''' + REPLACE(@Pasta, '''', '''''') + N'dim_competicao.csv''
WITH (
    FORMAT = ''CSV'',
    FIRSTROW = 2,
    FIELDQUOTE = ''"'',
    CODEPAGE = ''65001'',
    TABLOCK
);';
EXEC sys.sp_executesql @sql;
GO

