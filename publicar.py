"""Gera o video de chuva do dia seguinte, envia ao YouTube e agenda para 16:00 (Brasilia)."""
import datetime as dt, os, subprocess, sys
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

if not all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")):
    print("Chaves do YouTube ainda nao configuradas. Nada a fazer.")
    sys.exit(0)

BRT = dt.timezone(dt.timedelta(hours=-3))
quando = (dt.datetime.now(BRT) + dt.timedelta(days=1)).replace(hour=16, minute=0, second=0, microsecond=0)
numero = quando.toordinal()
horas = os.environ.get("HORAS") or "10"

TITULOS = ["Gentle Rain for Deep Sleep", "Night Rain to Fall Asleep", "Soft Rain for a Quiet Mind",
           "Steady Rain for Restful Sleep", "Calm Rain for Peaceful Nights", "Midnight Rain for Deep Rest",
           "Rain Sounds to Drift Away"]
titulo = f"{TITULOS[numero % 7]} | 10 Hours, Black Screen | {quando:%b %d}"
descricao = """Let the rain carry you to sleep. Ten hours of rain sound, with a short amber countdown and then a black screen.

May you rest with ease and wake in peace. Good night.

Best enjoyed at a low, comfortable volume. The rain sound is digitally generated.

#rainsounds #sleepsounds #blackscreen"""

cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
yt = build("youtube", "v3", credentials=cred)

subprocess.run([sys.executable, "midnight_rain.py", "--horas", horas, "--seed", str(numero), "--saida", "video.mp4"], check=True)

req = yt.videos().insert(part="snippet,status", body={
    "snippet": {"title": titulo, "description": descricao, "categoryId": "22", "defaultLanguage": "en",
                "tags": ["rain sounds", "rain sounds for sleeping", "10 hours rain", "black screen rain", "sleep sounds"]},
    "status": dict({"privacyStatus": "private", "selfDeclaredMadeForKids": False},
                   **({"publishAt": quando.isoformat()} if float(horas) >= 10 else {}))},
    media_body=MediaFileUpload("video.mp4", mimetype="video/mp4", chunksize=16 * 1024 * 1024, resumable=True))
resposta = None
while resposta is None:
    _, resposta = req.next_chunk(num_retries=5)
print("Agendado:" if float(horas) >= 10 else "Teste enviado como PRIVADO:", titulo, "https://youtu.be/" + resposta["id"])
