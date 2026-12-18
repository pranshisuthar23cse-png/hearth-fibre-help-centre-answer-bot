import csv
from pathlib import Path
from answer_bot import HelpCentreBot

def test_dataset():
    bot = HelpCentreBot()
    with (Path(__file__).parent / "answers.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 60
    assert len({r["id"] for r in rows}) == 60
    valid = {d["id"] for d in bot.docs}
    for row in rows:
        for aid in filter(None, row["article_ids"].split(";")):
            assert aid in valid, (row["id"], aid)
    assert sum(bool(r["article_ids"]) for r in rows) == 56
    assert sum(not r["article_ids"] for r in rows) == 4
    print("PASS: 60 questions, valid citations, 56 supported, 4 not covered.")

if __name__ == "__main__":
    test_dataset()
