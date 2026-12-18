"""AAVA 0.3 preview. Run alongside AURA 0.2."""
import http.client
import sqlite3
import discovery
import llm
import memory
from main import answer

FIELDS = {"cpu": "CPU", "gpu": "NVIDIA GPU", "ram": "RAM", "os": "OS",
          "disk": "Free space on home volume"}
HELP = """Ask about this computer or type a direct command.
system | cpu | ram | gpu | disk | os | apps | tools | running | find NAME
history | compare | changes | help | quit
Only inventory and startup comparisons are supported."""


def query(prompt, baseline, history, comparison):
    cmd = prompt.strip().casefold()
    source = "direct"
    if cmd == "help":
        return HELP
    if cmd not in llm.INTENTS and not cmd.startswith("find "):
        try:
            cmd = llm.classify(prompt)
            source = "Qwen"
        except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError):
            return "No usable reply from local Ollama on port 11435. Direct commands still work.\n" + HELP
    if cmd == "unknown":
        return HELP
    if cmd in FIELDS:
        field = FIELDS[cmd]
        result = f"{field}: {discovery.system().get(field, 'unknown')}"
    elif cmd == "history":
        result = "\n".join(history)
    elif cmd == "compare":
        result = comparison
    else:
        result = answer(cmd, baseline)
    return f"[{source} → {cmd}]\n{result}"


def main():
    baseline = discovery.applications()
    try:
        history, comparison = memory.record(discovery.system(), baseline, discovery.development())
    except (sqlite3.Error, OSError, ValueError, TypeError, KeyError):
        comparison = "Startup memory unavailable."
        history = [comparison]
    print("AAVA 0.3 preview | Qwen3 4B | 127.0.0.1:11435")
    print(HELP)
    while True:
        try:
            prompt = input("\nYou > ").strip()
            if prompt.casefold() in ("quit", "exit"):
                break
            if prompt:
                output = query(prompt, baseline, history, comparison)
                print("".join(c if c.isprintable() or c == "\n" else "?" for c in output))
        except (EOFError, KeyboardInterrupt):
            break
        except OSError as error:
            print("Discovery failed", error.strerror)


if __name__ == "__main__":
    main()
