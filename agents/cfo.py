import json
from pathlib import Path

from agents.base_agent import Agent
from services.advanced_rating import AdvancedRating
from services.budget_guard import BudgetGuard
from config import GROQ_MODEL


ROOT = Path(__file__).resolve().parents[1]


class CFOAgent(Agent):

    def __init__(self, client):

        super().__init__(
            name="CFO Agent",
            role="Chief Financial Officer",
            model=GROQ_MODEL,
            prompt_path=ROOT / "prompts/cfo.txt",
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

        budget = criteria["budget"]

        guard = BudgetGuard(budget)

        if budget is not None:

            candidates = (
                self.advanced.calculate_financial(
                    candidates,
                    budget
                )
            )

        else:

            candidates["SFS"] = float("nan")

        candidates["within_budget"] = (
            candidates["market_value_in_eur"]
            .apply(guard.is_affordable)
        )

        candidates["estimated_remaining_budget"] = (
            candidates["market_value_in_eur"]
            .apply(guard.remaining_budget)
        )

        self.logger.info(
            f"Financial assessment completed. "
            f"Client budget: {budget} EUR."
        )

        report_columns = [
            "player",
            "team",
            "age",
            "market_value_in_eur",
            "valuation_date",
            "SFS",
            "within_budget",
            "estimated_remaining_budget"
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
            "budget_eur": budget,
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
