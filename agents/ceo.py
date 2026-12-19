import json
from pathlib import Path

from agents.base_agent import Agent
from services.advanced_rating import AdvancedRating
from config import GEMINI_MODEL


ROOT = Path(__file__).resolve().parents[1]


class CEOAgent(Agent):

    def __init__(self, client):

        super().__init__(
            name="CEO Agent",
            role="Chief Executive Officer",
            model=GEMINI_MODEL,
            prompt_path=ROOT / "prompts/ceo.txt",
            client=client
        )

        self.advanced = AdvancedRating()

    def act(self, task):

        criteria = task["criteria"]
        candidates = task["candidates"].copy()

        if candidates.empty:

            return {
                "candidates": candidates,
                "report": "No suitable candidates found."
            }

        if criteria["budget"] is not None:

            candidates = candidates[
                candidates["within_budget"] == True
            ].copy()

            candidates = self.advanced.calculate_final(
                candidates
            )

        else:

            weights = {
                "SPS": 35,
                "SGS": 15,
                "STS": 25,
                "SRS": 10
            }

            import pandas as pd

            weights = pd.Series(weights)

            scores = candidates[weights.index]

            available_weight = (
                scores.notna()
                .mul(weights)
                .sum(axis=1)
            )

            candidates["SMI_coverage"] = (
                available_weight / 85 * 100
            ).round(2)

            candidates["SMI"] = (
                scores.mul(weights).sum(axis=1)
                / available_weight.replace(
                    0, float("nan")
                )
            ).round(2)

            candidates["SMI"] = candidates["SMI"].where(
                (candidates["SMI_coverage"] >= 75) &
                candidates["SPS"].notna()
            )

        candidates = candidates[
            candidates["SMI"].notna()
        ].copy()

        candidates = candidates.sort_values(
            "SMI",
            ascending=False
        ).reset_index(drop=True)

        if candidates.empty:

            return {
                "candidates": candidates,
                "report": "Insufficient data for final ranking."
            }

        candidates["rank"] = (
            candidates.index + 1
        )

        shortlist = candidates.head(
            criteria["limit"]
        ).copy()

        report_columns = [
            "rank",
            "player",
            "team",
            "league",
            "age",
            "sub_position",
            "playing_time_min",
            "fb_gls",
            "fb_ast",
            "market_value_in_eur",
            "valuation_date",
            "SPS",
            "SGS",
            "STS",
            "SFS",
            "SRS",
            "SMI",
            "SMI_coverage",
            "risk_level"
        ]

        report_data = json.loads(
            shortlist[report_columns].to_json(
                orient="records"
            )
        )

        payload = {
            "original_request": task["original_request"],
            "criteria": criteria,
            "department_reports": task["reports"],
            "total_candidates": len(candidates),
            "final_shortlist": report_data
        }

        self.logger.info(
            f"Final ranking completed for "
            f"{len(candidates)} candidates."
        )

        report = self.respond(
            json.dumps(
                payload,
                ensure_ascii=False
            )
        )

        return {
            "candidates": shortlist,
            "report": report
        }


    def plan_reports(self, client_request, candidates):

        if candidates.empty:
            return {"report_count": 0}

        planner_prompt = (
            ROOT / "prompts/report_planner.txt"
        ).read_text(encoding="utf-8")

        payload = {
            "original_request": client_request,
            "available_candidates": len(candidates)
        }

        message = (
            planner_prompt + "\n\n" +
            json.dumps(payload, ensure_ascii=False)
        )

        response = self.respond(message).strip()

        if response.startswith("```"):
            response = response.split("\n", 1)[1]
            response = response.rsplit("```", 1)[0]

        try:

            plan = json.loads(response)

            count = plan["report_count"]

            if type(count) is not int:
                raise ValueError("Invalid report count.")

        except (ValueError, KeyError, TypeError):

            self.logger.warning(
                "Invalid reporting plan. Using default."
            )

            count = 3

        count = max(
            0, min(count, len(candidates), 10)
        )

        self.logger.info(
            f"CEO assigned {count} PDF reports "
            f"to the Data Analyst."
        )

        return {"report_count": count}
