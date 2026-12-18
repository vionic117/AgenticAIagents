"""AAVA preview 4. Explicit feedback changes presentation only."""
import re
import sqlite3
import time
from pathlib import Path
from contextlib import closing
import aava_hybrid as hybrid
import discovery
import memory

DEFAULT = dict(name="Michael", detail="balanced", humor="on", mode="assistant")
FEEDBACK = {
    "keep it shorter": ("detail", "brief"),
    "give me more detail": ("detail", "detailed"),
    "balanced answers": ("detail", "balanced"),
    "less humor": ("humor", "off"),
    "more humor": ("humor", "on"),
    "mode developer": ("mode", "developer"),
    "mode assistant": ("mode", "assistant"),
}
HELP = hybrid.HELP + """
preferences | reset preferences | call me NAME
keep it shorter | give me more detail | balanced answers
less humor | more humor | mode developer | mode assistant
'Fewer words' shortens the last result once. 'Keep it shorter' saves a preference.
Example: preferences humor = off
Use 'again' to rephrase your latest result without refreshing it."""


class Assistant:
    def __init__(self, db, baseline, history, comparison):
        self.db = db
        self.context = baseline, history, comparison
        self.last = None
        db.execute("CREATE TABLE IF NOT EXISTS style (key TEXT PRIMARY KEY, value TEXT)")
        self.style = DEFAULT | dict(db.execute("SELECT key,value FROM style"))
        self.joked = False

    def render(self, raw, greeting=False, brief_once=False):
        label, _, body = raw.partition("\n")
        if not label.startswith("[") or (not brief_once and self.style["mode"] == "developer"):
            return raw
        intent = label.partition(" → ")[2].removesuffix("]")
        detail = "brief" if brief_once else self.style["detail"]
        intro = f"Hi, {self.style['name']}! " if greeting else ""
        fields = {"gpu": "Your graphics card is", "ram": "Linux reports total RAM of",
                  "cpu": "Your processor is", "os": "You're running",
                  "disk": "Your home volume has this much free space"}
        if intent in fields:
            value = body.partition(": ")[2]
            if not value or value == "unknown":
                return intro + f"I couldn't identify {body.partition(':')[0]}."
            body = value if detail == "brief" else f"{fields[intent]} {value}."
            if detail == "detailed":
                body += " I checked the live system inventory for this result."
                if intent == "gpu":
                    body += " This identifies the card. Run ollama ps to check model placement."
        elif intent.startswith("process "):
            first, _, related = body.partition("\n")
            if first.startswith("Yes. Running process: "):
                name = first.removeprefix("Yes. Running process: ").removesuffix(".")
                body = f"Yes, {name} is running."
                if related and detail != "brief":
                    body += " I also found " + related.removeprefix("Related names: ") + "."
            if detail == "detailed":
                body += " I checked process names for your Linux account."
        elif intent == "compare" and body.endswith("No changes since previous startup."):
            body = "I found no inventory changes between the last two AAVA launches."
        elif intent == "tools":
            body = "Here's what I found on your PATH.\n" + body
        return intro + body

    def lookup(self, prompt):
        return hybrid.query(prompt, *self.context)

    def reply(self, prompt):
        prompt = prompt.strip()
        q = " ".join(prompt.casefold().split()).rstrip(".!?")
        if q == "help":
            return HELP
        if q == "preferences":
            return " · ".join(f"{k} = {v}" for k,v in self.style.items())
        if q.startswith("preferences "):
            assignment = re.fullmatch(r"preferences (\w+)\s*=\s*(\w+)", q)
            if assignment and assignment[1] == "name":
                return "Use 'call me NAME' to set your name."
            if not assignment or assignment.groups() not in FEEDBACK.values():
                return ("Use preferences humor = on/off, detail = brief/balanced/detailed "
                        "or mode = assistant/developer. For names, use 'call me NAME'.")
            q = next(k for k, pair in FEEDBACK.items() if pair == assignment.groups())
        if q in ("turn off humor", "turn humor off", "no jokes"):
            q = "less humor"
        if q in ("turn on humor", "turn humor on"):
            q = "more humor"
        if re.fullmatch(
            r"(?:(?:can|could|would) you )?(?:please )?"
            r"(?:(?:give|say|tell|explain|make|put|summarize|shorten) "
            r"(?:(?:me|that|it|this|to|your|the|answer|response|in|with) )*)?"
            r"(?:shorter|more briefly|more concise|(?:less|fewer) words)(?: please)?", q
        ) or q in ("shorten that", "shorten it", "summarize that", "short version"):
            if not self.last:
                return "Ask me about your system first, then I can shorten the answer."
            short = self.render(self.last, brief_once=True)
            lines = short.splitlines()
            if len(lines) > 3:
                return lines[0] + "\n" + lines[1] + "\n… Type 'again' for the full result."
            return short
        if q == "reset preferences":
            with self.db:
                self.db.execute("DELETE FROM style")
            self.style = DEFAULT.copy()
            return "Preferences reset. Your system snapshots are unchanged."
        name = re.fullmatch(r"call me ([\w' -]{1,32})[.!]?", prompt, re.I)
        if q in FEEDBACK or name:
            key, value = ("name", name[1].strip()) if name else FEEDBACK[q]
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO style VALUES (?,?)", (key,value))
            self.style[key] = value
            return f"Saved {key} = {value}." + (" Try 'again'." if self.last else "")
        if q == "again":
            return self.render(self.last) if self.last else "Ask me about your system first."
        if q in ("hi", "hello", "hi aava", "hello aava", "who are you"):
            text = f"Hi, {self.style['name']}! I'm AAVA."
            if self.style["detail"] != "brief":
                text += " What would you like to check on your computer?"
                if self.style["humor"] == "on" and not self.joked:
                    text += " I'll spare you the dissertation."
                    self.joked = True
            return text
        if q in ("thanks", "thank you"):
            return f"You're welcome, {self.style['name']}."
        start = time.perf_counter()
        raw = self.lookup(prompt)
        if raw == hybrid.HELP:
            return "I couldn't match that question. Try 'help' for what I can check."
        if raw.startswith("["):
            self.last = raw
        result = self.render(raw, bool(re.match(r"^(hi|hello)\b", q)))
        if self.style["mode"] == "developer":
            result += f"\nElapsed {(time.perf_counter()-start)*1000:.1f} ms"
        return result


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
        agent = Assistant(db, baseline, history, comparison)
        print("AAVA 0.3 preview 4 | help · preferences · quit")
        while True:
            try:
                prompt = input("\nYou > ").strip()
                if prompt.casefold() in ("exit", "quit"):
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
