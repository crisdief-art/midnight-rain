"""So leitura: videos do canal."""
import os, sys
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
sys.path.insert(0, ".")
from playlists import paginas
c = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
yt = build("youtube", "v3", credentials=c)
up = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
ids = [i["contentDetails"]["videoId"] for i in paginas(yt.playlistItems(), part="contentDetails", playlistId=up)]
for n in range(0, len(ids), 50):
    for v in yt.videos().list(part="snippet,status,statistics,contentDetails", id=",".join(ids[n:n+50])).execute()["items"]:
        print("CANAL", v["id"], v["status"]["privacyStatus"], v["status"].get("publishAt", "-"), v["contentDetails"].get("duration"), "views", v["statistics"].get("viewCount"), "|", v["snippet"]["title"])
