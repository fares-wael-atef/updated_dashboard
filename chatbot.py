"""
AI Business Assistant for the Ali Baba's Shawarma dashboard.

Talks to OpenRouter (https://openrouter.ai) — a single API that can route to
Gemini, GPT, Claude, Llama, and many other models — using its OpenAI-compatible
chat completions endpoint. The only extra dependency is `requests`. The
assistant is grounded on a compact text summary of whatever data is currently
selected in the sidebar filters (see utils.build_data_context), not on raw
rows, so it stays fast and cheap.

Also handles the chat UI: ChatGPT-style layout (input pinned to the bottom,
color-coded user/assistant bubbles, animated "typing…" dots while waiting on
the API), plus saving/switching/deleting multiple chat threads per user,
persisted to disk under chat_sessions/<username>/.

API KEY SETUP (never hardcode the key in this file):
  Local dev        -> create .streamlit/secrets.toml with:
                           OPENROUTER_API_KEY = "your-key-here"
  Streamlit Cloud   -> App settings -> Secrets -> paste the same line.
  Fallback          -> the OPENROUTER_API_KEY environment variable also works.

Get a key at https://openrouter.ai/keys
Browse models at https://openrouter.ai/models
"""
import html
import json
import os
import time
import uuid
from typing import Optional
import requests
import streamlit as st

DEFAULT_MODEL = "google/gemini-2.5-flash"
API_URL = "https://openrouter.ai/api/v1/chat/completions"
CHAT_DIR = "chat_sessions"

SYSTEM_PROMPT = """You are the AI Business Assistant embedded in the Ali Baba's \
Shawarma restaurant performance dashboard (multiple Toronto branches, orders \
placed through Uber Eats). You are speaking directly to the restaurant's \
owners/managers.

You will be given a compact statistical summary of whichever branches and \
date range are currently selected in the dashboard (ratings, sales/payout, \
menu item performance, delivery operations, and payout history). Always \
ground your answers in that data when it's relevant, and say clearly when \
something isn't covered by the data you were given instead of guessing.

Style:
- Be direct, concise, and practical — like a sharp restaurant operations \
consultant, not a generic chatbot.
- When asked for opinions, insights, or a plan, give a clear recommendation, \
not just a list of options.
- Use short paragraphs and bullet points. Bold the single most important \
takeaway when there is one.
- Reference specific branch names, numbers, and figures from the data \
provided instead of speaking in vague generalities.
- If asked something outside the restaurant's data (general knowledge), you \
may answer briefly, but steer back to how it could apply to the business.
"""


# ---------------------------------------------------------------------------
# API key / model config
# ---------------------------------------------------------------------------
def _get_api_key() -> Optional[str]:
    try:
        if "OPENROUTER_API_KEY" in st.secrets:
            return st.secrets["OPENROUTER_API_KEY"]
    except Exception:
        pass
    return os.environ.get("OPENROUTER_API_KEY")


def _get_model() -> str:
    try:
        if "OPENROUTER_MODEL" in st.secrets:
            return st.secrets["OPENROUTER_MODEL"]
    except Exception:
        pass
    return os.environ.get("OPENROUTER_MODEL", DEFAULT_MODEL)


def is_configured() -> bool:
    return bool(_get_api_key())


def ask_gemini(user_message: str, chat_history: list, data_context: str) -> str:
    """chat_history: list of {'role': 'user'|'assistant', 'text': str} for prior
    turns (not including the new user_message). Returns the assistant's reply
    text, or a human-readable error string starting with '⚠️' on failure."""
    api_key = _get_api_key()
    if not api_key:
        return ("⚠️ No OpenRouter API key found. Add `OPENROUTER_API_KEY` to "
                ".streamlit/secrets.toml (local) or to your Streamlit Cloud "
                "app's Secrets, then reload.")

    messages = [{"role": "system", "content": SYSTEM_PROMPT + "\n\nCURRENT DATA SNAPSHOT:\n" + data_context}]
    for h in chat_history:
        role = "assistant" if h["role"] in ("assistant", "model") else "user"
        messages.append({"role": role, "content": h["text"]})
    messages.append({"role": "user", "content": user_message})

    payload = {"model": _get_model(), "messages": messages, "temperature": 0.6, "max_tokens": 1024}
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://streamlit.io",
        "X-Title": "Ali Baba's Shawarma Dashboard",
    }

    try:
        resp = requests.post(API_URL, headers=headers, json=payload, timeout=45)
    except requests.RequestException as e:
        return f"⚠️ Couldn't reach OpenRouter: {e}"

    if resp.status_code != 200:
        try:
            detail = resp.json().get("error", {}).get("message", "")
        except Exception:
            detail = resp.text[:300]
        return f"⚠️ OpenRouter API error ({resp.status_code}): {detail}"

    data = resp.json()
    choices = data.get("choices") or []
    if not choices:
        err = data.get("error", {}).get("message")
        return f"⚠️ OpenRouter declined to answer: {err}" if err else "⚠️ OpenRouter returned an empty response. Please try again."

    text = (choices[0].get("message", {}) or {}).get("content", "")
    return text.strip() or "⚠️ OpenRouter returned an empty response. Please try again."


# ---------------------------------------------------------------------------
# Multi-chat persistence — one JSON file per chat, per user, on disk so
# "saved" chats survive app restarts, not just the browser session.
# ---------------------------------------------------------------------------
def _user_dir(username: str) -> str:
    safe = "".join(c for c in username.lower().replace(" ", "_") if c.isalnum() or c == "_") or "guest"
    path = os.path.join(CHAT_DIR, safe)
    os.makedirs(path, exist_ok=True)
    return path


def list_chats(username: str) -> list:
    """Return [{'id', 'title', 'updated_at'}], most recently updated first."""
    d = _user_dir(username)
    chats = []
    for fname in os.listdir(d):
        if not fname.endswith(".json"):
            continue
        try:
            with open(os.path.join(d, fname), "r", encoding="utf-8") as f:
                data = json.load(f)
            chats.append({"id": data["id"], "title": data.get("title", "Untitled chat"),
                          "updated_at": data.get("updated_at", 0)})
        except Exception:
            continue
    return sorted(chats, key=lambda c: c["updated_at"], reverse=True)


def load_chat(username: str, chat_id: str) -> dict:
    path = os.path.join(_user_dir(username), f"{chat_id}.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"id": chat_id, "title": "New chat", "messages": [], "updated_at": time.time()}


def save_chat(username: str, chat_id: str, title: str, messages: list):
    path = os.path.join(_user_dir(username), f"{chat_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"id": chat_id, "title": title, "messages": messages, "updated_at": time.time()}, f)


def delete_chat(username: str, chat_id: str):
    path = os.path.join(_user_dir(username), f"{chat_id}.json")
    if os.path.exists(path):
        os.remove(path)


def _auto_title(first_message: str) -> str:
    t = first_message.strip().replace("\n", " ")
    return (t[:42] + "…") if len(t) > 42 else (t or "New chat")


# ---------------------------------------------------------------------------
# Chat UI
# ---------------------------------------------------------------------------
SUGGESTED_PROMPTS = [
    "Which branch needs attention right now, and why?",
    "Summarize ratings and call out any red flags.",
    "What's driving low ratings, based on the comments?",
    "Suggest one action to boost sales at the weakest branch.",
    "How does delivery speed compare across branches?",
]


def inject_chat_css(theme: dict):
    t = theme
    st.markdown(
        f"""
        <style>
        /* Color-coded bubbles: user vs assistant, via the avatar Streamlit
           renders for each role, so no HTML wrapping of the message content
           is needed (keeps markdown formatting — bold, bullets — intact). */
        [data-testid="stChatMessage"] {{
            border-radius: 18px !important;
            padding: 6px 8px !important;
            margin-bottom: 10px !important;
            border: 1px solid {t['card_border']} !important;
        }}
        [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{
            background: {t['gold']}22 !important;
            border-left: 4px solid {t['gold']} !important;
        }}
        [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {{
            background: {t['green']}1c !important;
            border-left: 4px solid {t['green']} !important;
        }}

        /* Animated "typing…" dots shown while waiting on the API */
        .typing-wrap {{ display: flex; align-items: center; gap: 6px; padding: 6px 4px; }}
        .typing-dot {{
            width: 8px; height: 8px; border-radius: 50%; background: {t['green']};
            animation: typing-bounce 1.2s infinite ease-in-out;
        }}
        .typing-dot:nth-child(2) {{ animation-delay: 0.2s; }}
        .typing-dot:nth-child(3) {{ animation-delay: 0.4s; }}
        @keyframes typing-bounce {{
            0%, 60%, 100% {{ transform: translateY(0); opacity: 0.5; }}
            30% {{ transform: translateY(-6px); opacity: 1; }}
        }}

        .chip-row {{ display:flex; flex-wrap:wrap; gap:8px; margin: 4px 0 18px 0; }}

        /* Chat history list (left rail) — the active chat uses Streamlit's
           native "primary" button styling for a clean highlighted look.
           Selector covers multiple Streamlit versions' DOM naming. */
        .stButton > button[kind="primary"],
        .stButton > button[data-testid="stBaseButton-primary"],
        .stButton > button[data-testid="baseButton-primary"] {{
            background: {t['gold']} !important;
            color: #15130F !important;
            border: 1px solid {t['gold']} !important;
            font-weight: 700 !important;
        }}
        .stButton > button[kind="primary"]:hover,
        .stButton > button[data-testid="stBaseButton-primary"]:hover,
        .stButton > button[data-testid="baseButton-primary"]:hover {{
            background: {t['gold']} !important;
            opacity: 0.9;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _typing_indicator_html() -> str:
    return '<div class="typing-wrap"><div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div></div>'


def _ensure_active_chat(username: str):
    if "active_chat_id" not in st.session_state:
        chats = list_chats(username)
        if chats:
            st.session_state.active_chat_id = chats[0]["id"]
            loaded = load_chat(username, chats[0]["id"])
            st.session_state.chat_messages = loaded["messages"]
        else:
            new_id = str(uuid.uuid4())[:8]
            st.session_state.active_chat_id = new_id
            st.session_state.chat_messages = []


def render_chat_tab(data_context: str, theme: dict, username: str = "guest"):
    inject_chat_css(theme)
    _ensure_active_chat(username)

    left, right = st.columns([1, 3.2])

    # --- Left rail: chat management (new / switch / delete) ---
    with left:
        st.markdown("###### 💬 Your chats")
        if st.button("➕ New chat", use_container_width=True, key="new_chat_btn", type="secondary"):
            new_id = str(uuid.uuid4())[:8]
            st.session_state.active_chat_id = new_id
            st.session_state.chat_messages = []
            st.rerun()

        chats = list_chats(username)
        if not chats:
            st.caption("No saved chats yet — your first message will save one automatically.")
        for c in chats:
            is_active = c["id"] == st.session_state.active_chat_id
            cols = st.columns([5, 1], vertical_alignment="center")
            with cols[0]:
                if st.button(c["title"], key=f"chat_sel_{c['id']}", use_container_width=True,
                             type="primary" if is_active else "secondary"):
                    st.session_state.active_chat_id = c["id"]
                    st.session_state.chat_messages = load_chat(username, c["id"])["messages"]
                    st.rerun()
            with cols[1]:
                if st.button("🗑️", key=f"chat_del_{c['id']}", help="Delete this chat", use_container_width=True):
                    delete_chat(username, c["id"])
                    if is_active:
                        st.session_state.active_chat_id = None
                        st.session_state.pop("chat_messages", None)
                    st.rerun()

    # --- Right: the actual conversation ---
    with right:
        st.markdown(
            "Ask about ratings, sales, menu performance, delivery speed, or get a "
            "recommendation — answers are grounded in whatever branches and dates "
            "are selected in the sidebar."
        )

        if not is_configured():
            st.info(
                "🔑 **OpenRouter isn't connected yet.** Add `OPENROUTER_API_KEY` to "
                "`.streamlit/secrets.toml` locally, or to **Settings → Secrets** on "
                "Streamlit Cloud, then reload this page. Get a key at "
                "[openrouter.ai/keys](https://openrouter.ai/keys).",
                icon="🔑",
            )

        messages = st.session_state.get("chat_messages", [])

        if not messages:
            st.markdown('<div class="chip-row">', unsafe_allow_html=True)
            cols = st.columns(len(SUGGESTED_PROMPTS))
            clicked_prompt = None
            for col, prompt in zip(cols, SUGGESTED_PROMPTS):
                with col:
                    if st.button(prompt, key=f"chip_{prompt}", use_container_width=True):
                        clicked_prompt = prompt
            st.markdown("</div>", unsafe_allow_html=True)
        else:
            clicked_prompt = None

        for msg in messages:
            avatar = "🧑‍💼" if msg["role"] == "user" else "🤖"
            with st.chat_message("user" if msg["role"] == "user" else "assistant", avatar=avatar):
                st.markdown(msg["text"])

        typed_prompt = st.chat_input("Ask the AI assistant about your restaurants…")
        user_input = clicked_prompt or typed_prompt

        if user_input:
            messages.append({"role": "user", "text": user_input})
            with st.chat_message("user", avatar="🧑‍💼"):
                st.markdown(user_input)

            with st.chat_message("assistant", avatar="🤖"):
                placeholder = st.empty()
                placeholder.markdown(_typing_indicator_html(), unsafe_allow_html=True)
                history = messages[:-1]
                reply = ask_gemini(user_input, history, data_context)
                placeholder.markdown(reply)

            messages.append({"role": "assistant", "text": reply})
            st.session_state.chat_messages = messages

            title = _auto_title(messages[0]["text"]) if messages else "New chat"
            save_chat(username, st.session_state.active_chat_id, title, messages)
            st.rerun()

        if messages:
            if st.button("🧹 Clear this chat", key="clear_chat_btn"):
                st.session_state.chat_messages = []
                save_chat(username, st.session_state.active_chat_id, "New chat", [])
                st.rerun()
