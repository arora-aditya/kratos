import os
from typing import Literal, Optional

import dspy
from dotenv import load_dotenv

load_dotenv()


class LM:
    def __init__(self):
        self._lm: Optional[dspy.LM] = None

    def _ensure_configured(self) -> dspy.LM:
        if self._lm is None:
            model = os.getenv("DSPY_MODEL") or "gpt-3.5-turbo"
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise RuntimeError(
                    "OPENAI_API_KEY environment variable is required for AI features"
                )
            self._lm = dspy.LM(model, api_key=api_key)
            dspy.configure(lm=self._lm)
            dspy.settings.configure(lm=self._lm, async_max_workers=4)
        return self._lm

    @property
    def lm(self) -> dspy.LM:
        return self._ensure_configured()

    def get_summarizer(self):
        """
        Get a dspy.Predict object that can be used to summarize a PDF file content, the goal is to use this summary to organize the file in an appropriate directory
        """
        self._ensure_configured()

        class _Summarize(dspy.Signature):
            """
            Summarize a PDF file content, the goal is to use this summary to organize the file in an appropriate directory
            """

            content: str = dspy.InputField(desc="File contents to summarize")
            summary: str = dspy.OutputField(desc="What does this document contain?")

        summarize = dspy.asyncify(dspy.Predict(_Summarize))
        return summarize

    async def summarize_text(self, text: str) -> str:
        """
        Summarize a PDF file content, the goal is to use this summary to organize the file in an appropriate directory
        """
        summarize = self.get_summarizer()
        result = await summarize(content=text)
        return result.summary

    async def organize_file(
        self, file_name: str, text: str, directories: list[str]
    ) -> str:
        """
        Organize a file, and its content, in one of the specified directories
        """
        organizer = self.get_organizer(directories)
        result = await organizer(file_name=file_name, text=text)
        return result.directory

    def get_organizer(self, directories: list[str]) -> dspy.Predict:
        """
        Get a dspy.Predict object that can be used to organize a file, and its content, in one of the specified directories
        """
        self._ensure_configured()

        class _Organize(dspy.Signature):
            """
            Organize a file, and its content, in one of the specified directories
            """

            file_name: str = dspy.InputField(desc="File name")
            text: str = dspy.InputField(desc="File contents to organize")
            directory: Literal[tuple(directories)] = dspy.OutputField(
                desc="Directory to organize the file in"
            )

        organize = dspy.asyncify(dspy.Predict(_Organize))
        return organize


lm = LM()
