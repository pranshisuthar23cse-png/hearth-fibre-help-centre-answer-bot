import streamlit as st
import pandas as pd
from answer_bot import HelpCentreBot

st.set_page_config(page_title="Hearth Fibre Answer Bot", page_icon="📶", layout="wide")
st.title("📶 Hearth Fibre — Help Centre Answer Bot")
st.caption("Answers are grounded in the 40 supplied help-centre articles. Unsupported requests are not guessed.")
bot = HelpCentreBot()

tab1, tab2 = st.tabs(["Ask a question", "Run the 60-question evaluation"])
with tab1:
    question = st.text_input("Customer question", placeholder="e.g. How much is the Plus plan?")
    if st.button("Get answer", type="primary") and question:
        result = bot.ask(question)
        st.write(result["answer"])
        st.caption("Source article(s): " + (result["article_ids"] or "No supporting article found"))
with tab2:
    if st.button("Generate answers.csv", type="primary"):
        rows = bot.run_batch()
        df = pd.DataFrame(rows)
        st.success(f"Processed {len(df)} questions. {sum(df.article_ids.ne(''))} have article citations; {sum(df.article_ids.eq(''))} are not covered.")
        st.dataframe(df, use_container_width=True)
        st.download_button("Download answers.csv", df.to_csv(index=False).encode("utf-8"), "answers.csv", "text/csv")
