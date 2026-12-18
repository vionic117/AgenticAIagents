"""Read-only assistant with an explicitly trainable router."""
import re
from datetime import datetime
import sqlite3
from pathlib import Path
from contextlib import closing
import aava
import aava_hybrid as hybrid
from aava_assistant import Assistant
import aava_assistant
from intent_model import Model, LABELS, normalize, guard
import memory
import discovery

GUIDE = """time | app count | commands | goodbye | /bye\nlabels | examples | predict PHRASE | teach LABEL PHRASE | forget PHRASE
Example: teach cpu What's under the heatsink?
Use predict to inspect model scores alone. Only teach saves a training phrase.
Rules handle known questions. Uncertain queries can fall back to local Ollama."""


class Learner(Assistant):
    def __init__(self, db, baseline, history, comparison):
        super().__init__(db, baseline, history, comparison)
        self.model = Model(db)

    def reply(self, prompt):
        q = normalize(prompt)
        if q in {"time", "what time is it", "do you know what time it is",
                 "what's the time", "what is the current time", "current time",
                 "can you tell me the time"}:
            return datetime.now().astimezone().strftime("Local time: %I:%M:%S %p %Z")
        if q in {"commands", "/help", "what direct commands can i give you",
                 "what can you do", "what commands can i use", "list commands"}:
            return self.reply("help")
        if re.fullmatch(r"(?:how many (?:installed )?(?:apps|applications|programs|desktop launchers)(?: do i have| are installed| are there)?|app count|count apps)", q):
            count = len(discovery.applications())
            return f"{count} desktop launcher names detected."
        verb, _, text = prompt.strip().partition(" ")
        verb = verb.casefold()
        text = text.strip()
        if verb == "help":
            return aava_assistant.HELP + "\n" + GUIDE
        if verb == "labels":
            return ", ".join(LABELS)
        if verb == "examples":
            return "\n".join(f"{label} ← {phrase}" for phrase, label in sorted(self.model.custom.items())) or "No personal examples."
        if verb == "teach":
            label, _, phrase = text.partition(" ")
            return self.model.update(phrase, label.casefold())
        if verb == "forget":
            return self.model.update(text)
        if verb == "predict":
            if not text:
                return "Use predict followed by a question."
            top = self.model.scores(text)[:3]
            return " | ".join(f"{label} {score:.1%}" for label, score in top) + " → " + (self.model.predict(text) or "defer")
        return super().reply(prompt)

    def lookup(self, prompt):
        key = normalize(prompt)
        if key in LABELS or key.startswith(("ask ", "find ")):
            return hybrid.query(prompt, *self.context)
        if key in self.model.custom:
            label = self.model.custom[key]
            source = "taught"
        elif guard(prompt):
            return "I can check inventory only. Application actions are unavailable." 
        elif hybrid.route(prompt):
            return hybrid.query(prompt, *self.context)
        else:
            label = self.model.predict(prompt)
            if label is None:
                return hybrid.query(prompt, *self.context)
            source = "ML"
        if label not in LABELS or label == "unknown":
            return "I don't recognize a supported inventory question. Try 'labels' or 'teach LABEL PHRASE'."
        raw = aava.query(label, *self.context)
        body = raw.partition("\n")[2]
        if label == "compare":
            body = "Saved AAVA launches (not OS boots)\n" + body
        return f"[{source} → {label}]\n{body}"


def goodbye(prompt):
    return bool(re.fullmatch(r"(?:exit|quit|/bye|(?:bye|goodbye|good bye)(?:,? aava)?)", normalize(prompt)))


def main():
    folder = Path.home()/".local/state/aava"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    baseline = discovery.applications()
    try:
        history, comparison = memory.record(discovery.system(), baseline, discovery.development())
    except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
        comparison = "Startup memory unavailable."
        history = [comparison]
    with closing(sqlite3.connect(folder/"preferences.sqlite3")) as db:
        agent = Learner(db, baseline, history, comparison)
        print("AAVA ML 0.2 | help · predict · teach · labels · quit")
        while True:
            try:
                prompt = input("\nYou > ").strip()
                if goodbye(prompt):
                    print("AAVA > Goodbye,", agent.style["name"] + "!")
                    break
                if prompt:
                    text = agent.reply(prompt)
                    print("AAVA >", "".join(c if c.isprintable() or c == "\n" else "?" for c in text))
            except (KeyboardInterrupt, EOFError):
                break
            except (OSError, sqlite3.Error) as error:
                print("Local operation failed", error)


if __name__ == "__main__":
    main()
