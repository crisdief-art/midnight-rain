"""Aplica o banner do canal King Bale, mantendo nome, bio e o resto. Nao toca no Midnight Rain."""
import os, sys
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

CANAL = "UCM8A96aqq63IM1LL4oQ68iQ"  # @kingbaleofc
chave = (os.environ.get("YT_REFRESH_TOKEN_KINGBALE") or "").strip()
if not chave:
    print("Chave YT_REFRESH_TOKEN_KINGBALE ainda nao configurada. Nada a fazer.")
    sys.exit(0)
cred = Credentials(None, refresh_token=chave, client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
yt = build("youtube", "v3", credentials=cred)
itens = yt.channels().list(part="snippet,brandingSettings", mine=True).execute().get("items", [])
if not itens or itens[0]["id"] != CANAL:
    nome = itens[0]["snippet"]["title"] if itens else "nenhum canal"
    sys.exit(f"A chave abre '{nome}', nao o King Bale. Nada foi alterado.")
marca = itens[0]["brandingSettings"]["channel"]
url = yt.channelBanners().insert(
    media_body=MediaFileUpload(os.path.join(os.path.dirname(os.path.abspath(__file__)), "banner.jpg"),
                               mimetype="image/jpeg")).execute()["url"]
yt.channels().update(part="brandingSettings", body={"id": CANAL, "brandingSettings": {
    "channel": marca, "image": {"bannerExternalUrl": url}}}).execute()
print("Banner do King Bale aplicado")
