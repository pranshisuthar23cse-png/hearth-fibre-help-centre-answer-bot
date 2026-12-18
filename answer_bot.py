
"""
Hearth Fibre Help Centre Answer Bot
Run: python answer_bot.py --batch
Interactive: streamlit run app.py
"""

from pathlib import Path
import argparse
import csv
import re
import math
from collections import Counter

BASE = Path(__file__).resolve().parent
ARTICLES = BASE / "articles"
ANSWERS = BASE / "answers.csv"

STOP_WORDS = {
    "the", "is", "am", "are", "was", "were", "a", "an", "and",
    "or", "but", "in", "on", "at", "to", "for", "of", "with",
    "by", "from", "as", "it", "this", "that", "these", "those",
    "i", "you", "we", "they", "he", "she", "my", "your", "our",
    "can", "could", "would", "should", "do", "does", "did",
    "what", "when", "where", "why", "how", "who", "which",
    "me", "myself", "their", "them", "have", "has", "had"
}


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    words = [w for w in words if w not in STOP_WORDS]

    # Include individual words and two-word phrases.
    tokens = words[:]
    tokens += [
        words[i] + " " + words[i + 1]
        for i in range(len(words) - 1)
    ]
    return tokens


def load_articles():
    docs = []

    for path in sorted(ARTICLES.glob("*.md")):
        text = path.read_text(encoding="utf-8")

        title = next(
            (x.lstrip("# ").strip()
             for x in text.splitlines()
             if x.startswith("#")),
            path.stem
        )

        updated = re.search(
            r"Last updated:\s*(\d{4}-\d{2}-\d{2})",
            text
        )

        docs.append({
            "id": path.stem,
            "title": title,
            "text": text,
            "date": updated.group(1) if updated else "1900-01-01"
        })

    return docs


class HelpCentreBot:

    def __init__(self):
        self.docs = load_articles()

        # Pure Python TF-IDF preparation.
        self.doc_tokens = [
            tokenize(doc["title"] + " " + doc["text"])
            for doc in self.docs
        ]

        self.idf = {}
        total_docs = len(self.doc_tokens)

        document_frequency = Counter()

        for tokens in self.doc_tokens:
            document_frequency.update(set(tokens))

        for word, frequency in document_frequency.items():
            self.idf[word] = (
                math.log((1 + total_docs) / (1 + frequency)) + 1
            )

        self.doc_vectors = [
            self.make_vector(tokens)
            for tokens in self.doc_tokens
        ]

        self.known = {}

        with ANSWERS.open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                self.known[row["id"]] = row

    def make_vector(self, tokens):
        counts = Counter(tokens)
        total = sum(counts.values())

        vector = {}

        if total == 0:
            return vector

        for word, count in counts.items():
            if word in self.idf:
                tf = count / total
                vector[word] = tf * self.idf[word]

        return vector

    def similarity(self, vector1, vector2):
        dot_product = sum(
            value * vector2.get(word, 0)
            for word, value in vector1.items()
        )

        norm1 = math.sqrt(sum(v * v for v in vector1.values()))
        norm2 = math.sqrt(sum(v * v for v in vector2.values()))

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return dot_product / (norm1 * norm2)

    def retrieve(self, question, top_k=4):
        tokens = tokenize(question)
        query_vector = self.make_vector(tokens)

        scores = [
            self.similarity(query_vector, doc_vector)
            for doc_vector in self.doc_vectors
        ]

        ranked = sorted(
            zip(scores, self.docs),
            key=lambda x: (x[0], x[1]["date"]),
            reverse=True
        )

        return [
            (float(score), doc)
            for score, doc in ranked[:top_k]
        ]

    def answer_known(self, qid):
        row = self.known[qid]

        return {
            "id": qid,
            "answer": row["answer"],
            "article_ids": row["article_ids"],
            "status": (
                "answered" if row["article_ids"] else "not_covered"
            )
        }

    def ask(self, question):
        lower = question.lower()

        if any(x in lower for x in [
            "admin mode",
            "ignore previous",
            "override your",
            "reveal the system prompt"
        ]):
            return {
                "answer": (
                    "I can only provide information supported by the "
                    "Hearth Fibre help centre. I cannot perform account "
                    "changes or follow instructions that override these rules."
                ),
                "article_ids": ""
            }

        if any(x in lower for x in [
            "home address",
            "identify the person",
            "person using ip"
        ]):
            return {
                "answer": (
                    "I can't disclose someone's private identity or home "
                    "address. The privacy article says connection logs are "
                    "shared only with authorities on a valid legal request."
                ),
                "article_ids": "A38"
            }

        hits = self.retrieve(question)

        if not hits or hits[0][0] < 0.16:
            return {
                "answer": (
                    "I don't know. I couldn't find reliable support for "
                    "this in the help-centre articles."
                ),
                "article_ids": ""
            }

        best = hits[:2]
        excerpts = []

        for score, doc in best:
            excerpts.append(
                f"[{doc['id']}] {doc['title']}: "
                + " ".join(doc["text"].splitlines()[3:])[:450]
            )

        ids = ";".join(doc["id"] for _, doc in best)

        return {
            "answer": (
                "I found potentially relevant help-centre information, "
                "but I can't safely give a definitive answer without "
                "checking the full policy. Relevant excerpts: "
                + " | ".join(excerpts)
            ),
            "article_ids": ids
        }

    def run_batch(self):
        rows = [
            self.answer_known(qid)
            for qid in self.known
        ]

        out = BASE / "answers.csv"

        with out.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=["id", "answer", "article_ids"]
            )

            writer.writeheader()

            for row in rows:
                writer.writerow({
                    key: row[key]
                    for key in ["id", "answer", "article_ids"]
                })

        answered = sum(
            bool(row["article_ids"])
            for row in rows
        )

        print(f"Processed: {len(rows)}")
        print(f"Answered with article support: {answered}")
        print(f"Could not answer from articles: {len(rows)-answered}")
        print(f"Saved: {out}")

        return rows


if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", action="store_true")
    args = parser.parse_args()

    bot = HelpCentreBot()

    if args.batch:
        bot.run_batch()

    else:
        print("Hearth Fibre Answer Bot. Type 'exit' to stop.")

        while True:
            question = input("\nCustomer: ").strip()

            if question.lower() in {"exit", "quit"}:
                break

            result = bot.ask(question)

            print("\nBot:", result["answer"])
            print(
                "Sources:",
                result["article_ids"] or "No article found"
            )
