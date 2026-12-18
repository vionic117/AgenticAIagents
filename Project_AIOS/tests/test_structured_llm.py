"""Manual check. Run with python -m tests.test_structured_llm."""
import json
from tests.test_llm import chat

LIMITS = {"greeting": 100, "introduction": 180}
SCHEMA = {"type": "object", "additionalProperties": False, "required": list(LIMITS),
          "properties": {k: {"type": "string", "maxLength": n} for k, n in LIMITS.items()}}


def validate(content):
    fields = json.loads(content)
    if not isinstance(fields, dict) or set(fields) != set(LIMITS):
        raise ValueError("Expected greeting and introduction")
    for key, limit in LIMITS.items():
        value = fields[key]
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise ValueError(key)
    text = " ".join(fields[k].strip() for k in LIMITS)
    if not all(word in text.casefold() for word in ("michael", "aava")):
        raise ValueError("Missing name")
    return text


if __name__ == "__main__":
    print(validate(chat(SCHEMA)))
    print("Structured response validation passed.")
