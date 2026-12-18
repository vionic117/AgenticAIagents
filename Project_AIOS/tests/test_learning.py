import sqlite3
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from aava_ml import Learner
from intent_model import SEEDS, load
from aava_hybrid import route


class Learning(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"test.db"
        self.agent = self.start()

    def start(self):
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        return Learner(db, set(), ["one"], "two")

    def test_separation(self):
        self.assertFalse(set(SEEDS) & set(load("heldout.txt")))

    def test_training(self):
        question = "what is under the heatsink?"
        self.assertIsNone(self.agent.model.predict(question))
        self.agent.reply("teach cpu " + question)
        self.assertEqual(self.agent.model.predict("Which chip is under my heatsink?"), "cpu")
        other = self.start()
        self.assertIn("taught", other.lookup(question))
        other.reply("forget " + question)
        self.assertIsNone(other.model.predict(question))

    def test_correction(self):
        self.agent.reply("teach cpu my silicon")
        self.agent.reply("teach gpu my silicon")
        self.assertIn("taught → gpu", self.agent.lookup("My silicon?"))
        self.assertEqual(len(self.agent.model.custom), 1)

    def test_reject(self):
        self.agent.reply("teach execute do this")
        self.assertFalse(self.agent.model.custom)
        self.assertIn("unavailable", self.agent.reply("Start a game"))
        self.assertIsNone(route("Which distro is this workstation running?"))

    @patch("llm.classify", return_value="history")
    def test_defer(self, classify):
        self.assertIn("Qwen", self.agent.lookup("zzzzz"))
        self.assertFalse(self.agent.model.custom)

    def test_rules(self):
        self.assertIn("[rule", self.agent.lookup("What kind of CPU do I have?"))
        self.assertIn("[ML", self.agent.lookup("storage remaining"))
