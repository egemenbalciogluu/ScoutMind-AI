import json
from pathlib import Path

from agents.base_agent import Agent
from services.scouting_service import ScoutingService
from services.player_rating import PlayerRating
from services.advanced_rating import AdvancedRating
from config import GROQ_MODEL


ROOT = Path(__file__).resolve().parents[1]


class DataScientistAgent(Agent):

    def __init__(self, client):

        super().__init__(
            name="Data Scientist Agent",
            role="Player Development Analyst",
            model=GROQ_MODEL,
            prompt_path=ROOT / "prompts/data_scientist.txt",
            client=client
        )

        self.scouting = ScoutingService()
        self.rating = PlayerRating()
        self.advanced = AdvancedRating()

    def act(self, task):

        criteria = task["criteria"]
        candidates = task["candidates"].copy()

        if candidates.empty:
            return {
                "candidates": candidates,
                "report": "No candidates available."
            }

        previous_seasons = {
            "2025/26": "2024/25",
            "2024/25": None
        }

        previous_season = previous_seasons[
            criteria["season"]
        ]

        if previous_season is not None:

            previous_players = self.scouting.load_players(
                season=previous_season,
                position=criteria["position"],
                min_minutes=criteria["min_minutes"]
            )

            if not previous_players.empty:

                previous_rated = (
                    self.rating.calculate_performance(
                        previous_players,
                        criteria["position"]
                    )
                )

                candidates = self.advanced.calculate_growth(
                    candidates,
                    previous_rated
                )

            else:

                candidates["SGS"] = float("nan")
                candidates["previous_SPS"] = float("nan")
                candidates["previous_minutes"] = float("nan")

        else:

            candidates["SGS"] = float("nan")
            candidates["previous_SPS"] = float("nan")
            candidates["previous_minutes"] = float("nan")

        candidates["has_growth_data"] = (
            candidates["SGS"].notna()
        )

        self.logger.info(
            f"Development data available for "
            f"{candidates['has_growth_data'].sum()} "
            f"of {len(candidates)} candidates."
        )

        report_columns = [
            "player",
            "team",
            "age",
            "SPS",
            "previous_SPS",
            "playing_time_min",
            "previous_minutes",
            "SGS",
            "has_growth_data"
        ]

        selected = candidates.head(
            criteria["limit"]
        )

        report_data = json.loads(
            selected[report_columns].to_json(
                orient="records"
            )
        )

        payload = {
            "criteria": criteria,
            "previous_season": previous_season,
            "total_candidates": len(candidates),
            "players": report_data
        }

        report = self.respond(
            json.dumps(
                payload,
                ensure_ascii=False
            )
        )

        return {
            "candidates": candidates,
            "report": report
        }
