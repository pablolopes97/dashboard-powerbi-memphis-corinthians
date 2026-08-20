#!/usr/bin/env python3
"""Etapa 3 — tratamento e modelagem esportiva Memphis/Corinthians.

Entrada: workbook validado da Etapa 2.
Saídas: CSVs tratados, banco SQLite de validação, manifesto e relatório técnico.
O escopo é exclusivamente esportivo.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


REPO_DIR = Path(__file__).resolve().parents[2]
PACKAGE_DIR = REPO_DIR / "outputs"
DEFAULT_INPUT = REPO_DIR / "dados" / "base_dados_memphis_corinthians.xlsx"
DATA_DIR = PACKAGE_DIR / "dados"
DB_DIR = PACKAGE_DIR / "database"
REPORT_DIR = PACKAGE_DIR / "relatorios"

EXPECTED_SEASONS = {2024: 14, 2025: 51, 2026: 14}
EXPECTED_COMPETITIONS = {
    "Brasileiro": 42,
    "Paulista": 16,
    "Copa do Brasil": 8,
    "Sul-Americana": 7,
    "Libertadores": 5,
    "Supercopa": 1,
}
CLASSIC_OPPONENTS = {"Palmeiras", "Santos", "São Paulo"}
KNOCKOUT_PATTERN = re.compile(r"oitavas|quartas|semifinal|final|título|avanço", re.I)


def slug(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", ascii_text.lower()).strip("_")


def read_table(workbook: Any, sheet_name: str, start_row: int = 4, end_row: int | None = None) -> pd.DataFrame:
    sheet = workbook[sheet_name]
    rows = list(sheet.iter_rows(min_row=start_row, max_row=end_row or sheet.max_row, values_only=True))
    if not rows:
        raise ValueError(f"Aba vazia: {sheet_name}")
    headers = [str(value) if value is not None else f"col_{idx}" for idx, value in enumerate(rows[0], start=1)]
    frame = pd.DataFrame(rows[1:], columns=headers).dropna(how="all")
    return frame.reset_index(drop=True)


def to_iso_date(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="raise").dt.strftime("%Y-%m-%d")


def ratio(numerator: float, denominator: float, multiplier: float = 1.0) -> float:
    return round(float(numerator) / float(denominator) * multiplier, 4) if denominator else 0.0


def bootstrap_mean_ci(values: pd.Series, seed: int, iterations: int = 30000) -> tuple[float, float]:
    array = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    samples = rng.choice(array, size=(iterations, len(array)), replace=True).mean(axis=1)
    low, high = np.percentile(samples, [2.5, 97.5])
    return round(float(low), 4), round(float(high), 4)


def bootstrap_diff_ci(a: pd.Series, b: pd.Series, seed: int, iterations: int = 30000) -> tuple[float, float]:
    av = np.asarray(a, dtype=float)
    bv = np.asarray(b, dtype=float)
    rng = np.random.default_rng(seed)
    am = rng.choice(av, size=(iterations, len(av)), replace=True).mean(axis=1)
    bm = rng.choice(bv, size=(iterations, len(bv)), replace=True).mean(axis=1)
    low, high = np.percentile(am - bm, [2.5, 97.5])
    return round(float(low), 4), round(float(high), 4)


def summarize_games(frame: pd.DataFrame, label: str, order: int) -> dict[str, Any]:
    games = len(frame)
    minutes = int(frame["minutos"].sum())
    goals = int(frame["gols_memphis"].sum())
    assists = int(frame["assistencias_memphis"].sum())
    goal_actions = goals + assists
    gf = int(frame["gols_pro"].sum())
    ga = int(frame["gols_contra"].sum())
    wins = int((frame["resultado"] == "V").sum())
    draws = int((frame["resultado"] == "E").sum())
    losses = int((frame["resultado"] == "D").sum())
    return {
        "ordem": order,
        "recorte": label,
        "jogos": games,
        "vitorias": wins,
        "empates": draws,
        "derrotas": losses,
        "pontos": int(frame["pontos"].sum()),
        "pontos_por_jogo": round(float(frame["pontos"].mean()), 4),
        "aproveitamento_pct": ratio(frame["pontos"].sum(), games * 3, 100),
        "gols_pro": gf,
        "gols_contra": ga,
        "saldo_gols": gf - ga,
        "gols_pro_por_jogo": ratio(gf, games),
        "gols_contra_por_jogo": ratio(ga, games),
        "titularidades": int(frame["titular"].sum()),
        "minutos": minutes,
        "gols_memphis": goals,
        "assistencias_memphis": assists,
        "participacoes_gol": goal_actions,
        "gols_por_90": ratio(goals, minutes, 90),
        "assistencias_por_90": ratio(assists, minutes, 90),
        "participacoes_por_90": ratio(goal_actions, minutes, 90),
        "jogos_com_participacao": int((frame["participacoes_gol"] > 0).sum()),
        "pct_jogos_com_participacao": ratio((frame["participacoes_gol"] > 0).sum(), games, 100),
        "participacoes_sobre_gols_time_pct": ratio(goal_actions, gf, 100),
    }


def summarize_window(frame: pd.DataFrame, label: str, order: int, status: str) -> dict[str, Any]:
    games = len(frame)
    gf = int(frame["gols_pro"].sum())
    ga = int(frame["gols_contra"].sum())
    ppg = float(frame["pontos"].mean())
    ci_low, ci_high = bootstrap_mean_ci(frame["pontos"], 100 + order)
    return {
        "ordem": order,
        "janela": label,
        "status_amostra": status,
        "jogos": games,
        "vitorias": int((frame["resultado"] == "V").sum()),
        "empates": int((frame["resultado"] == "E").sum()),
        "derrotas": int((frame["resultado"] == "D").sum()),
        "pontos_por_jogo": round(ppg, 4),
        "ppg_ic95_inferior": ci_low,
        "ppg_ic95_superior": ci_high,
        "aproveitamento_pct": ratio(frame["pontos"].sum(), games * 3, 100),
        "gols_pro": gf,
        "gols_contra": ga,
        "saldo_gols": gf - ga,
        "gols_pro_por_jogo": ratio(gf, games),
        "gols_contra_por_jogo": ratio(ga, games),
    }


@dataclass
class Check:
    check_id: str
    description: str
    expected: str
    observed: str
    passed: bool
    severity: str = "critica"

    def as_dict(self) -> dict[str, Any]:
        return {
            "check_id": self.check_id,
            "descricao": self.description,
            "esperado": self.expected,
            "observado": self.observed,
            "status": "PASSOU" if self.passed else "FALHOU",
            "criticidade": self.severity,
        }


def make_check(check_id: str, description: str, expected: Any, observed: Any, predicate: Callable[[], bool], severity: str = "critica") -> Check:
    return Check(check_id, description, str(expected), str(observed), bool(predicate()), severity)


def main(input_path: Path) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DB_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    workbook = load_workbook(input_path, data_only=True, read_only=False)
    raw_games = read_table(workbook, "01_Jogos_79")
    raw_events = read_table(workbook, "03_Eventos_GA")
    raw_windows = read_table(workbook, "04_Janelas_Clube", end_row=24)
    raw_status = read_table(workbook, "05_Status_Periodo", end_row=14)
    raw_sources = read_table(workbook, "06_Fontes_Log", end_row=15)

    games = raw_games.rename(columns={
        "competição": "competicao",
        "adversário": "adversario",
        "GF": "gols_pro",
        "GA": "gols_contra",
        "gols": "gols_memphis",
        "assistências": "assistencias_memphis",
        "G+A": "participacoes_gol",
        "observação": "observacao",
    }).copy()
    numeric_game_columns = [
        "temporada", "gols_pro", "gols_contra", "pontos", "titular", "minutos",
        "gols_memphis", "assistencias_memphis", "participacoes_gol",
    ]
    for column in numeric_game_columns:
        games[column] = pd.to_numeric(games[column], errors="raise").astype(int)
    games["data"] = to_iso_date(games["data"])
    games["ordem_jogo"] = np.arange(1, len(games) + 1)
    games["data_id"] = games["data"].str.replace("-", "", regex=False).astype(int)
    games["ano_mes"] = games["data"].str[:7]
    games["saldo_gols"] = games["gols_pro"] - games["gols_contra"]
    games["entrou_como"] = np.where(games["titular"].eq(1), "Titular", "Reserva")
    games["teve_participacao_gol"] = games["participacoes_gol"].gt(0).astype(int)
    games["classico"] = games["adversario"].isin(CLASSIC_OPPONENTS).astype(int)
    games["mata_mata"] = games["observacao"].fillna("").map(lambda value: int(bool(KNOCKOUT_PATTERN.search(str(value)))))
    games["aproveitamento_jogo_pct"] = (games["pontos"] / 3 * 100).round(2)
    games["participacao_nos_gols_pct"] = np.where(
        games["gols_pro"].gt(0),
        (games["participacoes_gol"] / games["gols_pro"] * 100).round(2),
        0.0,
    )

    competition_order = ["Brasileiro", "Paulista", "Copa do Brasil", "Sul-Americana", "Libertadores", "Supercopa"]
    dim_competicao = pd.DataFrame({
        "competicao_id": range(1, len(competition_order) + 1),
        "competicao": competition_order,
        "tipo_competicao": ["Liga", "Estadual", "Copa", "Continental", "Continental", "Supercopa"],
    })
    competition_map = dict(zip(dim_competicao["competicao"], dim_competicao["competicao_id"]))
    games["competicao_id"] = games["competicao"].map(competition_map).astype(int)

    opponent_order = sorted(set(games["adversario"]).union(set(raw_windows["adversário"])))
    dim_adversario = pd.DataFrame({
        "adversario_id": range(1, len(opponent_order) + 1),
        "adversario": opponent_order,
    })
    dim_adversario["classico"] = dim_adversario["adversario"].isin(CLASSIC_OPPONENTS).astype(int)
    opponent_map = dict(zip(dim_adversario["adversario"], dim_adversario["adversario_id"]))
    games["adversario_id"] = games["adversario"].map(opponent_map).astype(int)

    dim_temporada = pd.DataFrame({
        "temporada_id": [2024, 2025, 2026],
        "temporada": [2024, 2025, 2026],
        "status_temporada": ["Parcial da passagem", "Completa", "Parcial até 27/05"],
    })
    games["temporada_id"] = games["temporada"]

    windows = raw_windows.rename(columns={
        "competição": "competicao",
        "adversário": "adversario",
        "GF": "gols_pro",
        "GA": "gols_contra",
        "observação": "observacao",
    }).copy()
    for column in ["gols_pro", "gols_contra", "pontos"]:
        windows[column] = pd.to_numeric(windows[column], errors="raise").astype(int)
    windows["data"] = to_iso_date(windows["data"])
    windows["data_id"] = windows["data"].str.replace("-", "", regex=False).astype(int)
    windows["janela_id"] = windows["janela"].map({"Antes — 15 jogos": 1, "Depois — provisório": 3}).astype(int)
    windows["competicao_id"] = windows["competicao"].map(competition_map).astype(int)
    windows["adversario_id"] = windows["adversario"].map(opponent_map).astype(int)
    windows["saldo_gols"] = windows["gols_pro"] - windows["gols_contra"]
    windows["aproveitamento_jogo_pct"] = (windows["pontos"] / 3 * 100).round(2)

    dim_janela = pd.DataFrame([
        {"janela_id": 1, "janela": "Antes — 15 jogos", "ordem": 1, "status_amostra": "Fechada"},
        {"janela_id": 2, "janela": "Com Memphis — 79 jogos", "ordem": 2, "status_amostra": "Fechada"},
        {"janela_id": 3, "janela": "Depois — provisório", "ordem": 3, "status_amostra": "Provisória: 5/15"},
    ])

    events = raw_events.rename(columns={
        "competição": "competicao",
        "adversário": "adversario",
    }).copy()
    events["data"] = to_iso_date(events["data"])
    events["data_id"] = events["data"].str.replace("-", "", regex=False).astype(int)
    events["quantidade"] = pd.to_numeric(events["quantidade"], errors="raise").astype(int)
    events["tipo_evento_id"] = events["tipo"].map({"Gol": 1, "Assistência": 2}).astype(int)
    events = events.merge(
        games[["jogo_id", "temporada_id", "competicao_id", "adversario_id", "mando", "resultado"]],
        on="jogo_id",
        how="left",
        validate="many_to_one",
    )

    status = raw_status.rename(columns={
        "vínculo": "vinculo",
        "observação": "observacao",
        "status na data": "status_na_data",
        "impacto no modelo": "impacto_no_modelo",
    }).copy()
    # Eventos externos ao vínculo encerrado não integram o modelo analítico.
    status = status.loc[~status["evento_id"].eq("C09")].copy()
    cutoff_mask = status["evento_id"].eq("C10")
    status.loc[cutoff_mask, "impacto_no_modelo"] = "Preserva a data de corte da análise"
    status.loc[cutoff_mask, "fonte_id"] = "S12;S20"
    status.loc[cutoff_mask, "observacao"] = "Janela posterior com 5 jogos; amostra provisória"
    status["data"] = to_iso_date(status["data"])

    sources = raw_sources.rename(columns={"nível": "nivel", "URL": "url"}).copy()
    sources = sources.loc[~sources["fonte_id"].eq("S13")].copy()
    sources["data_corte"] = to_iso_date(sources["data_corte"])

    all_dates = sorted(set(games["data"]).union(set(windows["data"])).union(set(status["data"])))
    date_series = pd.to_datetime(pd.Series(all_dates))
    month_names = {
        1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
        5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
        9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
    }
    weekday_names = {
        1: "Segunda-feira", 2: "Terça-feira", 3: "Quarta-feira",
        4: "Quinta-feira", 5: "Sexta-feira", 6: "Sábado", 7: "Domingo",
    }
    weekday_numbers = date_series.dt.dayofweek + 1
    dim_data = pd.DataFrame({
        "data_id": date_series.dt.strftime("%Y%m%d").astype(int),
        "data": date_series.dt.strftime("%Y-%m-%d"),
        "ano": date_series.dt.year,
        "mes": date_series.dt.month,
        "nome_mes": date_series.dt.month.map(month_names),
        "trimestre": "T" + date_series.dt.quarter.astype(str),
        "dia_semana_num": weekday_numbers,
        "dia_semana": weekday_numbers.map(weekday_names),
    })

    # Resumos analíticos
    summary_rows = [summarize_games(games, "Geral", 1)]
    resumo_geral = pd.DataFrame(summary_rows)

    resumo_temporada = pd.DataFrame([
        summarize_games(group, str(key), idx)
        for idx, (key, group) in enumerate(games.groupby("temporada", sort=True), start=1)
    ]).rename(columns={"recorte": "temporada"})

    resumo_competicao = pd.DataFrame([
        summarize_games(games[games["competicao"].eq(name)], name, idx)
        for idx, name in enumerate(competition_order, start=1)
    ]).rename(columns={"recorte": "competicao"})

    resumo_mando = pd.DataFrame([
        summarize_games(games[games["mando"].eq(name)], name, idx)
        for idx, name in enumerate(["Casa", "Fora"], start=1)
    ]).rename(columns={"recorte": "mando"})

    context_filters = [
        ("Geral", games.index == games.index),
        ("Titular", games["titular"].eq(1)),
        ("Reserva", games["titular"].eq(0)),
        ("Clássicos", games["classico"].eq(1)),
        ("Mata-mata", games["mata_mata"].eq(1)),
    ]
    resumo_contexto = pd.DataFrame([
        summarize_games(games[mask], label, idx)
        for idx, (label, mask) in enumerate(context_filters, start=1)
    ]).rename(columns={"recorte": "contexto"})

    block_filters = [
        ("Primeiros 20 jogos", games.iloc[:20]),
        ("Jogos 21 a 59", games.iloc[20:59]),
        ("Últimos 20 jogos", games.iloc[59:]),
    ]
    resumo_blocos = pd.DataFrame([
        summarize_games(group, label, idx)
        for idx, (label, group) in enumerate(block_filters, start=1)
    ]).rename(columns={"recorte": "bloco"})

    before = windows[windows["janela"].eq("Antes — 15 jogos")]
    after = windows[windows["janela"].eq("Depois — provisório")]
    comparative = pd.DataFrame([
        summarize_window(before, "Antes — 15 jogos", 1, "Fechada"),
        summarize_window(games.rename(columns={"gols_memphis": "_g"}), "Com Memphis — 79 jogos", 2, "Fechada"),
        summarize_window(after, "Depois — provisório", 3, "Provisória: 5/15"),
    ])
    during_before_low, during_before_high = bootstrap_diff_ci(games["pontos"], before["pontos"], 501)
    after_before_low, after_before_high = bootstrap_diff_ci(after["pontos"], before["pontos"], 502)
    deltas = pd.DataFrame([
        {
            "comparacao": "Com Memphis vs. Antes",
            "delta_pontos_por_jogo": round(float(games["pontos"].mean() - before["pontos"].mean()), 4),
            "delta_ppg_ic95_inferior": during_before_low,
            "delta_ppg_ic95_superior": during_before_high,
            "leitura": "Descritivamente positivo; não isola causalidade.",
        },
        {
            "comparacao": "Depois vs. Antes",
            "delta_pontos_por_jogo": round(float(after["pontos"].mean() - before["pontos"].mean()), 4),
            "delta_ppg_ic95_inferior": after_before_low,
            "delta_ppg_ic95_superior": after_before_high,
            "leitura": "Amostra posterior insuficiente: 5 de 15 jogos.",
        },
    ])

    first20 = resumo_blocos.loc[resumo_blocos["bloco"].eq("Primeiros 20 jogos")].iloc[0]
    last20 = resumo_blocos.loc[resumo_blocos["bloco"].eq("Últimos 20 jogos")].iloc[0]
    home = resumo_mando.loc[resumo_mando["mando"].eq("Casa")].iloc[0]
    away = resumo_mando.loc[resumo_mando["mando"].eq("Fora")].iloc[0]
    knockouts = resumo_contexto.loc[resumo_contexto["contexto"].eq("Mata-mata")].iloc[0]
    classics = resumo_contexto.loc[resumo_contexto["contexto"].eq("Clássicos")].iloc[0]
    insights = pd.DataFrame([
        ["I01", "Produção total", "35 participações em 5.441 minutos: 0,579 G+A/90; contribuição em 31 dos 79 jogos."],
        ["I02", "Concentração inicial", f"G+A/90 caiu de {first20['participacoes_por_90']:.3f} nos primeiros 20 jogos para {last20['participacoes_por_90']:.3f} nos últimos 20."],
        ["I03", "Mando", f"Com Memphis, o time fez {home['pontos_por_jogo']:.2f} pontos/jogo em casa e {away['pontos_por_jogo']:.2f} fora."],
        ["I04", "Mata-mata", f"Em {int(knockouts['jogos'])} jogos marcados como mata-mata, houve {int(knockouts['participacoes_gol'])} G+A e {knockouts['pontos_por_jogo']:.2f} pontos/jogo."],
        ["I05", "Clássicos", f"Em {int(classics['jogos'])} clássicos, Memphis somou {int(classics['participacoes_gol'])} G+A e o time teve {classics['pontos_por_jogo']:.2f} pontos/jogo."],
        ["I06", "Janela anterior", f"O índice passou de {before['pontos'].mean():.2f} ponto/jogo nos 15 jogos anteriores para {games['pontos'].mean():.2f} nos 79 jogos com Memphis."],
        ["I07", "Janela posterior", f"O pós está em {after['pontos'].mean():.2f} ponto/jogo, mas contém apenas {len(after)} de 15 partidas e não é conclusivo."],
        ["I08", "Causalidade", "As diferenças são descritivas: adversários, competições, treinadores, elenco e mando também mudaram."],
    ], columns=["insight_id", "tema", "insight"])

    # Validação integral
    season_counts = games.groupby("temporada").size().to_dict()
    competition_counts = games.groupby("competicao").size().to_dict()
    result_counts = games.groupby("resultado").size().to_dict()
    forbidden_tokens = {"financeiro", "receita", "camisa", "imagem", "marketing", "valor_brl"}
    model_columns = {slug(column) for frame in [games, windows, events] for column in frame.columns}
    checks = [
        make_check("Q01", "Quantidade de jogos", 79, len(games), lambda: len(games) == 79),
        make_check("Q02", "IDs únicos", 79, games["jogo_id"].nunique(), lambda: games["jogo_id"].nunique() == 79),
        make_check("Q03", "Minutos", 5441, int(games["minutos"].sum()), lambda: int(games["minutos"].sum()) == 5441),
        make_check("Q04", "Gols", 20, int(games["gols_memphis"].sum()), lambda: int(games["gols_memphis"].sum()) == 20),
        make_check("Q05", "Assistências", 15, int(games["assistencias_memphis"].sum()), lambda: int(games["assistencias_memphis"].sum()) == 15),
        make_check("Q06", "Titularidades", 62, int(games["titular"].sum()), lambda: int(games["titular"].sum()) == 62),
        make_check("Q07", "Campanha V/E/D", "40/18/21", f"{result_counts.get('V', 0)}/{result_counts.get('E', 0)}/{result_counts.get('D', 0)}", lambda: result_counts == {"D": 21, "E": 18, "V": 40}),
        make_check("Q08", "Jogos por temporada", EXPECTED_SEASONS, season_counts, lambda: season_counts == EXPECTED_SEASONS),
        make_check("Q09", "Jogos por competição", EXPECTED_COMPETITIONS, competition_counts, lambda: competition_counts == EXPECTED_COMPETITIONS),
        make_check("Q10", "Eventos G+A", 35, int(events["quantidade"].sum()), lambda: int(events["quantidade"].sum()) == 35),
        make_check("Q11", "Janela anterior", 15, len(before), lambda: len(before) == 15),
        make_check("Q12", "Janela posterior", "5 e provisória", len(after), lambda: len(after) == 5, "alta"),
        make_check("Q13", "Escopo sem finanças/marketing", "Nenhum campo proibido", sorted(model_columns.intersection(forbidden_tokens)), lambda: not model_columns.intersection(forbidden_tokens)),
        make_check("Q14", "Chaves estrangeiras de eventos", "0 nulos", int(events[["temporada_id", "competicao_id", "adversario_id"]].isna().sum().sum()), lambda: events[["temporada_id", "competicao_id", "adversario_id"]].notna().all().all()),
        make_check("Q15", "Erros de resultado", "0", int((games["resultado"] != np.where(games["gols_pro"] > games["gols_contra"], "V", np.where(games["gols_pro"] == games["gols_contra"], "E", "D"))).sum()), lambda: (games["resultado"] == np.where(games["gols_pro"] > games["gols_contra"], "V", np.where(games["gols_pro"] == games["gols_contra"], "E", "D"))).all()),
    ]
    failed = [check for check in checks if not check.passed and check.severity == "critica"]

    # Exportações tabulares
    output_frames = {
        "dim_data": dim_data,
        "dim_temporada": dim_temporada,
        "dim_competicao": dim_competicao,
        "dim_adversario": dim_adversario,
        "dim_janela": dim_janela,
        "fato_jogos_memphis": games,
        "fato_janelas_corinthians": windows,
        "fato_eventos_ga": events,
        "dim_status_periodo": status,
        "dim_fonte": sources,
        "analise_resumo_geral": resumo_geral,
        "analise_temporada": resumo_temporada,
        "analise_competicao": resumo_competicao,
        "analise_mando": resumo_mando,
        "analise_contexto": resumo_contexto,
        "analise_blocos": resumo_blocos,
        "analise_janelas": comparative,
        "analise_deltas_janelas": deltas,
        "analise_insights": insights,
        "validacao_etapa3": pd.DataFrame([check.as_dict() for check in checks]),
    }
    for name, frame in output_frames.items():
        frame.to_csv(DATA_DIR / f"{name}.csv", index=False, encoding="utf-8-sig")

    validation_workbook = REPORT_DIR / "Etapa_3_Validacao_Analitica_Memphis_Corinthians.xlsx"
    workbook_sheets = {
        "00_Resumo": resumo_geral,
        "01_Jogos_79": games,
        "02_Temporadas": resumo_temporada,
        "03_Competicoes": resumo_competicao,
        "04_Contextos": resumo_contexto,
        "05_Janelas": comparative,
        "06_Deltas": deltas,
        "07_Insights": insights,
        "08_Validacao": output_frames["validacao_etapa3"],
    }
    with pd.ExcelWriter(validation_workbook, engine="openpyxl") as writer:
        for sheet_name, frame in workbook_sheets.items():
            frame.to_excel(writer, sheet_name=sheet_name, index=False)
        excel_book = writer.book
        for sheet in excel_book.worksheets:
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            sheet.sheet_view.showGridLines = False
            sheet.sheet_properties.tabColor = "000000"
            for cell in sheet[1]:
                cell.fill = PatternFill("solid", fgColor="000000")
                cell.font = Font(color="FFFFFF", bold=True)
                cell.alignment = Alignment(horizontal="center", vertical="center")
            for column_cells in sheet.columns:
                max_length = max(len(str(cell.value or "")) for cell in column_cells)
                column_letter = get_column_letter(column_cells[0].column)
                sheet.column_dimensions[column_letter].width = min(max(max_length + 2, 11), 48)
            for row in sheet.iter_rows(min_row=2):
                for cell in row:
                    cell.alignment = Alignment(vertical="top", wrap_text=True)

    database_path = DB_DIR / "memphis_corinthians_etapa3.sqlite"
    if database_path.exists():
        database_path.unlink()
    with sqlite3.connect(database_path) as connection:
        for name, frame in output_frames.items():
            frame.to_sql(name, connection, if_exists="replace", index=False)
        connection.executescript(
            """
            CREATE VIEW vw_memphis_resumo_geral AS
            SELECT * FROM analise_resumo_geral;
            CREATE VIEW vw_memphis_temporada AS
            SELECT * FROM analise_temporada ORDER BY ordem;
            CREATE VIEW vw_memphis_competicao AS
            SELECT * FROM analise_competicao ORDER BY ordem;
            CREATE VIEW vw_memphis_janelas AS
            SELECT * FROM analise_janelas ORDER BY ordem;
            CREATE VIEW vw_memphis_contexto AS
            SELECT * FROM analise_contexto ORDER BY ordem;
            """
        )

    validation_payload = {
        "status": "APROVADA COM RESSALVAS" if not failed else "REPROVADA",
        "falhas_criticas": len(failed),
        "ressalvas": [
            "Janela posterior contém 5 de 15 jogos.",
            "A comparação contemporânea completa sem Memphis não integra a versão restrita da Etapa 2.",
        ],
        "checks": [check.as_dict() for check in checks],
    }
    (REPORT_DIR / "validacao_etapa3.json").write_text(json.dumps(validation_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "projeto": "Memphis no Corinthians — Etapa 3",
        "escopo": "Exclusivamente partidas e desempenho esportivo",
        "data_corte": "2026-08-17",
        "entrada": input_path.name,
        "modelo": "Estrela",
        "tabelas": {name: int(len(frame)) for name, frame in output_frames.items()},
        "banco_validacao": database_path.name,
        "workbook_validacao": validation_workbook.name,
        "status_validacao": validation_payload["status"],
        "falhas_criticas": validation_payload["falhas_criticas"],
    }
    (PACKAGE_DIR / "manifesto_modelo.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    overall = resumo_geral.iloc[0]
    report = f"""# Etapa 3 — Modelagem e análise esportiva

Status: **{validation_payload['status']}**  
Data de corte: **2026-08-17**  
Escopo: **somente partidas e desempenho esportivo**

## Base tratada

- {int(overall['jogos'])} jogos, {int(overall['titularidades'])} titularidades e {int(overall['minutos']):,} minutos.
- {int(overall['gols_memphis'])} gols, {int(overall['assistencias_memphis'])} assistências e {int(overall['participacoes_gol'])} participações.
- {overall['participacoes_por_90']:.3f} G+A por 90 minutos.
- Campanha com Memphis: {int(overall['vitorias'])}V, {int(overall['empates'])}E e {int(overall['derrotas'])}D; {overall['pontos_por_jogo']:.3f} pontos/jogo.
- Gols do Corinthians nos jogos: {int(overall['gols_pro'])} pró e {int(overall['gols_contra'])} contra.

## Leitura antes–durante–depois

- Antes: {before['pontos'].mean():.2f} ponto/jogo em 15 partidas.
- Com Memphis: {games['pontos'].mean():.2f} pontos/jogo em 79 partidas.
- Depois: {after['pontos'].mean():.2f} ponto/jogo em 5 partidas — **amostra provisória**.
- Delta com Memphis vs. antes: {games['pontos'].mean() - before['pontos'].mean():+.2f} ponto/jogo.

## Alertas metodológicos

- A comparação é descritiva e não prova causalidade individual.
- O pós ainda não atingiu 15 partidas.
- Custos, camisas, imagem e marketing não fazem parte do modelo.

## Entregáveis

- CSVs tratados em `dados/`.
- Banco local de validação em `database/`.
- Workbook de revisão em `relatorios/Etapa_3_Validacao_Analitica_Memphis_Corinthians.xlsx`.
- Scripts SQL Server em `sql/`.
- Medidas sugeridas para Power BI em `powerbi/`.
- Testes e manifesto em `relatorios/` e `manifesto_modelo.json`.
"""
    (REPORT_DIR / "relatorio_etapa3.md").write_text(report, encoding="utf-8")

    if failed:
        raise SystemExit(f"Etapa 3 reprovada: {len(failed)} falha(s) crítica(s).")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    args = parser.parse_args()
    main(args.input.resolve())
