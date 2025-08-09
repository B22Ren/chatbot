import streamlit as st
import openai
import requests
import os
import yaml
import bcrypt
from dotenv import load_dotenv
from yaml.loader import SafeLoader


st.set_page_config(page_title="Crypto Sentiment Bot", layout="centered")
load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")
SERP_API_KEY   = os.getenv("SERPAPI_KEY")

def load_users(path="users.yaml"):
    if not os.path.exists(path):
        return {"usernames": {}}
    with open(path, "r") as f:
        return yaml.load(f, Loader=SafeLoader)

def save_users(data, path="users.yaml"):
    with open(path, "w") as f:
        yaml.dump(data, f, default_flow_style=False)

users_data = load_users()

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "username" not in st.session_state:
    st.session_state.username = None


with st.expander("📝 Register"):
    new_username = st.text_input("Choose a username")
    new_name     = st.text_input("Your name")
    new_password = st.text_input("Choose a password", type="password")
    new_email    = st.text_input("Email (optional)")

    if st.button("Register"):
        if new_username in users_data["usernames"]:
            st.warning("🚫 Username already exists!")
        elif not (new_username and new_password and new_name):
            st.warning("⚠️ Fill in all required fields.")
        else:
            hashed_pw = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt()).decode()
            users_data["usernames"][new_username] = {
                "name": new_name,
                "password": hashed_pw,
                "email": new_email or ""
            }
            save_users(users_data)
            st.success("✅ Registered! You can now log in.")


st.header("🔐 Login")
username = st.text_input("Username", key="login_username")
password = st.text_input("Password", type="password", key="login_password")

if st.button("Login"):
    user = users_data["usernames"].get(username)
    if user and bcrypt.checkpw(password.encode(), user["password"].encode()):
        st.session_state.authenticated = True
        st.session_state.username = username
        st.success(f"✅ Logged in as {user['name']}")
    else:
        st.error("Invalid username or password.")

if st.session_state.authenticated:
    if st.sidebar.button("🚪 Logout"):
        st.session_state.authenticated = False
        st.session_state.username = None
        st.success("Logged out successfully.")


if st.session_state.authenticated:
    st.title("🪙 Crypto Sentiment Chatbot")
    st.markdown(
        "Ask me how people feel about any cryptocurrency.<br>"
        "Example: *What’s the vibe around Solana?*",
        unsafe_allow_html=True,
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if not st.session_state.messages:
        st.info("👋 Start chatting with the bot!")


    def search_crypto_news(token: str) -> str:
        try:
            url = (
                f"https://serpapi.com/search.json?q={token}+crypto+news"
                f"&num=5&api_key={SERP_API_KEY}"
            )
            data = requests.get(url, timeout=20).json()
            snippets = [
                item["snippet"]
                for item in data.get("organic_results", [])
                if "snippet" in item
            ]
            return "\n\n".join(snippets) if snippets else "No relevant news found."
        except Exception as e:
            return f"Error fetching news: {e}"

    def analyze_sentiment(token: str, news: str) -> str:
        prompt = (
            f"You are a crypto‑analyst bot.\n"
            f"Given this news about **{token}**, "
            f"classify the overall sentiment (positive/negative/neutral) "
            f"and explain briefly in plain English.\n\n"
            f"News:\n\"\"\"\n{news}\n\"\"\""
        )
        resp = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt},
            ]
        )
        return resp.choices[0].message.content.strip()

    user_input = st.chat_input("Ask about a crypto project...")
    if user_input:
        st.chat_message("user").markdown(user_input)
        st.session_state.messages.append({"role": "user", "content": user_input})

        token = user_input.strip().split()[-1]
        news = search_crypto_news(token)
        sentiment = analyze_sentiment(token, news)

        st.chat_message("assistant").markdown(sentiment)
        st.session_state.messages.append({"role": "assistant", "content": sentiment})
