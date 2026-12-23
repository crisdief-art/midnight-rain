"""Gera um video de 10 horas, envia ao YouTube e publica (lote) ou agenda para 16:00 (diario)."""
import datetime as dt, os, subprocess, sys
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# titulo, abertura da descricao, texto, tags
SONS = {
 "chuva": ("GENTLE RAIN 10 Hours 🌧️ Black Screen | Fall Asleep Fast & Stay Relaxed",
   "Soft rain, a quiet mind, a long night. 🌧️",
   "Let steady gentle rain wash the day away while you sleep, read or study.", ["rain sounds", "rain for sleeping", "gentle rain"]),
 "trovao": ("THUNDERSTORM 10 Hours ⛈️ Black Screen | Rain & Distant Thunder for Deep Sleep",
   "Stay warm inside while the storm rolls by. ⛈️",
   "Steady rain with soft, distant thunder for a cozy night in.", ["thunderstorm sounds", "rain and thunder", "storm for sleeping"]),
 "marrom": ("BROWN NOISE 10 Hours 🤎 Black Screen | Deep Sleep, Focus & Quiet Mind",
   "Deep, warm and heavy, like a blanket of sound. 🤎",
   "Low rumbling brown noise helps cover distractions while you sleep or focus.", ["brown noise", "brown noise for sleep", "brown noise focus"]),
 "rosa": ("PINK NOISE 10 Hours 🌸 Black Screen | Soft Balanced Sound for Sleep",
   "Softer than white noise, brighter than brown. 🌸",
   "Smooth pink noise for a calm bedroom, a study session or a noisy street.", ["pink noise", "pink noise for sleep", "noise masking"]),
 "mar": ("OCEAN WAVES 10 Hours 🌊 Black Screen | Night Sea Sounds for Deep Sleep",
   "Close your eyes and drift out with the tide. 🌊",
   "Slow waves rise and fall through the whole night.", ["ocean waves", "ocean sounds for sleeping", "sea waves"]),
 "f432": ("432 Hz 10 Hours ✨ Black Screen | Calm Ambient Tone for Sleep & Meditation",
   "One soft tone. A still room. A slower breath. ✨",
   "A gentle 432 Hz ambient drone for winding down, meditating or falling asleep.", ["432 hz", "432hz sleep", "meditation music"]),
 "violeta": ("VIOLET NOISE 10 Hours 💜 Black Screen | Deep Sleep, Focus & Sound Masking",
   "Shut the world out with pure violet noise. 💜",
   "A bright, crisp curtain of sound that helps mask distractions. It sounds sharp, so keep the volume low.", ["violet noise", "purple noise", "noise masking"]),
}
RODIZIO = ["chuva", "marrom", "mar", "trovao", "rosa", "f432", "violeta"]
ESTREIA_DIARIA = dt.date(2026, 12, 24)

def descricao(som):
    _, gancho, texto, _ = SONS[som]
    return f"""🖤 BLACK SCREEN after 1:30 | 10 HOURS 🖤

{gancho}
{texto}

⏳ 1:30 amber countdown, then a BLACK SCREEN all night long
🎧 Best enjoyed at a low, comfortable volume

✨ May you rest with ease and wake in peace. Good night.

🔔 Subscribe to Midnight Rain Studio for a new sleep sound every day.

This is relaxation audio, not a medical treatment. The sound is digitally generated.

#blackscreen #sleepsounds #10hours"""

def main():
    if not all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")):
        print("Chaves do YouTube ainda nao configuradas. Nada a fazer.")
        return
    BRT = dt.timezone(dt.timedelta(hours=-3))
    agora = dt.datetime.now(BRT)
    quando = agora.replace(hour=16, minute=0, second=0, microsecond=0)
    if quando < agora + dt.timedelta(minutes=30):
        quando += dt.timedelta(days=1)
    horas = os.environ.get("HORAS") or "10"
    publico = os.environ.get("MODO") == "publico"
    som = os.environ.get("SOM") or RODIZIO[(quando.date() - ESTREIA_DIARIA).days % len(RODIZIO)]
    titulo, _, _, tags = SONS[som]
    if not publico:
        titulo = f"{titulo[:90]} | {quando:%b %d}"
    cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
    yt = build("youtube", "v3", credentials=cred)
    subprocess.run([sys.executable, "midnight_rain.py", "--horas", horas, "--seed", str(quando.toordinal()),
                    "--som", som, "--saida", "video.mp4", "--capa", "capa.jpg"], check=True)
    agendar = not publico and float(horas) >= 10
    status = {"privacyStatus": "public" if publico else "private", "selfDeclaredMadeForKids": False}
    if agendar:
        status["publishAt"] = quando.isoformat()
    req = yt.videos().insert(part="snippet,status", body={
        "snippet": {"title": titulo[:100], "description": descricao(som), "categoryId": "22", "defaultLanguage": "en",
                    "tags": tags + ["black screen", "sleep sounds", "10 hours", "midnight rain studio"]},
        "status": status},
        media_body=MediaFileUpload("video.mp4", mimetype="video/mp4", chunksize=16 * 1024 * 1024, resumable=True))
    resposta = None
    while resposta is None:
        _, resposta = req.next_chunk(num_retries=5)
    try:
        yt.thumbnails().set(videoId=resposta["id"], media_body=MediaFileUpload("capa.jpg", mimetype="image/jpeg")).execute()
        print("Miniatura enviada")
    except Exception as e:
        print("Miniatura nao enviada:", e)
    try:
        import playlists
        playlists.adicionar(yt, som, resposta["id"])
    except Exception as e:
        print("Playlist nao atualizada:", e)
    print("Publicado:" if publico else "Agendado:" if agendar else "Teste privado:", titulo, "https://youtu.be/" + resposta["id"])

if __name__ == "__main__":
    main()
