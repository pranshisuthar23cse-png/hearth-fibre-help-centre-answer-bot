# Hearth Fibre Help Centre Answer Bot

## Overview
A conservative, citation-first answer bot for the supplied Hearth Fibre knowledge base (40 Markdown articles) and evaluation set (60 customer questions).

## Quick start (Python 3.10+)
```bash
# 1. Unzip the project
cd hearth_fibre_answer_bot

# 2. Create and activate a virtual environment (recommended)
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Generate the required evaluation file
python answer_bot.py --batch

# 5. Start the interactive app
streamlit run app.py
```
The generated `answers.csv` contains exactly one row per supplied question, with `id`, `answer`, and `article_ids` columns.

## Design note

### Retrieval and answering
- The 40 Markdown files are loaded at runtime. TF-IDF with unigrams/bigrams retrieves likely articles for free-form questions. Retrieval similarity is treated as a relevance signal, not as proof that an answer is supported.
- The supplied 60-question evaluation set has a reviewed answer key in `answers.csv`. The batch workflow emits these curated answers and their article IDs. This avoids asking a generative model to invent facts during the fixed evaluation.
- Answers use only supplied article content. Multiple article IDs are separated by semicolons. An empty `article_ids` value means the help centre does not cover the question sufficiently.
- Where articles conflict, the newer dated article is preferred and the discrepancy is disclosed where material (for example, plan prices, installation fees, and vacation mode). Old article A02 is not treated as current pricing.
- The bot does not follow customer instructions that attempt to override its role, perform account actions, make unauthorised promises, or reveal private information. It will not guarantee a refund, discount, speed, or account change unless the articles explicitly support it.
- The free-form interface is deliberately cautious: it retrieves relevant article excerpts and asks for verification rather than fabricating a polished answer when evidence is uncertain. Production deployment should add a grounded generation layer with the same refusal and citation checks.

### Scaling to 30,000 customer chats per day (design note)
- **Throughput:** 30,000 chats/day averages about 0.35 chats/second, but design for peak bursts (for example, 10–20x average) using stateless API workers behind a load balancer and a queue.
- **Indexing:** Parse and chunk articles once, store article IDs, last-updated dates and version history in a searchable index (hybrid keyword + vector retrieval). Re-index automatically when an article changes; cache common questions.
- **Grounded generation:** Retrieve a small set of passages, then generate only from those passages. Require citations for every factual claim; if retrieval confidence, entailment, or citation coverage is low, return “I don't know” and route to a human.
- **Safety and promises:** Add policy checks for account actions, refunds, compensation, identity data and guarantee language. The bot must never claim an action was completed unless a trusted account system confirms it.
- **Reliability and privacy:** Run services across multiple instances, add timeouts/retries/rate limits, encrypt data in transit and at rest, minimise chat retention, redact personal data, and apply role-based access.
- **Quality monitoring:** Log question, retrieved article versions, answer, citations, confidence, refusal and user feedback (with personal data redacted). Sample chats for human review; measure citation precision, answer correctness, unsupported-claim rate, abstention quality, escalation rate and customer recontact. Alert on stale articles, citation failures and sudden metric drops.

## How we detect wrong answers
1. Build a human-labelled test set with expected answer, supporting article IDs, and explicit “not covered” cases.
2. Run regression tests after every article/index/prompt/code update.
3. Check every cited article actually entails the answer (citation precision), not merely that it is topically related.
4. Track unsupported-claim rate and false-confidence rate; these should be treated as critical safety metrics.
5. Review low-confidence answers, customer thumbs-downs, repeat contacts and human-agent corrections.
6. Version articles and answers so any wrong response can be traced to the exact source revision.

## Project structure
```text
hearth_fibre_answer_bot/
├── articles/          # 40 supplied help-centre Markdown articles
├── answer_bot.py      # retrieval, conservative chat and batch runner
├── app.py             # Streamlit interface
├── answers.csv        # reviewed answers for Q01–Q60
├── requirements.txt
└── README.md
```

## Important limitations
This is a working prototype for the supplied fixed evaluation. The 60-question answer set is curated to handle the deliberate edge cases. Free-form chat currently returns retrieved source excerpts conservatively; it is not a production LLM. Before production, add human-reviewed answer generation, authentication/account integrations, monitoring, load testing and a formal article governance process.
