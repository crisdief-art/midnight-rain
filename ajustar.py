"""Troca a capa de videos ja publicados pela classica (so a imagem; titulo, link e visualizacoes nao mudam)."""
import datetime as dt, os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
import midnight_rain as m

VIDEOS = {   # id: (som, dia da estreia, inicio do titulo)
    "Y0lQ1orf9uA": ("trovao", dt.date(2026, 12, 26), "THUNDERSTORM"),
    "dOQ78Q4ZnEE": ("verde", dt.date(2026, 12, 27), "GREEN NOISE"),
}

if __name__ == "__main__":
    cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
    yt = build("youtube", "v3", credentials=cred)
    achados = {v["id"]: v["snippet"]["title"] for v in yt.videos().list(part="snippet", id=",".join(VIDEOS)).execute()["items"]}
    for vid, (som, dia, titulo) in VIDEOS.items():
        if not achados.get(vid, "").startswith(titulo):
            raise SystemExit(f"Titulo inesperado em {vid}: {achados.get(vid)}")
    for vid, (som, dia, _) in VIDEOS.items():
        m.capa("capa.jpg", som, dia.toordinal())
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload("capa.jpg", mimetype="image/jpeg")).execute()
        print("Capa trocada:", achados[vid])
