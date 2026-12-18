"""Evaluate only the shipped examples. No user data, Ollama or live system queries."""
import sqlite3
from contextlib import closing
from sklearn.metrics import classification_report, confusion_matrix
from intent_model import load, Model, SEEDS, LABELS, guard
from aava_hybrid import route

def main():
    test = load("heldout.txt")
    assert not test.keys() & SEEDS.keys()
    with closing(sqlite3.connect(":memory:")) as db:
        model = Model(db)
        expected = list(test.values())
        rules = [guard(x) or route(x) for x in test]
        ml = [model.predict(x) for x in test]
        hybrid = [r or m for r,m in zip(rules, ml)]
        print(len(SEEDS), "training prompts,", len(test), "held out")
        for name, outputs in [("Rules only", rules), ("ML only", ml), ("Rules + ML", hybrid)]:
            correct = sum(x == y for x,y in zip(outputs,expected))
            print(name, "correct", correct, "wrong", len(test)-correct-outputs.count(None),
                  "deferred", outputs.count(None))
        y = [label or "defer" for label in hybrid]
        print("Combined predictions before Ollama fallback")
        print(classification_report(expected, y, labels=LABELS, zero_division=0))
        print("Rows actual, columns predicted:", LABELS + ["defer"])
        print(confusion_matrix(expected, y, labels=LABELS+["defer"]))
        for prompt, prediction in zip(test, y):
            if prediction != test[prompt]:
                print(test[prompt], "→", prediction, "|", prompt)


if __name__ == "__main__":
    main()
