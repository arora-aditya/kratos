import dspy
from dotenv import load_dotenv
import os

load_dotenv()
class LM:
    def __init__(self):
        self.lm = dspy.LM(os.getenv('DSPY_MODEL'), api_key=os.getenv('OPENAI_API_KEY'))
        dspy.configure(lm=self.lm)

    class _Summarize(dspy.Signature):
        """
        Summarize a document
        """
        
        text: str = dspy.InputField(desc = "Text to summarize")
        summary: str = dspy.OutputField(desc = "Summary of the text")

    summarize = dspy.Predict(_Summarize)

    def summarize_text(self, text: str) -> str:
        return self.summarize(text=text).summary
    
lm = LM()
