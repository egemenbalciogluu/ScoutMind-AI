from pathlib import Path
from agents.base_agent import Agent
from config import GEMINI_MODEL


ROOT = Path(__file__).resolve().parents[1]


class B2BSalesAgent(Agent):

    def __init__(self, client):

        super().__init__(
            name="B2B Sales Agent",
            role="Corporate Sales Representative",
            model=GEMINI_MODEL,
            prompt_path=ROOT / "prompts/b2b_sales.txt",
            client=client
        )

    def act(self, task):

        message = (
            "Process the following client request "
            "and prepare a professional handover:\n\n"
            + task
        )

        return self.respond(message)
