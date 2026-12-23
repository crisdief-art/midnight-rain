"""Aplica a faixa (banner) do canal, mantendo a bio."""
import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
yt = build("youtube", "v3", credentials=cred)

url = yt.channelBanners().insert(media_body=MediaFileUpload("faixa.jpg", mimetype="image/jpeg")).execute()["url"]
canal = yt.channels().list(part="brandingSettings", mine=True).execute()["items"][0]
marca = canal["brandingSettings"]["channel"]
yt.channels().update(part="brandingSettings", body={"id": canal["id"], "brandingSettings": {
    "channel": marca, "image": {"bannerExternalUrl": url}}}).execute()
print("Faixa aplicada")
