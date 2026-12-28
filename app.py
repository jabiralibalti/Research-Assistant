"""The web page (Streamlit)."""
import time

import streamlit as st

from agent import DEPTHS, research

st.set_page_config(page_title="Research Desk", page_icon="🔎", layout="centered")

st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:wght@600;800&display=swap');
h1, h2, h3 {font-family: 'Fraunces', Georgia, serif !important;}
.hero {padding: 1rem 0 .5rem;}
.hero h1 {font-size: clamp(2.2rem, 7vw, 3.6rem); line-height: 1.1; margin: 0;}
.hero span {background: linear-gradient(transparent 62%, #FFE066 62%);}
.hero p {font-size: 1.1rem; opacity: .75; margin-top: .8rem;}
.stButton button, .stDownloadButton button, .stFormSubmitButton button {min-height: 3rem; font-weight: 600;}
</style>
<div class="hero"><h1><span>Research Desk</span></h1>
<p>Type a topic. Get a report with links you can check.</p></div>""",
            unsafe_allow_html=True)


# Same topic asked again within 6 hours = no new API calls.
@st.cache_data(ttl=21600, max_entries=200, show_spinner=False)
def cached_research(topic, depth, _api_key):
    return research(topic, depth, _api_key)


def shared_key():
    try:
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return ""


with st.sidebar:
    st.header("Settings")
    own_key = st.text_input("Your Gemini API key (optional)", type="password",
                            help="Free from aistudio.google.com. Use it if the shared limit is full.")
    st.caption("Don't enter private information as a topic.")

history = st.session_state.setdefault("history", [])

example = st.pills("Try an example", [
    "AI in healthcare", "Future of Android development", "Solar energy in Pakistan"])

with st.form("ask"):
    topic = st.text_area("Research topic", value=example or "", max_chars=300,
                         placeholder="e.g. How is machine learning used in farming?")
    depth = st.radio("Report length", list(DEPTHS), index=1, horizontal=True)
    go = st.form_submit_button("Write my report", type="primary", use_container_width=True)

if go:
    topic = " ".join(topic.split())
    api_key = own_key.strip() or shared_key()
    wait = 30 - (time.time() - st.session_state.get("last_run", 0))
    if len(topic) < 4:
        st.warning("Please type a longer topic.")
    elif not api_key:
        st.error("No API key found. Add one in the sidebar.")
    elif wait > 0:
        st.info(f"Please wait {int(wait) + 1} seconds, then try again.")
    else:
        st.session_state.last_run = time.time()
        try:
            with st.spinner("Searching and writing. This can take a minute or two..."):
                result = cached_research(topic, depth, api_key)
            history.insert(0, {"topic": topic, **result})
            del history[5:]
        except Exception as error:
            print("Research error:", repr(error))  # visible in Streamlit logs
            if "ALL_MODELS_BUSY" in str(error):
                st.error("All free models are busy or at their limit. Try later or use your own key.")
            elif "SEARCH_FAILED" in str(error):
                st.error("Web search is not responding. Wait a minute and try again.")
            elif "API_KEY" in str(error).upper() or "API KEY" in str(error).upper():
                st.error("That API key was rejected. Check it and try again.")
            else:
                st.error("Something went wrong. Please try again. Details are in the app logs.")

if history:
    index = st.selectbox("Your reports", range(len(history)),
                         format_func=lambda i: history[i]["topic"])
    item = history[index]
    report_tab, source_tab = st.tabs(["Report", f"Sources ({len(item['sources'])})"])
    with report_tab:
        st.caption(f"Written with {item['model']}. AI can make mistakes, so check the sources.")
        with st.container(border=True):
            st.markdown(item["report"])
        st.download_button("Download report", item["report"], file_name="report.md",
                           mime="text/markdown", use_container_width=True, on_click="ignore")
    with source_tab:
        st.caption("Pages the agent found while searching.")
        for url, title in item["sources"].items():
            st.link_button(title[:90], url, use_container_width=True)
