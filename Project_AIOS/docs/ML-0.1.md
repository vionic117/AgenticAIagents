# AAVA ML 0.1 • local supervised intent classification

This independent Linux project includes Preview 4 and the CPU fix. Run in this folder with a Python virtual environment.

    python -m pip install -r requirements.txt
    python -m unittest -v
    python evaluate.py
    python aava_ml.py

## First experiment

    mode developer
    predict What is under the heatsink?
    teach cpu What is under the heatsink?
    predict What is under the heatsink?
    predict Which chip is under my heatsink?
    What is under the heatsink?
    examples
    mode assistant

The first prediction should defer on a fresh database. Compare the cpu score before and after. A repeated phrase uses your exact saved label. The related question in predict tests generalization by the classifier alone. Restart and check examples to verify persistence. To undo, type:

    forget What is under the heatsink?

## How training works

The input X is a list of questions and the target y is one intent per question. data.txt uses one line per intent with pipe-separated examples. In intent_model.py, FeatureUnion combines TF-IDF word unigrams and bigrams with within-word character sequences of 3 to 5 characters. Logistic regression learns one score per class. The predicted label with the highest probability is accepted at 0.32 or higher with a lead of at least 0.12 over second place. These are provisional heuristics. Scores are uncalibrated and can be confidently wrong.

Type labels for the supported classes. cpu and gpu identify models, ram gives total capacity, disk reports free space on the home volume, os gives the distribution and system gives the full inventory. apps lists launcher names, running lists user process names and tools checks selected PATH entries. history lists AAVA snapshots, compare compares two launches and changes checks launchers during this session. unknown declines unsupported questions. Specific app names still use the existing rules and find command.

Use teach LABEL PHRASE to add or correct an example. A later label for the same normalized text overrides the previous label. Forgetting restores a seed label if present. Every edit and startup refits the pipeline on CPU. No model files are loaded. Neither the language model nor its weights are changed.

## Routing and storage

Assistant controls, direct commands, ask and find are reserved. Other questions use saved corrections first, then common action guards and deterministic rules, then the classifier. Uncertain predictions fall back to the old router with local Qwen3 on 127.0.0.1:11435. Only the prompt goes to Ollama. If offline, try a direct command. No application actions are available. In developer mode inspect [rule], [ML], [taught], [direct] or [Qwen] in the response header. predict inspects the statistical model only. A label cannot supply shell commands.

The existing ~/.local/state/aava/preferences.sqlite3 gains an examples table for explicitly taught normalized phrases and labels. Data is local and unencrypted. Avoid teaching secrets. examples displays the records. forget deletes a record logically. Resetting preferences leaves training examples intact. The existing ~/.local/state/aura/history.sqlite3 still records each launch and retains the latest 20 snapshots. To isolate all state, run HOME="$(mktemp -d)" python aava_ml.py (user launcher discovery will differ).

## Evaluation

evaluate.py uses an in-memory database, ignores personal examples and excludes Qwen. It compares static rules, the model and both together on 39 hand-written probes in heldout.txt. The confusion matrix rows show expected intents and columns show predictions. A deferred case is counted separately and counts against overall accuracy. first_run.txt captures the initial comparison. After inspecting errors we added an action guard and narrowed the process question rule. benchmark.txt is the rerun on the same probes, so it is a regression check. Neither report predicts accuracy on everyday requests. Use new, unseen phrases for independent validation. The offline tests simulate any necessary Qwen calls.
