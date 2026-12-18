"""Qwen chooses a read-only query. Python supplies all machine facts."""
import http.client
import json

INTENTS = "system cpu ram gpu disk os apps tools running find history compare changes unknown".split()
SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {"type": "string", "enum": INTENTS},
        "term": {"type": "string"}
    },
    "required": ["intent", "term"], "additionalProperties": False
}
RULES = """Classify one question about this computer. Output JSON only.
For a specific app (Is Steam running? Do I have Chrome?) use find and copy
the app name exactly from the question into term. Otherwise term is "".
Use running for all processes, apps for all launchers, tools for dev tools.
Use cpu, ram (total), gpu (model only), disk (free space), os, or system
(multiple specifications). history lists snapshots. compare means differences
between startups. changes means launcher changes since this session began.
Use unknown for actions, unrelated topics or unavailable metrics."""


def decode(data, question):
    if not isinstance(data, dict) or data.get("done_reason") != "stop":
        raise ValueError("Incomplete response")
    result = json.loads(data["message"]["content"])
    if not isinstance(result, dict) or set(result) != {"intent", "term"}:
        raise ValueError("Invalid fields")
    intent, term = result["intent"], result["term"]
    if intent not in INTENTS or not isinstance(term, str):
        raise ValueError("Invalid query")
    term = term.strip()
    if intent == "find":
        if not term or len(term) > 80 or not term.isprintable() or term.casefold() not in question.casefold():
            raise ValueError("Unverified search")
        return "find " + term
    return intent


def classify(question):
    if len(question) > 1200:
        raise ValueError("Question too long")
    payload = {"model": "qwen3:4b", "format": SCHEMA, "stream": False,
               "think": False, "options": {"temperature": 0, "num_predict": 128},
               "messages": [{"role": "system", "content": RULES},
                            {"role": "user", "content": question}]}
    client = http.client.HTTPConnection("127.0.0.1", 11435, timeout=45)
    try:
        client.request("POST", "/api/chat", json.dumps(payload), {"Content-Type": "application/json"})
        response = client.getresponse()
        if response.status != 200:
            raise ValueError(f"HTTP {response.status}")
        return decode(json.loads(response.read(65536)), question)
    finally:
        client.close()
