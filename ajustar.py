"""Ajuste unico: marca a Delta antiga como mista e grava a bio do canal."""
import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
import publicar, midnight_rain

BIO = """🌧️ Midnight Rain Studio | Sounds made for sleep.

Rain, noise colors, ocean waves, night nature, calm tones and Binaural Sync.

🖤 10 hours per video: a 1:30 amber countdown, then a BLACK SCREEN all night. No talking.
🎧 Binaural titles tell you the version: PURE (only two tones) or + Soft Noise. Use stereo headphones.
🔔 A new sleep sound every day.

May you rest with ease and wake in peace. Good night.

All sounds are digitally generated for relaxation. They are not a medical treatment."""

cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
yt = build("youtube", "v3", credentials=cred)

video = "XE_cMxoXRA0"
sn = yt.videos().list(part="snippet", id=video).execute()["items"][0]["snippet"]
titulo = publicar.SONS["delta_mix"][0]
yt.videos().update(part="snippet", body={"id": video, "snippet": {
    "title": titulo, "description": publicar.descricao("delta_mix"), "categoryId": sn["categoryId"],
    "tags": publicar.SONS["delta_mix"][3] + ["black screen", "sleep sounds", "10 hours"], "defaultLanguage": "en"}}).execute()
print("Titulo atualizado:", titulo)
midnight_rain.capa("capa.jpg", "delta_mix", 1)
yt.thumbnails().set(videoId=video, media_body=MediaFileUpload("capa.jpg", mimetype="image/jpeg")).execute()
print("Miniatura atualizada")

canal = yt.channels().list(part="brandingSettings", mine=True).execute()["items"][0]
marca = canal["brandingSettings"]["channel"]
marca["description"] = BIO
yt.channels().update(part="brandingSettings", body={"id": canal["id"], "brandingSettings": {"channel": marca}}).execute()
print("Bio gravada")
