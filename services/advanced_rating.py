import pandas as pd


class AdvancedRating:

    TACTICAL_METRICS = {
        "high_press": [
            "press_recovery_p90",
            "tackles_won_p90",
            "recoveries_p90"
        ],
        "possession": [
            "ss_accuratePassesPercentage",
            "key_passes_p90",
            "dribbles_p90"
        ],
        "counter_attack": [
            "ss_topSpeed",
            "dribbles_p90",
            "np_xg_p90"
        ],
        "direct_play": [
            "ss_aerialDuelsWonPercentage",
            "ss_totalDuelsWonPercentage",
            "goals_p90"
        ]
    }

    def calculate_growth(self, current, previous):

        history = previous[[
            "player", "born", "SPS",
            "playing_time_min"
        ]].copy()

        history = history.rename(columns={
            "SPS": "previous_SPS",
            "playing_time_min": "previous_minutes"
        })

        df = current.merge(
            history,
            on=["player", "born"],
            how="left",
            validate="one_to_one"
        )

        age_score = (
            (30 - df["age"]) / 12 * 100
        ).clip(0, 100)

        performance_growth = (
            50 + (
                df["SPS"] - df["previous_SPS"]
            ) * 2
        ).clip(0, 100)

        minutes_growth = (
            50 + (
                df["playing_time_min"] -
                df["previous_minutes"]
            ) / 36
        ).clip(0, 100)

        df["SGS"] = (
            age_score * 0.30 +
            performance_growth * 0.50 +
            minutes_growth * 0.20
        ).round(2)

        return df

    def calculate_tactical(self, players, style):

        df = players.copy()

        if style == "balanced":
            df["STS"] = df["SPS"]
            return df

        if style not in self.TACTICAL_METRICS:
            raise ValueError("Gecersiz oyun tarzi.")

        metrics = self.TACTICAL_METRICS[style]

        scores = pd.DataFrame(index=df.index)

        for metric in metrics:

            if metric in df.columns:
                scores[metric] = (
                    df[metric].rank(pct=True) * 100
                )

        df["STS"] = scores.mean(axis=1).round(2)

        df["STS"] = df["STS"].where(
            scores.count(axis=1) >= 2
        )

        return df

    def calculate_financial(self, players, budget):

        if budget <= 0:
            raise ValueError("Butce pozitif olmali.")

        df = players.copy()

        value = df["market_value_in_eur"]

        df["SFS"] = (
            100 - (value / budget) * 50
        ).clip(0, 100).round(2)

        df["SFS"] = df["SFS"].where(
            value.notna() & (value > 0)
        )

        df["within_budget"] = (
            (value > 0) & (value <= budget)
        )

        return df

    def calculate_risk(self, players):

        df = players.copy()

        minutes = df["playing_time_min"].replace(
            0, float("nan")
        )

        yellow_cards_p90 = (
            df["fb_crdy"] * 90 / minutes
        )

        red_cards_p90 = (
            df["fb_crdr"] * 90 / minutes
        )

        playing_score = (
            minutes / 2500 * 100
        ).clip(0, 100)

        discipline_score = (
            100 -
            yellow_cards_p90 * 40 -
            red_cards_p90 * 150
        ).clip(0, 100)

        df["SRS"] = (
            playing_score * 0.40 +
            discipline_score * 0.40 +
            df["data_coverage"] * 0.20
        ).round(2)

        return df


    def calculate_final(self, players):

        df = players.copy()

        weights = pd.Series({
            "SPS": 35,
            "SGS": 15,
            "STS": 25,
            "SFS": 15,
            "SRS": 10
        })

        scores = df[weights.index]

        weighted_sum = (
            scores.mul(weights).sum(axis=1)
        )

        available_weight = (
            scores.notna().mul(weights).sum(axis=1)
        )

        df["SMI_coverage"] = available_weight

        df["SMI"] = (
            weighted_sum /
            available_weight.replace(0, float("nan"))
        ).round(2)

        df["SMI"] = df["SMI"].where(
            (df["SMI_coverage"] >= 75) &
            df["SPS"].notna() &
            df["SFS"].notna()
        )

        return df.sort_values(
            "SMI", ascending=False
        )
