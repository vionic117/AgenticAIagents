"""Local supervised classifier. Only explicit teaching writes training data."""
from pathlib import Path
import re
from inspect import signature
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits


def normalize(text):
    return " ".join(text.casefold().split()).rstrip("?.!")


def load(filename):
    rows = {}
    for line in Path(__file__).with_name(filename).read_text(encoding="utf8").splitlines():
        label, *phrases = line.split("|")
        for phrase in phrases:
            key = normalize(phrase)
            if key in rows:
                raise ValueError("Duplicate phrase: " + key)
            rows[key] = label
    return rows


# Keep the same regularization strength across sklearn versions.
REGULARIZATION = {"alpha": 1 / 6} if "alpha" in signature(LogisticRegression).parameters else {"C": 6}

SEEDS = load("data.txt")
LABELS = sorted(set(SEEDS.values()))


class Model:
    def __init__(self, db):
        self.db = db
        db.execute("CREATE TABLE IF NOT EXISTS examples(phrase TEXT PRIMARY KEY, intent TEXT)")
        self.fit()

    def fit(self):
        self.custom = dict(self.db.execute("SELECT phrase,intent FROM examples"))
        rows = SEEDS | self.custom
        features = FeatureUnion([
            ("words", TfidfVectorizer(ngram_range=(1, 2), stop_words="english")),
            ("chars", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))),
        ])
        self.pipeline = Pipeline([("features", features),
                                  ("classifier", LogisticRegression(max_iter=400, class_weight="balanced", **REGULARIZATION))])
        with threadpool_limits(limits=1):
            self.pipeline.fit(list(rows), list(rows.values()))

    def scores(self, phrase):
        probs = self.pipeline.predict_proba([normalize(phrase)])[0]
        return sorted(zip(self.pipeline.classes_, probs), key=lambda pair: -pair[1])

    def predict(self, phrase):
        (first, score), (_, second) = self.scores(phrase)[:2]
        if score < .32 or score - second < .12:
            return None
        return first

    def update(self, phrase, label=None):
        key = normalize(phrase)
        if not 2 <= len(key) <= 240 or not re.search(r"\w", key):
            return "Use a phrase of 2–240 characters."
        with self.db:
            if label is None:
                if key not in self.custom:
                    return "No saved example for that phrase."
                self.db.execute("DELETE FROM examples WHERE phrase=?", (key,))
            elif label in LABELS:
                self.db.execute("INSERT OR REPLACE INTO examples VALUES (?,?)", (key, label))
            else:
                return "Choose an intent from: " + ", ".join(LABELS)
        self.fit()
        return ("Saved" if label else "Forgotten") + ". Retrained with " + str(len(SEEDS | self.custom)) + " examples."


def guard(question):
    """Keep common action requests out of the inventory classifier."""
    if re.match(r"^(?:(?:can|could|would) you )?(?:please )?(?:start|launch|open|delete|remove|install|run|shutdown|reboot|close|kill)\b", normalize(question)):
        return "unknown"
    return None
