from unittest import TestCase
from unittest.mock import patch
import sqlite3
from aava_ml import Learner, goodbye


class LocalQueries(TestCase):
    def setUp(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        self.agent = Learner(db, set(), [], "")
        self.agent.lookup = lambda _: self.fail("Unexpected fallback")

    def test_clock(self):
        self.assertIn("Local time", self.agent.reply("Do you know what time it is?"))

    def test_commands(self):
        self.assertIn("teach LABEL", self.agent.reply("What direct commands can I give you?"))

    @patch("discovery.applications", return_value=set(range(85)))
    def test_count(self, scan):
        self.assertEqual("85 desktop launcher names detected.", self.agent.reply("How many apps do I have"))

    def test_exit(self):
        for text in ("Goodbye, AAVA", "/bye", "quit", "Bye AAVA!"):
            self.assertTrue(goodbye(text))
        self.assertFalse(goodbye("predict goodbye"))
