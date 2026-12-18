import unittest
from unittest.mock import patch
import sqlite3
import tempfile
from pathlib import Path
from aava_assistant import Assistant


class Preferences(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"style.db"
        self.agent = self.open_agent()

    def open_agent(self):
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        return Assistant(db, set(), [], "comparison")

    def test_persist(self):
        self.agent.reply("call me Mike")
        self.agent.reply("less humor")
        msg = self.open_agent().reply("Hi AAVA!")
        self.assertIn("Mike", msg)
        self.assertNotIn("dissertation", msg)

    @patch("discovery.system", return_value={"NVIDIA GPU":"RTX 5050"})
    def test_detail(self, scan):
        self.assertIn("Hi, Michael!", self.agent.reply("Hi AAVA! What graphics card do I have?"))
        self.agent.reply("keep it shorter")
        self.assertEqual(self.agent.reply("again"), "RTX 5050")
        self.agent.reply("give me more detail")
        self.assertIn("ollama ps", self.agent.reply("again"))
        scan.assert_called_once()

    def test_reset(self):
        self.agent.reply("mode developer")
        self.assertIn("Elapsed", self.agent.reply("compare"))
        self.agent.reply("reset preferences")
        self.assertNotIn("Elapsed", self.open_agent().reply("compare"))

    @patch("discovery.processes", return_value={"steam","steamwebhelper"})
    def test_running(self, processes):
        self.assertIn("steam is running", self.agent.reply("Is Steam running?"))
