"""AAVA 0.3 preview 2. Route clear inventory questions locally."""
import re
import sqlite3
import aava
import discovery
import memory

HELP = aava.HELP + """
Rules handle common questions. Other questions go to local Qwen.
Prefix a question with 'ask ' to test Qwen directly.
compare uses saved AAVA launches. changes checks launchers since this launch."""


def route(prompt):
    q = " ".join(prompt.casefold().split()).rstrip("?.!")
    if re.search(r"\b(changes?|changed|different|added|removed)\b", q):
        if re.search(r"\b(last|previous|prior) (?:aava |app )?(startup|launch|session|run|time)\b", q):
            return "compare"
        if re.search(r"\b(this session|this launch|since startup|since you started)\b", q):
            return "changes"
    if re.search(r"\b(development tools|developer tools|dev tools)\b", q):
        return "tools"
    if re.search(r"\b(programs|applications|processes|apps)\b", q) and "running" in q:
        return "running"
    if re.search(r"\bwhat is (?:currently )?running(?: right now)?$", q):
        return "running"
    match = re.search(r"(?:^|[ ,!])is (.+?) (?:currently |still )?(?:running|open|active)(?: right now)?$", q)
    if match and not re.match(r"^(what|which)\b", q) and match[1] not in ("what", "my computer", "my pc"):
        return "process " + match[1]
    gpu = re.search(r"\b(gpu|graphics card|video card|graphics processor)\b", q)
    ram = re.search(r"\b(ram|memory)\b", q)
    # Identify the processor model without treating metrics as model questions.
    if not gpu and not ram and re.search(
        r"\b(?:what|which|identify|show|tell|name)\b.*\b(?:cpu|processor|central processing unit)\b"
        r"|^(?:my )?(?:cpu|processor)(?: model| name)?$", q
    ) and not re.search(
        r"\b(?:cores?|threads?|logical|usage|load|utilization|temperature|temp|speed|"
        r"frequency|clock|cache|architecture|power|watts?|disk|storage|os|kernel|"
        r"processes|programs|and|graphics|video|how many)\b", q
    ):
        return "cpu"
    if gpu and ram or "vram" in q:
        return "clarify"
    if gpu and not re.search(r"\b(cpu|processor|disk|temperature|usage|load|driver|speed)\b", q):
        return "gpu"
    if ram and re.search(r"\b(kind|type|ddr\d*|generation)\b", q):
        return "ram-type"
    if ram and re.search(r"\b(how much|total|capacity)\b", q) and not re.search(r"\b(free|available|used|remaining|cpu|disk)\b", q):
        return "ram"
    return None


def query(prompt, baseline, history, comparison):
    prompt = prompt.strip()
    if prompt.casefold() == "help":
        return HELP
    if prompt.casefold().startswith("ask "):
        return aava.query(prompt[4:], baseline, history, comparison)
    cmd = route(prompt)
    if not cmd:
        return aava.query(prompt, baseline, history, comparison)
    label = f"[rule → {cmd}]\n"
    if cmd.startswith("process "):
        term = cmd[8:]
        names = discovery.processes()
        exact = sorted(n for n in names if n.casefold() == term)
        related = sorted(n for n in names if term in n.casefold() and n not in exact)
        result = (f"Yes. Running process: {exact[0]}." if exact else
                  "No exact process name found. The app may use a different name.")
        if related:
            result += "\nRelated names: " + ", ".join(related)
        return label + result
    if cmd == "ram-type":
        return label + ("DDR type is unavailable from this scan. Linux reports "
                        + discovery.system().get("RAM", "unknown") + " of total RAM.")
    if cmd == "clarify":
        return label + "Use gpu for the graphics card or ram for system RAM. VRAM is not measured."
    if cmd == "compare":
        return label + "Saved AAVA launches (not OS boots)\n" + comparison
    return label + aava.query(cmd, baseline, history, comparison).partition("\n")[2]


def main():
    baseline = discovery.applications()
    try:
        history, comparison = memory.record(discovery.system(), baseline, discovery.development())
    except (sqlite3.Error, OSError, ValueError, TypeError, KeyError):
        comparison = "Startup memory unavailable."
        history = [comparison]
    print("AAVA 0.3 preview 2 | Qwen3 4B | 127.0.0.1:11435")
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
