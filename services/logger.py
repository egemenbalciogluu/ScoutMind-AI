import logging
from pathlib import Path


def setup_logger():

    Path("logs").mkdir(
        parents=True,
        exist_ok=True
    )

    logging.basicConfig(
        level=logging.INFO,

        format=(
            "%(asctime)s | "
            "%(name)s | "
            "%(levelname)s | "
            "%(message)s"
        ),

        handlers=[
            logging.FileHandler(
                "logs/scoutmind.log",
                encoding="utf-8"
            ),
            logging.StreamHandler()
        ],

        force=True
    )
