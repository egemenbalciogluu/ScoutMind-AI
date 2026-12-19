from abc import ABC, abstractmethod
from pathlib import Path
import logging


class Agent(ABC):

    def __init__(
        self,
        name,
        role,
        model,
        prompt_path,
        client
    ):

        self.name = name
        self.role = role
        self.__model = model
        self.__client = client

        self.__system_prompt = Path(
            prompt_path
        ).read_text(encoding="utf-8")

        self.logger = logging.getLogger(
            self.__class__.__name__
        )

    @property
    def model(self):
        return self.__model

    @property
    def system_prompt(self):
        return self.__system_prompt

    def respond(self, message):

        self.logger.info(
            f"{self.name} is processing a task."
        )

        try:
            response = self.__client.generate(
                model=self.__model,
                system_prompt=self.__system_prompt,
                user_prompt=message
            )

            self.logger.info(
                f"{self.name} completed the task."
            )

            return response

        except Exception:
            self.logger.exception("Agent task failed.")
            raise

    @abstractmethod
    def act(self, task):
        pass

    def __str__(self):
        return f"{self.name} | {self.role}"
