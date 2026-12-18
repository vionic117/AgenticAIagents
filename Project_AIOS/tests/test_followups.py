import sqlite3
import unittest
from unittest.mock import patch
from aava_assistant import Assistant


class Followups(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.a = Assistant(self.db, set(), [], "")

    @patch("discovery.system", return_value={"NVIDIA GPU":"NVIDIA GeForce RTX 5050"})
    def test_transcript(self, scan):
        original = self.a.reply("Lol.. Thank you. Can you tell me what graphics card I have?")
        for q in ("Can you give that to me in with less words?", "Fewer words", "Make it shorter"):
            self.assertEqual(self.a.reply(q), "NVIDIA GeForce RTX 5050")
        self.assertEqual(original, self.a.reply("again"))
        scan.assert_called_once()

    def test_no_previous(self):
        self.assertIn("first", self.a.reply("fewer words"))

    def test_humor(self):
        self.a.reply("preferences humor = off")
        self.assertEqual(Assistant(self.db, set(), [], "").style["humor"], "off")

    def test_assignment(self):
        self.a.reply("preferences detail=brief")
        self.assertEqual(self.a.style["detail"], "brief")
        self.a.reply("preferences mode=developer")
        self.assertEqual(self.a.style["mode"], "developer")

    def test_invalid(self):
        self.assertIn("Use preferences", self.a.reply("preferences humor = developer"))
        self.assertEqual(self.a.style["humor"], "on")
