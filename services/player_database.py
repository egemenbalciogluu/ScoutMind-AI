import sqlite3
import pandas as pd
from pathlib import Path


class PlayerDatabase:

    POSITION_METRICS = {
        "FW": "np_xg_p90",
        "MF": "key_passes_p90",
        "DF": "tackles_won_p90",
        "GK": "(ss_saves * 90.0 / NULLIF(ss_minutesPlayed, 0))"
    }

    def __init__(self, db_path):
        self.__db_path = Path(db_path)

        if not self.__db_path.is_file():
            raise FileNotFoundError(
                "Veri tabanı bulunamadı."
            )

    def search_players(
        self,
        position="FW",
        max_age=23,
        min_minutes=900,
        season="2025/26",
        limit=15
    ):

        position = position.upper()

        if position not in self.POSITION_METRICS:
            raise ValueError("Geçersiz pozisyon.")

        if not 1 <= limit <= 100:
            raise ValueError("Limit 1-100 arasında olmalı.")

        metric = self.POSITION_METRICS[position]

        query = f"""
            SELECT
                player,
                team,
                league,
                age,
                pos,
                playing_time_min,
                fb_gls,
                fb_ast,
                {metric} AS ranking_metric

            FROM player_seasons

            WHERE season_label = ?
              AND age <= ?
              AND pos LIKE ?
              AND playing_time_min >= ?
              AND {metric} IS NOT NULL

            ORDER BY ranking_metric DESC

            LIMIT ?
        """

        params = (
            season,
            max_age,
            f"%{position}%",
            min_minutes,
            limit
        )

        with sqlite3.connect(self.__db_path) as conn:
            return pd.read_sql_query(
                query,
                conn,
                params=params
            )
