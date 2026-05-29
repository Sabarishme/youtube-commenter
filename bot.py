import os
import re
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import pickle

SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]
CLIENT_SECRETS = "client_secrets.json"
TOKEN_FILE = "token.pickle"

def authenticate():
    creds = None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "rb") as f:
            creds = pickle.load(f)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "wb") as f:
            pickle.dump(creds, f)
    return creds

def get_video_id(url):
    match = re.search(r"v=([a-zA-Z0-9_-]+)", url)
    if match:
        return match.group(1)
    return None

def get_live_chat_id(youtube, video_id):
    response = youtube.videos().list(
        part="liveStreamingDetails",
        id=video_id
    ).execute()
    items = response.get("items", [])
    if not items:
        print("❌ Video not found.")
        return None
    details = items[0].get("liveStreamingDetails", {})
    chat_id = details.get("activeLiveChatId")
    if not chat_id:
        print("❌ No active live chat found. Is the stream live?")
    return chat_id

def post_comment(youtube, live_chat_id, message):
    youtube.liveChatMessages().insert(
        part="snippet",
        body={
            "snippet": {
                "liveChatId": live_chat_id,
                "type": "textMessageEvent",
                "textMessageDetails": {
                    "messageText": message
                }
            }
        }
    ).execute()
    print(f"✅ Posted: {message}")

def main():
    print("🔐 Authenticating...")
    creds = authenticate()
    youtube = build("youtube", "v3", credentials=creds)

    url = input("\n📺 Paste YouTube live URL: ").strip()
    video_id = get_video_id(url)
    if not video_id:
        print("❌ Invalid URL")
        return

    print("🔍 Fetching live chat ID...")
    live_chat_id = get_live_chat_id(youtube, video_id)
    if not live_chat_id:
        return

    print("\n✅ Live chat connected! Type your comments below.")
    print("Type 'exit' to quit.\n")

    while True:
        comment = input("💬 You: ").strip()
        if comment.lower() == "exit":
            print("👋 Bye!")
            break
        if comment:
            post_comment(youtube, live_chat_id, comment)

if __name__ == "__main__":
    main()