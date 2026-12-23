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
descricao = """BLACK SCREEN after a 1:30 countdown. Let the rain carry you to sleep. Ten hours of rain sound, with a short amber countdown and then a black screen.

May you rest with ease and wake in peace. Good night.

Best enjoyed at a low, comfortable volume. The rain sound is digitally generated.

#rainsounds #sleepsounds #blackscreen"""

som = os.environ.get("SOM") or "chuva"
publico = os.environ.get("MODO") == "publico"
tags = ["rain sounds", "rain sounds for sleeping", "10 hours rain", "black screen rain", "sleep sounds"]
if som == "violeta":
    titulo = "VIOLET NOISE 10 Hours 💜 Black Screen | Deep Sleep, Focus & Sound Masking"
    descricao = """🖤 BLACK SCREEN after 1:30 | 10 HOURS 🖤

💜 SHUT THE WORLD OUT. Press play and let pure VIOLET NOISE cover the night. 🌙

Bright, crisp and steady for 10 full hours: a high-frequency curtain of sound that helps mask distracting noises while you sleep, study, read or work.

⏳ 1:30 amber countdown
🖤 Then a BLACK SCREEN all night long
🔁 Steady sound, no music, no talking

🎧 Violet noise sounds sharp. Start at a LOW volume and keep it comfortable.
This is relaxation audio, not a medical treatment. The sound is digitally generated.

✨ May you rest with ease and wake in peace. Good night.

🔔 Subscribe to Midnight Rain Studio for a new sleep sound every day.

#violetnoise #blackscreen #sleepsounds"""
    tags = ["violet noise", "violet noise 10 hours", "purple noise", "black screen", "sleep sounds",
            "noise masking", "focus sounds", "study noise", "10 hours", "midnight rain studio"]

cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
yt = build("youtube", "v3", credentials=cred)

subprocess.run([sys.executable, "midnight_rain.py", "--horas", horas, "--seed", str(numero), "--saida", "video.mp4",
                "--som", som, "--capa", "capa.jpg"], check=True)

req = yt.videos().insert(part="snippet,status", body={
    "snippet": {"title": titulo, "description": descricao, "categoryId": "22", "defaultLanguage": "en",
                "tags": tags},
    "status": dict({"privacyStatus": "public" if publico else "private", "selfDeclaredMadeForKids": False},
                   **({"publishAt": quando.isoformat()} if float(horas) >= 10 and not publico else {}))},
    media_body=MediaFileUpload("video.mp4", mimetype="video/mp4", chunksize=16 * 1024 * 1024, resumable=True))
resposta = None
while resposta is None:
    _, resposta = req.next_chunk(num_retries=5)
if os.path.exists("capa.jpg"):
    try:
        yt.thumbnails().set(videoId=resposta["id"], media_body=MediaFileUpload("capa.jpg", mimetype="image/jpeg")).execute()
        print("Miniatura enviada")
    except Exception as e:
        print("Miniatura nao enviada:", e)
print("Publicado:" if publico else "Agendado:" if float(horas) >= 10 else "Teste enviado como PRIVADO:", titulo, "https://youtu.be/" + resposta["id"])
