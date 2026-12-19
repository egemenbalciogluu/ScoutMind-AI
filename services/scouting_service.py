import sqlite3
import pandas as pd
from pathlib import Path

from services.player_rating import PlayerRating
from services.advanced_rating import AdvancedRating


ROOT = Path(__file__).resolve().parents[1]


class ScoutingService:

    def __init__(self, db_path=None):

        self.__db_path = Path(
            db_path or ROOT / "data/scoutmind.db"
        )

        self.rating = PlayerRating()
        self.advanced = AdvancedRating()

    def load_players(
        self,
        season,
        position,
        min_minutes=900
    ):

        query = """
            SELECT *
            FROM player_seasons

            WHERE season_label = ?
              AND pos LIKE ?
              AND playing_time_min >= ?

            ORDER BY playing_time_min DESC
        """

        with sqlite3.connect(self.__db_path) as conn:

            players = pd.read_sql_query(
                query,
                conn,
                params=(
                    season,
                    f"%{position}%",
                    min_minutes
                )
            )

        return players.drop_duplicates(
            subset=["player", "born", "season_label"]
        )

    def load_financial_data(self, season):

        cutoff_dates = {
            "2024/25": "2025-06-30",
            "2025/26": "2026-06-30"
        }

        query = """
            WITH ranked_values AS (
                SELECT
                    player_id,
                    market_value_in_eur,
                    date,

                    ROW_NUMBER() OVER (
                        PARTITION BY player_id
                        ORDER BY date DESC
                    ) AS rn

                FROM market_values
                WHERE date <= ?
            )

            SELECT
                p.player,
                p.born,
                p.player_id,
                p.sub_position,
                p.height_in_cm,
                p.foot,
                p.image_url,
                p.url,

                v.market_value_in_eur,
                v.date AS valuation_date

            FROM player_profiles AS p

            LEFT JOIN ranked_values AS v
                ON p.player_id = v.player_id
                AND v.rn = 1
        """

        with sqlite3.connect(self.__db_path) as conn:

            return pd.read_sql_query(
                query,
                conn,
                params=(cutoff_dates[season],)
            )

    def search(self, criteria):

        position = criteria["position"]
        season = criteria["season"]

        players = self.load_players(
            season=season,
            position=position,
            min_minutes=criteria["min_minutes"]
        )

        if players.empty:
            return players

        players = self.rating.calculate_performance(
            players,
            position
        )

        players = self.advanced.calculate_tactical(
            players,
            criteria["tactical_style"]
        )

        financial = self.load_financial_data(season)

        players = players.merge(
            financial,
            on=["player", "born"],
            how="left",
            validate="many_to_one"
        )

        if criteria["max_age"] is not None:

            players = players[
                players["age"] <= criteria["max_age"]
            ]

        if criteria["sub_position"] is not None:

            players = players[
                players["sub_position"] ==
                criteria["sub_position"]
            ]

        if criteria["budget"] is not None:

            players = players[
                (players["market_value_in_eur"] > 0) &
                (
                    players["market_value_in_eur"]
                    <= criteria["budget"]
                )
            ]

        players = players.copy()

        players["preliminary_score"] = (
            players["SPS"] * 0.60 +
            players["STS"] * 0.40
        ).round(2)

        return players.sort_values(
            "preliminary_score",
            ascending=False
        )
