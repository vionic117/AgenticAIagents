import platform
import sys
import discovery
import memory
import sqlite3

HELP = """Try a question or command
  What operating system am I running?    system
  What applications are installed?      apps
  What development tools do I have?     tools
  What is running?                      running
  find Firefox                          search launchers, processes and tools
  history                               show saved startups
  compare                               compare last two startups
  changes                               compare launchers with startup
  quit                                  close AURA"""


def listing(title, items):
    return f"{title} ({len(items)})\n" + ("\n".join(sorted(items, key=str.casefold)) or "None detected")


def answer(prompt, baseline):
    q = " ".join(prompt.casefold().split()).rstrip("?.!")
    words = set(q.split())
    if q.startswith("find "):
        sources = [("Matching launchers", discovery.applications()),
                   ("Running process names", discovery.processes()),
                   ("Development tools", discovery.development())]
        return "\n".join(listing(title, {n for n in names if q[5:] in n.casefold()})
                         for title, names in sources)
    if q == "changes":
        current = discovery.applications()
        return listing("Added", current - baseline) + "\n" + listing("Removed", baseline - current)
    if words & {"system", "os", "hardware", "desktop", "ram", "gpu", "cpu", "kernel"}:
        return "\n".join(f"{k}: {v}" for k, v in discovery.system().items())
    if words & {"tools", "development", "programming", "compilers"}:
        return listing("Development tools on PATH", discovery.development())
    if words & {"running", "processes"}:
        return listing("Your process names", discovery.processes())
    if words & {"apps", "applications", "installed", "software"}:
        return listing("Desktop launchers", discovery.applications())
    return HELP


def main():
    if platform.system() != "Linux":
        sys.exit("AURA 0.1 supports Linux only.")
    baseline = discovery.applications()
    try:
        history, comparison = memory.record(discovery.system(), baseline, discovery.development())
    except (sqlite3.Error, OSError, ValueError, KeyError, TypeError) as error:
        comparison = f"Memory unavailable: {error}"
        history = [comparison]
    print(history[0])
    print(f"AURA 0.2 | Local discovery | {len(baseline)} launcher names")
    print(HELP)
    while True:
        try:
            prompt = input("\nYou > ")
            if prompt.strip().casefold() in {"exit", "quit"}:
                break
            command = prompt.strip().casefold()
            if command == "history":
                result = "\n".join(history)
            elif command == "compare":
                result = comparison
            else:
                result = answer(prompt, baseline)
            print("".join(c if c.isprintable() or c == "\n" else "?" for c in result))
        except (EOFError, KeyboardInterrupt):
            break
        except OSError as error:
            print("Discovery failed:", error.strerror)


if __name__ == "__main__":
    main()
