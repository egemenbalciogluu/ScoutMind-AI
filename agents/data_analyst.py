import json
from pathlib import Path

from agents.base_agent import Agent
from services.scouting_service import ScoutingService
from config import GROQ_MODEL


ROOT = Path(__file__).resolve().parents[1]


class DataAnalystAgent(Agent):

    def __init__(self, client):

        super().__init__(
            name="Data Analyst Agent",
            role="Football Performance Analyst",
            model=GROQ_MODEL,
            prompt_path=ROOT / "prompts/data_analyst.txt",
            client=client
        )

        self.scouting = ScoutingService()

    def act(self, task):

        criteria = task

        self.logger.info(
            "Searching the ScoutMind database."
        )

        candidates = self.scouting.search(criteria)

        if candidates.empty:

            return {
                "candidates": candidates,
                "report": "No matching players found."
            }

        self.logger.info(
            f"{len(candidates)} candidates found."
        )

        report_columns = [
            "player",
            "team",
            "league",
            "age",
            "pos",
            "sub_position",
            "playing_time_min",
            "fb_gls",
            "fb_ast",
            "SPS",
            "STS",
            "data_coverage",
            "market_value_in_eur",
            "valuation_date",
            "preliminary_score"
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
            "recruitment_criteria": criteria,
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


    def create_player_reports(
        self,
        candidates,
        criteria,
        report_count,
        output_folder
    ):

        from services.report_generator import ReportGenerator

        if candidates.empty or report_count <= 0:
            return []

        selected = candidates.head(report_count).copy()

        report_columns = [
            "rank",
            "player",
            "team",
            "age",
            "playing_time_min",
            "fb_gls",
            "fb_ast",
            "SPS",
            "SGS",
            "STS",
            "SFS",
            "SRS",
            "SMI",
            "SMI_coverage",
            "market_value_in_eur",
            "np_xg_p90",
            "xa_p90"
        ]

        player_data = json.loads(
            selected[report_columns].to_json(
                orient="records"
            )
        )

        prompt = (
            ROOT / "prompts/player_reporting.txt"
        ).read_text(encoding="utf-8")

        payload = {
            "criteria": criteria,
            "players": player_data
        }

        response = self.respond(
            prompt + "\n\n" +
            json.dumps(payload, ensure_ascii=False)
        ).strip()

        if response.startswith("```"):
            response = response.split("\n", 1)[1]
            response = response.rsplit("```", 1)[0]

        notes = {}

        try:

            parsed = json.loads(response)

            if not isinstance(parsed, list):
                raise ValueError("Invalid report notes.")

            for item in parsed:

                if isinstance(item, dict):

                    rank = item.get("rank")

                    if type(rank) is int:
                        notes[rank] = item

        except (ValueError, TypeError):

            self.logger.warning(
                "Invalid reporting notes. "
                "Using standard report content."
            )

        generator = ReportGenerator()

        output_folder = Path(output_folder)

        output_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        generated_files = []

        for _, player in selected.iterrows():

            player = player.copy()

            rank = int(player["rank"])

            player_notes = notes.get(rank, {})

            for key in [
                "strength",
                "tactical_fit",
                "limitation"
            ]:

                value = player_notes.get(key, "")

                player["report_" + key] = (
                    value if isinstance(value, str)
                    else ""
                )

            output_path = (
                output_folder /
                f"player_{rank:02d}.pdf"
            )

            generator.generate(
                player,
                output_path
            )

            generated_files.append(
                str(output_path)
            )

            self.logger.info(
                f"PDF generated for {player['player']}"
            )

        return generated_files
