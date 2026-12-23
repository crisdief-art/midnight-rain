"""Troca o nome antigo por Midnight Rain 777 na bio, nos videos e nas playlists."""
import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

VELHO, NOVO = "Midnight Rain Studio", "Midnight Rain 777"
cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
yt = build("youtube", "v3", credentials=cred)

canal = yt.channels().list(part="brandingSettings,contentDetails", mine=True).execute()["items"][0]
marca = canal["brandingSettings"]["channel"]
marca["description"] = marca.get("description", "").replace(VELHO, NOVO)
corpo = {"id": canal["id"], "brandingSettings": {"channel": marca}}
if canal["brandingSettings"].get("image"):
    corpo["brandingSettings"]["image"] = canal["brandingSettings"]["image"]
yt.channels().update(part="brandingSettings", body=corpo).execute()
print("Bio atualizada")

envios = canal["contentDetails"]["relatedPlaylists"]["uploads"]
ids = [i["contentDetails"]["videoId"] for i in
       yt.playlistItems().list(part="contentDetails", playlistId=envios, maxResults=50).execute()["items"]]
for v in yt.videos().list(part="snippet", id=",".join(ids)).execute()["items"]:
    s = v["snippet"]
    if VELHO not in s.get("description", ""):
        continue
    novo = {k: s[k] for k in ("title", "categoryId", "tags", "defaultLanguage", "defaultAudioLanguage") if k in s}
    novo["description"] = s["description"].replace(VELHO, NOVO)
    yt.videos().update(part="snippet", body={"id": v["id"], "snippet": novo}).execute()
    print("Video atualizado:", v["id"])

for p in yt.playlists().list(part="snippet", mine=True, maxResults=50).execute()["items"]:
    s = p["snippet"]
    if VELHO not in s.get("description", ""):
        continue
    yt.playlists().update(part="snippet", body={"id": p["id"], "snippet": {
        "title": s["title"], "description": s["description"].replace(VELHO, NOVO)}}).execute()
    print("Playlist atualizada:", s["title"])
