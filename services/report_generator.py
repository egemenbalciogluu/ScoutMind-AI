import sqlite3
import pandas as pd
import numpy as np
import requests
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from io import BytesIO
from pathlib import Path
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader


ROOT = Path(__file__).resolve().parents[1]


class ReportGenerator:

    BACKGROUND = "#101D2B"
    PANEL = "#1E3043"
    ACCENT = "#56D6A4"
    TEXT = "#FFFFFF"
    MUTED = "#A8B8CA"

    def __init__(self, db_path=None):

        self.__db_path = Path(
            db_path or ROOT / "data/scoutmind.db"
        )

    def format_value(self, value, decimals=2):

        if pd.isna(value):
            return "N/A"

        return f"{float(value):,.{decimals}f}"

    def get_market_history(self, player):

        if pd.isna(player.get("player_id")):
            return pd.DataFrame()

        if pd.isna(player.get("valuation_date")):
            return pd.DataFrame()

        query = """
            SELECT date, market_value_in_eur
            FROM market_values
            WHERE player_id = ?
              AND date <= ?
            ORDER BY date ASC
        """

        with sqlite3.connect(self.__db_path) as conn:

            return pd.read_sql_query(
                query,
                conn,
                params=(
                    int(player["player_id"]),
                    player["valuation_date"]
                )
            )

    def get_player_image(self, player):

        url = player.get("image_url")

        if not isinstance(url, str) or not url:
            return None

        try:

            response = requests.get(
                url,
                timeout=10
            )

            response.raise_for_status()

            image = Image.open(
                BytesIO(response.content)
            ).convert("RGBA")

            image.thumbnail((400, 400))

            return ImageReader(image)

        except Exception:

            return None

    def create_radar(self, player):

        labels = ["SPS", "SGS", "STS", "SFS", "SRS"]

        values = [
            float(player.get(label))
            if pd.notna(player.get(label))
            else np.nan
            for label in labels
        ]

        angles = np.linspace(
            0, 2 * np.pi, len(labels),
            endpoint=False
        )

        fig, ax = plt.subplots(
            figsize=(4, 4),
            subplot_kw={"polar": True}
        )

        fig.patch.set_facecolor(self.PANEL)
        ax.set_facecolor(self.PANEL)

        ax.set_theta_offset(np.pi / 2)
        ax.set_theta_direction(-1)

        ax.set_xticks(angles)

        ax.set_xticklabels(
            [
                label if np.isfinite(value)
                else label + "\nN/A"
                for label, value in zip(labels, values)
            ],
            color=self.TEXT,
            fontsize=10
        )

        ax.set_ylim(0, 100)
        ax.set_yticks([25, 50, 75, 100])
        ax.tick_params(colors=self.MUTED)

        ax.grid(
            color=self.MUTED,
            alpha=0.25
        )

        ax.spines["polar"].set_visible(False)

        if all(np.isfinite(values)):

            closed_angles = np.append(
                angles, angles[0]
            )

            closed_values = np.append(
                values, values[0]
            )

            ax.plot(
                closed_angles,
                closed_values,
                color=self.ACCENT,
                linewidth=2
            )

            ax.fill(
                closed_angles,
                closed_values,
                color=self.ACCENT,
                alpha=0.20
            )

        else:

            for angle, value in zip(angles, values):

                if np.isfinite(value):

                    ax.plot(
                        [angle, angle],
                        [0, value],
                        color=self.ACCENT,
                        linewidth=2
                    )

                    ax.scatter(
                        angle,
                        value,
                        color=self.ACCENT,
                        s=30
                    )

        buffer = BytesIO()

        fig.savefig(
            buffer,
            format="png",
            dpi=180,
            bbox_inches="tight",
            pad_inches=0.3
        )

        plt.close(fig)
        buffer.seek(0)

        return ImageReader(buffer)

    def create_market_chart(self, player):

        history = self.get_market_history(player)

        fig, ax = plt.subplots(
            figsize=(5, 3.5)
        )

        fig.patch.set_facecolor(self.PANEL)
        ax.set_facecolor(self.PANEL)

        if history.empty:

            ax.text(
                0.5, 0.5,
                "No market value history",
                ha="center",
                va="center",
                color=self.TEXT,
                transform=ax.transAxes
            )

            ax.set_axis_off()

        else:

            history["date"] = pd.to_datetime(
                history["date"],
                errors="coerce"
            )

            history = history.dropna(
                subset=["date", "market_value_in_eur"]
            )

            history = history.sort_values("date")

            values = (
                history["market_value_in_eur"]
                / 1000000
            )

            ax.plot(
                history["date"],
                values,
                color=self.ACCENT,
                linewidth=2.5,
                marker="o",
                markersize=3
            )

            ax.fill_between(
                history["date"],
                values,
                color=self.ACCENT,
                alpha=0.12
            )

            ax.set_ylabel(
                "EUR Millions",
                color=self.MUTED
            )

            ax.tick_params(
                colors=self.MUTED,
                labelsize=8
            )

            ax.grid(
                alpha=0.15,
                color=self.MUTED
            )

            for spine in ax.spines.values():
                spine.set_visible(False)

            fig.autofmt_xdate()

        buffer = BytesIO()

        fig.savefig(
            buffer,
            format="png",
            dpi=180,
            bbox_inches="tight",
            pad_inches=0.2
        )

        plt.close(fig)
        buffer.seek(0)

        return ImageReader(buffer)

    def generate(self, player, output_path):

        output_path = Path(output_path)

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        pdf = canvas.Canvas(
            str(output_path),
            pagesize=A4
        )

        width, height = A4

        pdf.setTitle(
            f"ScoutMind Report - {player['player']}"
        )

        pdf.setAuthor("ScoutMind AI")

        def text(x, y, content, size=11,
                 color=None, bold=False):

            pdf.setFillColor(
                HexColor(color or self.TEXT)
            )

            pdf.setFont(
                "Helvetica-Bold"
                if bold else "Helvetica",
                size
            )

            pdf.drawString(x, y, str(content))

        def panel(x, y, w, h):

            pdf.setFillColor(
                HexColor(self.PANEL)
            )

            pdf.roundRect(
                x, y, w, h, 8,
                fill=1, stroke=0
            )

        # PAGE BACKGROUND

        pdf.setFillColor(
            HexColor(self.BACKGROUND)
        )

        pdf.rect(
            0, 0, width, height,
            fill=1, stroke=0
        )

        # HEADER

        text(
            28, height - 40,
            "SCOUTMIND AI",
            23, self.ACCENT, True
        )

        text(
            28, height - 59,
            "FOOTBALL RECRUITMENT INTELLIGENCE",
            9, self.MUTED
        )

        # PLAYER PROFILE

        panel(28, 620, 539, 145)

        photo = self.get_player_image(player)

        if photo is not None:

            pdf.drawImage(
                photo,
                38, 635,
                width=110,
                height=115,
                preserveAspectRatio=True,
                anchor="c",
                mask="auto"
            )

        else:

            text(
                45, 685,
                "NO PHOTO",
                10, self.MUTED
            )

        text(
            165, 735,
            player["player"],
            19, self.TEXT, True
        )

        text(
            165, 712,
            f"{player['team']} | "
            f"{player.get('sub_position', 'N/A')}",
            11, self.MUTED
        )

        text(
            165, 691,
            f"Age: {self.format_value(player['age'], 0)}"
            f" | Season: {player.get('season_label', 'N/A')}",
            11
        )

        text(
            165, 670,
            f"Height: {self.format_value(player.get('height_in_cm'), 0)} cm"
            f" | Foot: {player.get('foot', 'N/A')}",
            11
        )

        text(
            165, 641,
            "EUR " + self.format_value(
                player.get("market_value_in_eur"), 0
            ),
            20, self.ACCENT, True
        )

        # MAIN SCORE CARDS

        cards = [
            ("SCOUTMIND INDEX", player.get("SMI")),
            ("SHORTLIST RANK", player.get("rank")),
            ("SCORE COVERAGE", player.get("SMI_coverage"))
        ]

        for i, (label, value) in enumerate(cards):

            x = 28 + i * 183

            panel(x, 537, 173, 70)

            text(
                x + 12, 587,
                label, 9, self.MUTED
            )

            text(
                x + 12, 553,
                self.format_value(
                    value,
                    2 if i == 0 else 0
                ) + ("%" if i == 2 else ""),
                24, self.ACCENT, True
            )

        # CHART SECTION

        panel(28, 285, 264, 239)
        panel(303, 285, 264, 239)

        text(
            40, 505,
            "SCOUTMIND SCORE PROFILE",
            10, self.ACCENT, True
        )

        text(
            315, 505,
            "MARKET VALUE HISTORY",
            10, self.ACCENT, True
        )

        radar = self.create_radar(player)

        market_chart = self.create_market_chart(
            player
        )

        pdf.drawImage(
            radar,
            40, 299,
            width=240, height=193,
            preserveAspectRatio=True,
            anchor="c"
        )

        pdf.drawImage(
            market_chart,
            315, 299,
            width=240, height=193,
            preserveAspectRatio=True,
            anchor="c"
        )

        # PERFORMANCE STATISTICS

        text(
            28, 264,
            "PERFORMANCE OVERVIEW",
            12, self.ACCENT, True
        )

        stats = [
            ("Minutes", "playing_time_min"),
            ("Goals", "fb_gls"),
            ("Assists", "fb_ast"),
            ("npxG/90", "np_xg_p90"),
            ("xA/90", "xa_p90"),
            ("Rating", "ss_rating")
        ]

        for i, (label, key) in enumerate(stats):

            x = 28 + (i % 3) * 183
            y = 192 - (i // 3) * 60

            panel(x, y, 173, 51)

            text(
                x + 12, y + 34,
                label.upper(),
                9, self.MUTED
            )

            text(
                x + 12, y + 12,
                self.format_value(
                    player.get(key),
                    0 if i < 3 else 2
                ),
                18, self.TEXT, True
            )


        # AI GENERATED RECRUITMENT NOTES

        panel(28, 48, 539, 72)

        text(
            40, 102,
            "AI RECRUITMENT ASSESSMENT",
            10, self.ACCENT, True
        )

        def fit_note(value):

            value = " ".join(str(value).split())

            while pdf.stringWidth(
                value, "Helvetica", 9
            ) > 510:

                value = value[:-4] + "..."

            return value

        notes = [
            (
                "Strength: ",
                player.get("report_strength") or
                "See calculated performance metrics."
            ),
            (
                "Tactical fit: ",
                player.get("report_tactical_fit") or
                "Further tactical verification required."
            ),
            (
                "Limitation: ",
                player.get("report_limitation") or
                "Injury history unavailable."
            )
        ]

        for i, (label, note) in enumerate(notes):

            text(
                40,
                86 - i * 15,
                fit_note(label + note),
                9,
                self.MUTED
            )

        # FOOTER

        text(
            28, 30,
            "Sources: FBref, Understat, SofaScore, Transfermarkt",
            8, self.MUTED
        )

        text(
            28, 18,
            "Internal heuristic assessment | ScoutMind AI",
            8, self.MUTED
        )

        pdf.showPage()
        pdf.save()

        return output_path
