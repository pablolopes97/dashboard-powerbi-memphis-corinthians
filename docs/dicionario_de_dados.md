# Dicionário de dados

Arquivo principal: `dados/fato_jogos_memphis.csv`.

| Campo | Descrição |
|---|---|
| `jogo_id` | Identificador único da partida no modelo. |
| `data` | Data da partida no formato AAAA-MM-DD. |
| `temporada` | Temporada esportiva do registro. |
| `competicao` | Competição disputada. |
| `mando` | Indica se o Corinthians jogou em casa ou fora. |
| `adversario` | Clube adversário. |
| `gols_pro` | Gols marcados pelo Corinthians. |
| `gols_contra` | Gols sofridos pelo Corinthians. |
| `resultado` | Vitória (`V`), empate (`E`) ou derrota (`D`). |
| `pontos` | Pontos conquistados na partida: 3, 1 ou 0. |
| `titular` | Indicador binário de titularidade. |
| `minutos` | Minutos disputados por Memphis. |
| `gols_memphis` | Gols marcados por Memphis. |
| `assistencias_memphis` | Assistências registradas por Memphis. |
| `participacoes_gol` | Soma de gols e assistências. |
| `ordem_jogo` | Ordem cronológica dentro da passagem. |
| `saldo_gols` | Diferença entre gols pró e gols contra. |
| `entrou_como` | Classificação entre titular e reserva. |
| `teve_participacao_gol` | Indicador de gol ou assistência na partida. |
| `classico` | Indicador de clássico estadual. |
| `mata_mata` | Indicador de partida eliminatória. |
| `aproveitamento_jogo_pct` | Percentual dos pontos disponíveis conquistados. |
| `participacao_nos_gols_pct` | Percentual de participação nos gols do time no jogo. |
| `fonte_id` | Identificador das fontes utilizadas no registro. |

Os arquivos da pasta `dados/analises/` contêm recortes já agregados para temporada, competição, mando, fases da passagem, contexto e janelas comparativas.
