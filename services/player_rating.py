import pandas as pd


class PlayerRating:

    POSITION_WEIGHTS = {
        "FW": {
            "np_xg_p90": 25,
            "goals_p90": 20,
            "xa_p90": 15,
            "dribbles_p90": 10,
            "key_passes_p90": 10,
            "ss_aerialDuelsWonPercentage": 10,
            "press_recovery_p90": 10
        },

        "MF": {
            "key_passes_p90": 25,
            "ss_accuratePassesPercentage": 20,
            "xa_p90": 15,
            "recoveries_p90": 15,
            "dribbles_p90": 10,
            "tackles_won_p90": 10,
            "np_xg_p90": 5
        },

        "DF": {
            "tackles_won_p90": 25,
            "interceptions_p90": 20,
            "ss_aerialDuelsWonPercentage": 20,
            "ss_totalDuelsWonPercentage": 15,
            "clearances_p90": 10,
            "ss_accuratePassesPercentage": 10
        },

        "GK": {
            "save_percentage": 40,
            "goals_conceded_p90": 25,
            "clean_sheet_rate": 15,
            "ss_accurateLongBallsPercentage": 10,
            "successful_runs_rate": 10
        }
    }

    LOWER_IS_BETTER = {
        "goals_conceded_p90"
    }

    def prepare_metrics(self, players):

        df = players.copy()

        minutes = df["playing_time_min"].replace(0, float("nan"))
        ss_minutes = df["ss_minutesPlayed"].replace(0, float("nan"))

        df["goals_p90"] = df["fb_gls"] * 90 / minutes

        df["dribbles_p90"] = (
            df["ss_successfulDribbles"] * 90 / ss_minutes
        )

        df["press_recovery_p90"] = (
            df["ss_possessionWonAttThird"] * 90 / ss_minutes
        )

        df["recoveries_p90"] = (
            df["ss_ballRecovery"] * 90 / ss_minutes
        )

        df["clearances_p90"] = (
            df["ss_clearances"] * 90 / ss_minutes
        )

        total_shots = (
            df["ss_saves"] + df["ss_goalsConceded"]
        ).replace(0, float("nan"))

        df["save_percentage"] = (
            df["ss_saves"] / total_shots * 100
        )

        df["goals_conceded_p90"] = (
            df["ss_goalsConceded"] * 90 / ss_minutes
        )

        df["clean_sheet_rate"] = (
            df["ss_cleanSheet"] /
            df["ss_appearances"].replace(0, float("nan"))
        ) * 100

        df["successful_runs_rate"] = (
            df["ss_successfulRunsOut"] /
            df["ss_runsOut"].replace(0, float("nan"))
        ) * 100

        return df

    def calculate_performance(self, players, position):

        position = position.upper()

        if position not in self.POSITION_WEIGHTS:
            raise ValueError("Geçersiz pozisyon.")

        df = self.prepare_metrics(players)

        weights = self.POSITION_WEIGHTS[position]

        weighted_score = pd.Series(0.0, index=df.index)
        available_weight = pd.Series(0.0, index=df.index)

        for metric, weight in weights.items():

            if metric not in df.columns:
                continue

            ascending = metric not in self.LOWER_IS_BETTER

            percentile = df[metric].rank(
                pct=True,
                ascending=ascending
            ) * 100

            df[f"pct_{metric}"] = percentile

            weighted_score += percentile.fillna(0) * weight
            available_weight += percentile.notna() * weight

        df["SPS"] = (
            weighted_score /
            available_weight.replace(0, float("nan"))
        ).round(2)

        df["data_coverage"] = available_weight

        # En az %70 ağırlığa karşılık gelen veri bulunmalı
        df = df[df["data_coverage"] >= 70].copy()

        return df.sort_values(
            "SPS",
            ascending=False
        )
