"""Envia o teste de tela preta como NAO LISTADO."""
import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
c = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
yt = build("youtube", "v3", credentials=c)
r = yt.videos().insert(part="snippet,status", notifySubscribers=False, body={
    "snippet": {"title": "Black screen test (1-4)", "description": "Internal screen test.", "categoryId": "22"},
    "status": {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": False}},
    media_body=MediaFileUpload("teste-tela-preta.mp4", mimetype="video/mp4", resumable=True)).execute(num_retries=3)
print("Enviado:", r["status"]["privacyStatus"], "https://youtu.be/" + r["id"])
