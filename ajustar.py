"""So leitura: mostra nome, endereco, bio, foto e faixa do canal."""
import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
yt = build("youtube", "v3", credentials=cred)
c = yt.channels().list(part="snippet,brandingSettings", mine=True).execute()["items"][0]
s = c["snippet"]
print("CANAL nome:", s.get("title"))
print("CANAL endereco:", s.get("customUrl"))
print("CANAL foto:", s["thumbnails"]["high"]["url"])
print("CANAL faixa:", "sim" if c["brandingSettings"].get("image", {}).get("bannerExternalUrl") else "nao")
print("CANAL bio:", s.get("description", "").splitlines()[:1])
