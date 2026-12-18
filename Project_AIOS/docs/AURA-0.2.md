# AURA 0.2 • Linux • Python 3.10+
Run python -m unittest -v then python main.py. No pip dependencies.
Try system, apps, tools, running, find PyCharm, history, compare, changes and quit.

Each startup records system fields except free space, launcher names and selected
development tool names on PATH. The last 20 snapshots are kept locally in
~/.local/state/aura/history.sqlite3 (unencrypted). To reset, close AURA and
remove that database. Prompts and process lists are never saved by AURA.
Use the same interpreter and desktop account for comparisons.

history lists snapshots newest first. compare shows differences between the
latest two startups as of session start. changes checks current launcher names
against this session's start. These are observations, not package install events.
find searches desktop launcher names, your process names (sometimes shortened)
and a fixed list of development commands. A missing match is inconclusive.
Keyword routing only. No model training, network calls or app control.
