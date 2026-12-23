"""So leitura: situacao do ultimo video enviado."""
import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
yt = build("youtube", "v3", credentials=cred)
v = yt.videos().list(part="snippet,status,processingDetails,contentDetails", id="BnXl3X7xuVc").execute()["items"]
if not v:
    print("VIDEO nao encontrado")
else:
    v = v[0]
    st = v["status"]
    print("VIDEO titulo:", v["snippet"]["title"])
    print("VIDEO privacidade:", st["privacyStatus"], "| envio:", st["uploadStatus"], "| motivo:", st.get("rejectionReason") or st.get("failureReason"))
    print("VIDEO processamento:", v.get("processingDetails", {}).get("processingStatus"), "| duracao:", v["contentDetails"].get("duration"))
