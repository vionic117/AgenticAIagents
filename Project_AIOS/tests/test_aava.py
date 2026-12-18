import json
import unittest
from unittest.mock import patch
import aava
import llm


def reply(intent, term="", reason="stop"):
    return {"done_reason": reason, "message": {"content": json.dumps(dict(intent=intent, term=term))}}


class Routing(unittest.TestCase):
    def test_search(self):
        self.assertEqual(llm.decode(reply("find", "Steam"), "Is steam running?"), "find Steam")

    def test_rejection(self):
        for data in (reply("launch"), reply("gpu", reason="length"), reply("find","Firefox"), {}):
            with self.assertRaises(ValueError):
                llm.decode(data, "Is Steam running?")

    @patch("llm.http.client.HTTPConnection")
    @patch("discovery.system", return_value={"NVIDIA GPU": "Example GPU"})
    def test_full_query(self, system, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = json.dumps(reply("gpu")).encode()
        self.assertIn("Example GPU", aava.query("Which graphics card?", set(), [], ""))
        connection.return_value.close.assert_called_once()

    @patch("llm.classify", side_effect=ConnectionRefusedError)
    def test_offline(self, classify):
        self.assertIn("Direct commands", aava.query("Which OS?", set(), [], ""))
        self.assertIn("saved", aava.query("history", set(), ["saved"], ""))
        classify.assert_called_once()

    @patch("llm.classify", return_value="compare")
    def test_memory(self, classify):
        self.assertIn("Added launchers", aava.query("What changed?", set(), [], "Added launchers"))
