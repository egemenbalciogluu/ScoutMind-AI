import time
import os
from abc import ABC, abstractmethod
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from groq import Groq


ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / "apikeys.env")


class LLMClient(ABC):

    @abstractmethod
    def generate(
        self,
        model,
        system_prompt,
        user_prompt
    ):
        pass


class GeminiClient(LLMClient):

    def __init__(self):

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("Gemini API key missing.")

        self.__client = genai.Client(
            api_key=api_key
        )

    def generate(
        self,
        model,
        system_prompt,
        user_prompt
    ):

        response = self.__client.models.generate_content(
            model=model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt
            )
        )

        if not response.text:
            raise RuntimeError("Empty Gemini response.")

        return response.text


class GroqClient(LLMClient):
    GROQ_REQUEST_DELAY = 20


    def __init__(self):

        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise ValueError("Groq API key missing.")

        self.__client = Groq(
            api_key=api_key,
            max_retries=4
        )
        self.__last_request = 0.0

    def generate(
        self,
        model,
        system_prompt,
        user_prompt
    ):

        elapsed = time.monotonic() - self.__last_request
        delay = self.GROQ_REQUEST_DELAY - elapsed

        if delay > 0:
            print(f'Groq rate limit protection: waiting {delay:.1f}s')
            time.sleep(delay)

        self.__last_request = time.monotonic()

        response = self.__client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ]
        )

        result = response.choices[0].message.content

        if not result:
            raise RuntimeError("Empty Groq response.")

        return result
