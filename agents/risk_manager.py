import json
from pathlib import Path

from agents.base_agent import Agent
from services.advanced_rating import AdvancedRating
from config import GROQ_MODEL


ROOT = Path(__file__).resolve().parents[1]


class RiskManagerAgent(Agent):

    def __init__(self, client):

        super().__init__(
            name="Risk Manager Agent",
            role="Recruitment Risk Specialist",
            model=GROQ_MODEL,
            prompt_path=ROOT / "prompts/risk_manager.txt",
            client=client
        )

        self.advanced = AdvancedRating()

    def act(self, task):

        criteria = task["criteria"]
        candidates = task["candidates"].copy()

        if candidates.empty:

            return {
                "candidates": candidates,
                "report": "No candidates available."
            }

        candidates = self.advanced.calculate_risk(
            candidates
        )

        minutes = candidates[
            "playing_time_min"
        ].replace(0, float("nan"))

        candidates["yellow_cards_p90"] = (
            candidates["fb_crdy"] * 90 / minutes
        ).round(3)

        candidates["red_cards_p90"] = (
            candidates["fb_crdr"] * 90 / minutes
        ).round(3)

        def classify_risk(score):

            if score != score:
                return "Unknown"

            if score >= 80:
                return "Favorable"

            if score >= 60:
                return "Moderate"

            return "Elevated"

        candidates["risk_level"] = (
            candidates["SRS"].apply(classify_risk)
        )

        self.logger.info(
            f"Risk assessment completed for "
            f"{len(candidates)} candidates."
        )

        report_columns = [
            "player",
            "team",
            "age",
            "playing_time_min",
            "fb_crdy",
            "fb_crdr",
            "yellow_cards_p90",
            "red_cards_p90",
            "data_coverage",
            "has_growth_data",
            "SRS",
            "risk_level"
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
            "total_candidates": len(candidates),
            "players": report_data,
            "injury_history_available": False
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
