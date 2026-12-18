import unittest
from unittest.mock import patch
import aava_hybrid as app


class RoutingTests(unittest.TestCase):
    @patch("llm.classify", side_effect=AssertionError("Unexpected model call"))
    def test_transcript(self, model):
        cases = [
            ("Hi AAVA! Can you tell me what graphics card I have?", "RTX 5050"),
            ("What kind of memory does my PC have?", "DDR type is unavailable"),
            ("Is Steam currently running?", "Yes. Running process: steam."),
            ("Have there been any changes to my computer since the last startup?", "Saved change"),
            ("What programs are running?", "steamwebhelper"),
            ("What development tools do I have  ", "gcc")]
        with patch("discovery.system", return_value={"NVIDIA GPU":"RTX 5050","RAM":"46.9 GiB"}), \
             patch("discovery.processes", return_value={"steam","steamwebhelper"}), \
             patch("discovery.development", return_value={"gcc"}):
            for prompt, expected in cases:
                with self.subTest(prompt=prompt):
                    self.assertIn(expected, app.query(prompt, set(), [], "Saved change"))

    def test_session(self):
        self.assertEqual(app.route("What changed this session?"), "changes")

    @patch("discovery.processes", return_value={"steamwebhelper"})
    def test_helper_only(self, processes):
        self.assertIn("No exact", app.query("Is Steam running?", set(), [], ""))

    @patch("llm.classify", return_value="history")
    def test_fallback(self, model):
        self.assertIn("Qwen", app.query("Show past snapshots", set(), ["#1"], ""))

    def test_capacity(self):
        self.assertEqual(app.route("How much memory do I have?"), "ram")
