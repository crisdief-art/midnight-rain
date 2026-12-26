"""Troca so o banner do canal (banner.png), mantendo nome, bio e o resto. TRAVA: para tudo se a chave abrir outro canal."""
import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
TRAVA = "midnightrain"
e = {k: os.environ[k].strip() for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")}
yt = build("youtube", "v3", credentials=Credentials(None, refresh_token=e["YT_REFRESH_TOKEN"], client_id=e["YT_CLIENT_ID"], client_secret=e["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token"))
c = yt.channels().list(part="snippet,brandingSettings", mine=True).execute().get("items", []); nome = c[0]["snippet"]["title"] if c else "nenhum"
if TRAVA not in nome.lower().replace(" ", ""): raise SystemExit(f"A chave abre '{nome}', nao o canal certo. Nada foi alterado.")
url = yt.channelBanners().insert(media_body=MediaFileUpload("banner.png", mimetype="image/png")).execute()["url"]
yt.channels().update(part="brandingSettings", body={"id": c[0]["id"], "brandingSettings": {"channel": c[0]["brandingSettings"]["channel"], "image": {"bannerExternalUrl": url}}}).execute()
d = yt.channels().list(part="brandingSettings", mine=True).execute()["items"][0]["brandingSettings"]
print("Banner trocado em:", nome, "| bio mantida:", d["channel"].get("description") == c[0]["brandingSettings"]["channel"].get("description"), "| banner:", bool(d.get("image", {}).get("bannerExternalUrl")))
