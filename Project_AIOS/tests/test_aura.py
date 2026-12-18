import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import discovery
from main import answer, HELP


class Tests(unittest.TestCase):
    def test_launchers(self):
        with TemporaryDirectory() as tmp:
            user, shared = Path(tmp)/"user", Path(tmp)/"shared"
            user.mkdir()
            shared.mkdir()
            header = "[Desktop Entry]\nType=Application\nName="
            (shared/"a.desktop").write_text(header+"Old")
            (user/"a.desktop").write_text(header+"Old\nHidden=true")
            (shared/"b.desktop").write_text(header+"Visible\nExec=ignored %U")
            (user/"c.desktop").write_text("bad file")
            (user/"d.desktop").write_text(header+"Helper\nNoDisplay=true")
            self.assertEqual(discovery.applications([user, shared]), {"Visible"})

    @patch("discovery.applications", return_value={"Firefox"})
    def test_changes(self, mock):
        self.assertEqual(answer("changes", {"Kate"}), "Added (1)\nFirefox\nRemoved (1)\nKate")

    @patch("discovery.applications", return_value={"Firefox", "Kate"})
    def test_find(self, mock):
        self.assertIn("Matching launchers (1)\nFirefox", answer("find FIRE", set()))

    def test_system(self):
        self.assertIn("OS:", answer("What operating system am I running?", set()))

    def test_unknown(self):
        self.assertEqual(answer("open Firefox", set()), HELP)

    def test_running(self):
        self.assertIn("Your process names", answer("What applications are running?", set()))

    def test_restart(self):
        from memory import record
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"test.db"
            record({"Kernel":"1"}, {"Old"}, set(), path)
            history, diff = record({"Kernel":"2"}, {"New"}, {"git"}, path)
            self.assertEqual(len(history), 2)
            for item in ["Removed launchers: Old", "Added launchers: New", "Added tools: git", "Kernel: 1 -> 2"]:
                self.assertIn(item, diff)
            for _ in range(21):
                history, diff = record({"Kernel":"2"}, {"New"}, {"git"}, path)
            self.assertEqual(len(history), 20)
            self.assertIn("No changes", diff)

    @patch("discovery.processes", return_value={"pycharm"})
    @patch("discovery.applications", return_value=set())
    def test_process_only(self, apps, processes):
        self.assertIn("Running process names (1)\npycharm", answer("find PyCharm", set()))
