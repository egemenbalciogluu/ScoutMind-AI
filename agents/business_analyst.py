import json
from pathlib import Path
from agents.base_agent import Agent
from config import GEMINI_MODEL


ROOT = Path(__file__).resolve().parents[1]


class BusinessAnalystAgent(Agent):

    def __init__(self, client):

        super().__init__(
            name="Business Analyst Agent",
            role="Business Requirements Analyst",
            model=GEMINI_MODEL,
            prompt_path=ROOT / "prompts/business_analyst.txt",
            client=client
        )

    def act(self, task):

        message = json.dumps(
            task,
            ensure_ascii=False
        )

        response = self.respond(message)

        response = response.strip()

        if response.startswith("```"):
            response = response.split("\n", 1)[1]
            response = response.rsplit("```", 1)[0]

        try:
            criteria = json.loads(response)

        except json.JSONDecodeError:
            raise ValueError(
                "Business Analyst returned invalid JSON."
            )

        self.validate_criteria(criteria)

        return criteria

    def validate_criteria(self, criteria):

        required_fields = [
            "position",
            "sub_position",
            "max_age",
            "budget",
            "min_minutes",
            "season",
            "tactical_style",
            "limit"
        ]

        if not isinstance(criteria, dict):
            raise ValueError("Invalid criteria format.")

        for field in required_fields:

            if field not in criteria:
                raise ValueError(
                    f"Missing field: {field}"
                )

        if criteria["position"] not in [
            "FW", "MF", "DF", "GK"
        ]:
            raise ValueError("Invalid position.")

        if criteria["season"] not in [
            "2024/25", "2025/26"
        ]:
            raise ValueError("Invalid season.")

        if criteria["tactical_style"] not in [
            "high_press",
            "possession",
            "counter_attack",
            "direct_play",
            "balanced"
        ]:
            raise ValueError("Invalid tactical style.")

        budget = criteria["budget"]

        if budget is not None:

            if type(budget) not in [int, float]:
                raise ValueError("Invalid budget type.")

            if budget <= 0:
                raise ValueError("Invalid budget.")

        age = criteria["max_age"]

        if age is not None:
            if type(age) is not int or not 15 <= age <= 50:
                raise ValueError("Invalid maximum age.")

        minutes = criteria["min_minutes"]

        if type(minutes) is not int or minutes < 0:
            raise ValueError("Invalid playing time.")

        limit = criteria["limit"]

        if type(limit) is not int or not 1 <= limit <= 30:
            raise ValueError("Invalid candidate limit.")
