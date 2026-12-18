import sqlite3
import unittest
from unittest.mock import patch
from aava_assistant import Assistant
from aava_hybrid import route


class ProcessorQuestions(unittest.TestCase):
    @patch("llm.classify", side_effect=AssertionError("Unexpected model call"))
    @patch("discovery.system", return_value={"CPU": "AMD Ryzen 5 5500", "NVIDIA GPU": "NVIDIA GeForce RTX 5050"})
    def test_brief_conversation(self, system, model):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        agent = Assistant(db, set(), [], "")
        agent.reply("keep it shorter")
        self.assertEqual(agent.reply("Can you tell me what graphics card I have?"), "NVIDIA GeForce RTX 5050")
        self.assertEqual(agent.reply("What kind of CPU do I have?"), "AMD Ryzen 5 5500")

    def test_variants(self):
        for prompt in ("Which processor is installed?", "What's my CPU model?", "Tell me my processor name"):
            self.assertEqual(route(prompt), "cpu")

    def test_distinct_questions(self):
        for prompt in ("What is my CPU temperature?", "What CPU and GPU do I have?",
                       "What is my CPU usage?", "What graphics processor do I have?"):
            self.assertNotEqual(route(prompt), "cpu")
