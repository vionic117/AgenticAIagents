# AURA 0.1 • Linux system awareness

Extract the archive and open AURA in PyCharm. Choose a local Linux Python 3.10+
interpreter and run main.py. No pip packages, admin permissions or API key needed.
Alternatively run these commands inside the extracted AURA folder.

    python3 -B -m unittest -v
    python3 -B main.py

Start with **system**, then **apps**, **find PyCharm**, **tools** and **running**.
Type **help** for examples and **quit** to exit.

## Try observing a change

Run **running**, open a desktop application yourself, and ask **What is running?**
Compare the process names. Linux can shorten names, and one app may use many
processes or reuse an existing one. **changes** instead compares desktop launcher
names against the initial scan, so opening a window alone won't change that list.

## How it works

main.py matches keywords and calls read-only functions in discovery.py.
The startup launcher set lives in memory until exit. There is no language model,
persistent training, network service, prompt log or command execution.
Results describe the environment running Python. A remote interpreter or sandbox
can show a different environment from your desktop.

Desktop discovery reads XDG and common Flatpak launcher directories. It skips
Hidden and NoDisplay entries, uses default names and merges duplicate names.
Launchers can be stale. This is a partial inventory, not a package database.
Tool detection checks a short list on PATH. GPU detection uses the NVIDIA
driver's proc files. Unknown fields mean the data was unavailable.
Review output before sharing it because app and process names can be personal.
