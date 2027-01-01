"""Uma playlist por som. Rodando sozinho, organiza os videos ja publicados."""
import os, re, time
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

PLAYLISTS = {   # playlist: (inicios de titulo, nome)
    "chuva":   (("GENTLE RAIN", "RAIN ON A TENT", "RAIN IN A CAR", "FOREST RAIN"), "Gentle Rain Sounds 🌧️ 10 Hours Black Screen"),
    "trovao":  (("THUNDERSTORM", "DISTANT THUNDER"), "Thunderstorm Sounds ⛈️ 10 Hours Black Screen"),
    "tempestade": (("HEAVY STORM",), "Heavy Storm Sounds 🌩️ 10 Hours Black Screen"),
    "chuvaforte": (("HEAVY RAIN",), "Heavy Rain Sounds 🌧️ 10 Hours Black Screen"),
    "chuvavento": (("WINDY RAIN",), "Rain and Wind Sounds 🌬️ 10 Hours Black Screen"),
    "nevasca": (("ARCTIC BLIZZARD", "SNOW STORM"), "Blizzard & Snow Storm Sounds ❄️ 10 Hours Black Screen"),
    "marrom":  (("BROWN NOISE",),  "Brown Noise 🤎 10 Hours Black Screen"),
    "rosa":    (("PINK NOISE",),   "Pink Noise 🌸 10 Hours Black Screen"),
    "mar":     (("OCEAN WAVES",),  "Ocean Waves 🌊 10 Hours Black Screen"),
    "f432":    (("432 Hz",),       "432 Hz Calm Tones ✨ 10 Hours Black Screen"),
    "violeta": (("VIOLET NOISE",), "Violet Noise 💜 10 Hours Black Screen"),
    "lareira": (("COZY FIREPLACE",), "Fireplace Sounds 🔥 10 Hours Black Screen"),
    "riacho":  (("FOREST STREAM",), "Stream Sounds 🏞️ 10 Hours Black Screen"),
    "janela":  (("RAIN ON WINDOW",), "Rain on Window 🪟 10 Hours Black Screen"),
    "aviao":   (("AIRPLANE CABIN",), "Airplane Cabin Noise ✈️ 10 Hours Black Screen"),
    "coracao": (("CALM HEARTBEAT",), "Heartbeat Sounds ❤️ 10 Hours Black Screen"),
    "verde":   (("GREEN NOISE",),  "Green Noise 💚 10 Hours Black Screen"),
    "cinza":   (("GREY NOISE",),   "Grey Noise 🩶 10 Hours Black Screen"),
    "azul":    (("BLUE NOISE",),   "Blue Noise 💙 10 Hours Black Screen"),
    "natureza": (("NIGHT CRICKETS", "NIGHT WIND"), "Night Nature Sounds 🌙 10 Hours Black Screen"),
    "branco":  (("WHITE NOISE", "FAN NOISE"), "White & Fan Noise 🤍 10 Hours Black Screen"),
    "binaural": (("DELTA WAVES", "THETA WAVES", "DEEP DELTA"), "Binaural Sync for Sleep 🎧 10 Hours Black Screen"),
    "f174": (("174 Hz",), "174 Hz 🌌 10 Hours Black Screen"),
    "f285": (("285 Hz",), "285 Hz 💧 10 Hours Black Screen"),
    "f396": (("396 Hz",), "396 Hz 🕯️ 10 Hours Black Screen"),
    "f528": (("528 Hz",), "528 Hz 🌙 10 Hours Black Screen"),
    "f741": (("741 Hz",), "741 Hz 🌊 10 Hours Black Screen"),
    "f777": (("777 Hz",), "777 Hz ⭐ 10 Hours Black Screen"),
    "f888": (("888 Hz",), "888 Hz 🔮 10 Hours Black Screen"),
    "f639": (("639 Hz",), "639 Hz 🍃 10 Hours Black Screen"),
}
FAMILIA = {"mata": "chuva", "trovaolonge": "trovao", "neve": "nevasca", "barraca": "chuva", "carro": "chuva", "grilos": "natureza", "vento": "natureza",
           "ventilador": "branco", 
           "delta": "binaural", "teta": "binaural", "deltamar": "binaural",
           "delta_mix": "binaural", "teta_mix": "binaural"}

def paginas(recurso, **kw):
    req = recurso.list(maxResults=50, **kw)
    while req:
        res = req.execute()
        yield from res.get("items", [])
        req = recurso.list_next(req, res)

def adicionar(yt, som, video_id):
    nome = PLAYLISTS[FAMILIA.get(som, som)][1]
    pid = next((p["id"] for p in paginas(yt.playlists(), part="snippet", mine=True)
                if p["snippet"]["title"] == nome), None)
    if not pid:
        pid = yt.playlists().insert(part="snippet,status", body={
            "snippet": {"title": nome, "description": "10 hours, BLACK SCREEN after 1:30. New sleep sounds from Midnight Rain 777.",
                        "defaultLanguage": "en"},
            "status": {"privacyStatus": "public"}}).execute()["id"]
        print("Playlist criada:", nome)
    else:
        dentro = {i["contentDetails"]["videoId"] for i in paginas(yt.playlistItems(), part="contentDetails", playlistId=pid)}
        if video_id in dentro:
            return True
    pedido = yt.playlistItems().insert(part="snippet", body={"snippet": {
        "playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": video_id}}})
    for tentativa in range(5):
        try:
            pedido.execute()
            print("Adicionado a playlist:", nome, video_id)
            return True
        except HttpError as e:
            if e.resp.status not in (404, 409, 500, 503):
                raise
            time.sleep(10 * (tentativa + 1))
    print("AVISO: nao confirmado na playlist:", nome, video_id)

def main():
    cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
    yt = build("youtube", "v3", credentials=cred)
    envios = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids = [i["contentDetails"]["videoId"] for i in paginas(yt.playlistItems(), part="contentDetails", playlistId=envios)]
    for n in range(0, len(ids), 50):
        for v in yt.videos().list(part="snippet,contentDetails", id=",".join(ids[n:n+50])).execute()["items"]:
            if not re.match(r"PT(9|10)H", v["contentDetails"]["duration"]):
                continue   # ignora testes curtos
            for som, (inicio, _) in PLAYLISTS.items():
                if v["snippet"]["title"].startswith(inicio):
                    adicionar(yt, som, v["id"])

if __name__ == "__main__":
    main()
