import logging
import json
from pathlib import Path
from datetime import datetime
from uuid import uuid4

from services.llm_client import GeminiClient, GroqClient
from services.logger import setup_logger

from agents.b2b_sales import B2BSalesAgent
from agents.business_analyst import BusinessAnalystAgent
from agents.data_analyst import DataAnalystAgent
from agents.data_scientist import DataScientistAgent
from agents.cfo import CFOAgent
from agents.risk_manager import RiskManagerAgent
from agents.ceo import CEOAgent


ROOT = Path(__file__).resolve().parent


class ScoutMindCompany:

    def __init__(self):

        setup_logger()

        self.logger = logging.getLogger("ScoutMindCompany")

        gemini = GeminiClient()
        groq = GroqClient()

        self.__agents = {
            "b2b_sales": B2BSalesAgent(gemini),
            "business_analyst": BusinessAnalystAgent(gemini),
            "data_analyst": DataAnalystAgent(groq),
            "data_scientist": DataScientistAgent(groq),
            "cfo": CFOAgent(groq),
            "risk_manager": RiskManagerAgent(groq),
            "ceo": CEOAgent(gemini)
        }

    def run(self, client_request, on_progress=None):

        if not isinstance(client_request, str):
            raise ValueError("Request must be text.")

        if not client_request.strip():
            raise ValueError("Client request cannot be empty.")

        run_id = (
            datetime.now().strftime("%Y%m%d_%H%M%S")
            + "_" + uuid4().hex[:8]
        )

        reports = {}

        def progress(step, message):

            self.logger.info(
                f"[{run_id}] {message}"
            )

            if on_progress is not None:
                on_progress(step, message)

        progress(0, "ScoutMind operation started.")

        # 1. B2B Sales
        progress(1, "B2B Sales is processing the request.")

        reports["b2b_sales"] = (
            self.__agents["b2b_sales"].act(
                client_request
            )
        )

        # 2. Business Analyst
        progress(2, "Business Analyst is extracting criteria.")

        criteria = self.__agents["business_analyst"].act({
            "original_request": client_request,
            "sales_report": reports["b2b_sales"]
        })

        reports["business_analyst"] = criteria

        # 3. Data Analyst
        progress(3, "Data Analyst is searching players.")

        result = self.__agents["data_analyst"].act(
            criteria
        )

        candidates = result["candidates"]
        reports["data_analyst"] = result["report"]

        if candidates.empty:

            output = {
                "run_id": run_id,
                "status": "no_candidates",
                "criteria": criteria,
                "candidates": candidates,
                "reports": reports,
                "report": "No matching players found."
            }

            self.save_results(output)

            progress(7, "No matching players found.")

            return output

        # 4-6. Specialist departments
        departments = [
            ("data_scientist", 4),
            ("cfo", 5),
            ("risk_manager", 6)
        ]

        for department, step in departments:

            progress(
                step,
                f"{department} is evaluating candidates."
            )

            result = self.__agents[department].act({
                "criteria": criteria,
                "candidates": candidates
            })

            candidates = result["candidates"]
            reports[department] = result["report"]

        # 7. CEO
        progress(7, "CEO is preparing the final report.")

        final_result = self.__agents["ceo"].act({
            "original_request": client_request,
            "criteria": criteria,
            "candidates": candidates,
            "reports": reports
        })

        reports["ceo"] = final_result["report"]

        status = (
            "success"
            if not final_result["candidates"].empty
            else "no_ranked_candidates"
        )

        output = {
            "run_id": run_id,
            "status": status,
            "criteria": criteria,
            "candidates": final_result["candidates"],
            "reports": reports,
            "report": final_result["report"]
        }

        output["pdf_reports"] = []

        if status == "success":

            progress(8, "CEO is assigning reporting tasks.")

            reporting_plan = self.__agents["ceo"].plan_reports(
                client_request,
                output["candidates"]
            )

            output["reporting_plan"] = reporting_plan

            progress(9, "Data Analyst is generating PDF reports.")

            output["pdf_reports"] = (
                self.__agents["data_analyst"].create_player_reports(
                    candidates=output["candidates"],
                    criteria=criteria,
                    report_count=reporting_plan["report_count"],
                    output_folder=ROOT / "reports" / run_id
                )
            )

        self.save_results(output)

        progress(10, "ScoutMind operation completed.")

        return output

    def save_results(self, result):

        folder = ROOT / "reports" / result["run_id"]

        folder.mkdir(
            parents=True,
            exist_ok=True
        )

        (folder / "executive_report.txt").write_text(
            result["report"],
            encoding="utf-8"
        )

        result["candidates"].to_csv(
            folder / "final_shortlist.csv",
            index=False,
            encoding="utf-8-sig"
        )

        (folder / "criteria.json").write_text(
            json.dumps(
                result["criteria"],
                indent=4,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        (folder / "department_reports.json").write_text(
            json.dumps(
                result["reports"],
                indent=4,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        self.logger.info(
            f"Results saved to {folder}"
        )
