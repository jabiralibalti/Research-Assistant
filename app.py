"""The web page (Streamlit)."""
import time

import streamlit as st

from agent import DEPTHS, research

st.set_page_config(page_title="Research Desk", page_icon="🔎", layout="centered")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:wght@600;800&display=swap');
h1, h2, h3 {font-family: 'Fraunces', Georgia, serif !important;}
.stApp {background: linear-gradient(#14213D 0 360px, #F7F9FC 360px);}
header[data-testid="stHeader"] {background: transparent;}
.block-container {padding-top: 3.5rem; max-width: 780px;}
.hero {text-align: center; color: #fff; min-height: 230px;}
.hero h1 {color: #fff; font-size: clamp(2.4rem, 8vw, 4rem); line-height: 1.1; margin: 0;}
.hero span {background: linear-gradient(transparent 68%, #2F4BE0 68%);}
.hero p {font-size: 1.1rem; color: #C9D3EE; margin: 1rem 0 0;}
[data-testid="stForm"] {background: #fff; border: 1px solid #DCE3F2; border-radius: 20px;
  padding: 1.6rem; box-shadow: 0 18px 40px rgba(20,33,61,.18);}
textarea {font-size: 1.05rem !important;}
.stButton button, .stDownloadButton button, .stFormSubmitButton button
  {min-height: 3rem; border-radius: 12px; font-weight: 600;}
.st-key-report {background: #fff; border-radius: 16px;}
</style>
<div class="hero"><h1><span>Research Desk</span></h1>
<p>Ask about any topic and get a clear report with links you can check.</p></div>""",
            unsafe_allow_html=True)


# Same topic asked again within 6 hours = no new API calls.
@st.cache_data(ttl=21600, max_entries=200, show_spinner=False)
def cached_research(topic, depth, _api_key):
    return research(topic, depth, _api_key)


def use_example():
    if st.session_state.example:
        st.session_state.topic = st.session_state.example


history = st.session_state.setdefault("history", [])

with st.form("ask"):
    topic = st.text_area("What do you want to research?", key="topic", max_chars=300,
                         placeholder="e.g. How is machine learning used in farming?")
    depth = st.segmented_control("Report length", list(DEPTHS), default="Standard")
    go = st.form_submit_button("Write my report", type="primary", use_container_width=True)

st.pills("Or try an example", ["AI in healthcare", "Future of Android development",
         "Solar energy in Pakistan"], key="example", on_change=use_example)

if go:
    topic = " ".join(topic.split())
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        api_key = ""
    wait = 30 - (time.time() - st.session_state.get("last_run", 0))
    if len(topic) < 4:
        st.warning("Please type a longer topic.")
    elif not api_key:
        print("GEMINI_API_KEY is missing from Streamlit secrets")
        st.error("The app is not set up yet. Please contact the owner.")
    elif wait > 0:
        st.info(f"Please wait {int(wait) + 1} seconds, then try again.")
    else:
        st.session_state.last_run = time.time()
        try:
            with st.status("Writing your report...") as status:
                st.write("Searching the web and reading results. This can take a minute or two.")
                result = cached_research(topic, depth or "Standard", api_key)
                status.update(label="Report ready", state="complete")
            history.insert(0, {"topic": topic, **result})
            del history[5:]
        except Exception as error:
            print("Research error:", repr(error))  # visible in Streamlit logs
            if "ALL_MODELS_BUSY" in str(error):
                st.error("The service is busy right now. Please try again later.")
            elif "SEARCH_FAILED" in str(error):
                st.error("Web search is not responding. Wait a minute and try again.")
            else:
                st.error("Something went wrong. Please try again.")

if history:
    st.subheader("Your reports")
    index = st.selectbox("Choose a report", range(len(history)), label_visibility="collapsed",
                         format_func=lambda i: history[i]["topic"])
    item = history[index]
    report_tab, source_tab = st.tabs(["Report", f"Sources ({len(item['sources'])})"])
    with report_tab:
        with st.container(border=True, key="report"):
            st.markdown(item["report"])
        st.download_button("Download report", item["report"], file_name="report.md",
                           mime="text/markdown", use_container_width=True, on_click="ignore")
    with source_tab:
        for url, title in item["sources"].items():
            st.link_button(title[:90], url, use_container_width=True)

st.caption("AI can make mistakes, so check the sources. Don't enter private information.")
