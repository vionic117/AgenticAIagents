"""Store the last 20 startup inventories per local user."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3


def record(system, apps, tools, path=None):
    if path is None:
        folder = Path.home() / ".local" / "state" / "aura"
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        path = folder / "history.sqlite3"
    current = {"system": {k:v for k,v in system.items() if not k.startswith("Free space")},
               "launchers": sorted(apps), "tools": sorted(tools)}
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS snapshots(
            id INTEGER PRIMARY KEY, stamp TEXT DEFAULT CURRENT_TIMESTAMP, data TEXT)""")
        db.execute("INSERT INTO snapshots(data) VALUES (?)", (json.dumps(current),))
        db.execute("DELETE FROM snapshots WHERE id NOT IN (SELECT id FROM snapshots ORDER BY id DESC LIMIT 20)")
        rows = db.execute("SELECT id,stamp,data FROM snapshots ORDER BY id DESC").fetchall()
        history = [f"#{i}  {stamp} UTC  {len(json.loads(data)['launchers'])} launchers"
                   for i, stamp, data in rows]
        if len(rows) == 1:
            return history, "First snapshot saved. Restart AURA to compare."
        previous = json.loads(rows[1][2])
        diff = []
        for key in ("launchers", "tools"):
            old, new = set(previous[key]), set(current[key])
            for label, items in (("Added", new-old), ("Removed", old-new)):
                if items:
                    diff.append(f"{label} {key}: " + ", ".join(sorted(items)))
        for key, value in current["system"].items():
            before = previous["system"].get(key)
            if value != before:
                diff.append(f"{key}: {before} -> {value}")
        return history, "\n".join(diff) or "No changes since previous startup."
