"""Gera um video de 10 horas, envia ao YouTube e publica (lote) ou agenda para 16:00 (diario)."""
import datetime as dt, os, subprocess, sys
import conferencia, frases
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

CANAL = "midnightrain"   # trava: nunca envia para outro canal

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
def _novo(nome, emoji, fim, gancho, texto, tags):
    SONS_NOVOS = (f"{nome} 10 Hours {emoji} Black Screen | {fim}", gancho, texto, tags)
    return SONS_NOVOS

SONS.update({
 "barraca": _novo("RAIN ON A TENT", "⛺", "Cozy Camping Sounds for Deep Sleep", "Zip up the tent and let the rain tap you to sleep. ⛺",
   "Close, soft raindrops on canvas all night.", ["rain on tent", "camping rain sounds"]),
 "carro": _novo("RAIN IN A CAR", "🚗", "Muffled Rain for Deep Sleep", "Parked, warm and safe while the rain falls outside. 🚗",
   "Muffled, deep rain as heard from inside a car.", ["rain in car", "car rain sounds"]),
 "grilos": _novo("NIGHT CRICKETS", "🦗", "Peaceful Summer Night for Sleep", "A warm, still night in the countryside. 🌙",
   "Soft crickets to carry you into deep rest.", ["cricket sounds", "night sounds for sleeping"]),
 "vento": _novo("NIGHT WIND", "🍃", "Soft Wind Sounds for Deep Sleep", "Let the wind sing outside your window. 🍃",
   "Slow gusts that rise and fade through the night.", ["wind sounds", "wind for sleeping"]),
 "ventilador": _novo("FAN NOISE", "🌀", "Steady Fan Sound for Sleep", "That familiar hum that switches the world off. 🌀",
   "A steady fan-like sound, all night, without the draft.", ["fan noise", "fan sound for sleeping"]),
 "lareira": _novo("COZY FIREPLACE", "🔥", "Cozy Fire Sounds for Deep Sleep", "Pull up a blanket by the warm, crackling fire. 🔥",
   "Soft embers and gentle wood crackles all night long.", ["fireplace sounds", "crackling fire", "fireplace for sleeping"]),
 "riacho": _novo("FOREST STREAM", "🏞️", "Flowing Water Sounds for Deep Sleep", "A quiet stream running through a sleeping forest. 🏞️",
   "Gentle flowing water with soft little bubbles.", ["stream sounds", "river sounds", "water sounds for sleeping"]),
 "janela": _novo("RAIN ON WINDOW", "🪟", "Cozy Rain Sounds for Deep Sleep", "Rain tapping softly on the glass while you stay warm inside. 🪟",
   "Close raindrops on a window pane all night long.", ["rain on window", "rain sounds", "rain for sleeping"]),
 "aviao": _novo("AIRPLANE CABIN", "✈️", "Steady Jet Noise for Deep Sleep", "Seat back, lights down, cruising through the night. ✈️",
   "The deep, steady hum of a plane cabin at cruising altitude.", ["airplane cabin noise", "airplane white noise", "jet sound for sleep"]),
 "coracao": _novo("CALM HEARTBEAT", "❤️", "Slow Heartbeat Sounds for Deep Sleep", "A slow, steady heartbeat to calm the mind. ❤️",
   "A soft heartbeat at a slow resting pace, with a gentle hush beneath.", ["heartbeat sounds", "heartbeat for sleep", "calming heartbeat"]),
 "verde": _novo("GREEN NOISE", "💚", "Calm Mid Sound for Deep Sleep", "The soft, natural middle of the sound spectrum. 💚",
   "Green noise sits in the gentle middle range, like a distant waterfall.", ["green noise", "green noise for sleep"]),
 "cinza": _novo("GREY NOISE", "🩶", "Balanced Sound for Sleep and Focus", "Every pitch at the same loudness to your ear. 🩶",
   "Grey noise is tuned to how we hear, so no part of the sound stands out.", ["grey noise", "gray noise", "gray noise for sleep"]),
 "azul": _novo("BLUE NOISE", "💙", "Bright Clear Sound for Sleep and Focus", "A light, airy curtain of sound. 💙",
   "Blue noise leans to the higher, airy tones. Keep the volume low.", ["blue noise", "blue noise for sleep"]),
 "branco": _novo("WHITE NOISE", "🤍", "Steady Sound to Sleep and Block Noise", "A clean wall of sound between you and the noise. 🤍",
   "Classic white noise to help mask distractions.", ["white noise", "white noise for sleep"]),
 "f528": _novo("528 Hz", "🌙", "Soft Ambient Tone for Sleep", "A warm tone for a slow, quiet night. 🌙",
   "A gentle 528 Hz ambient drone for winding down.", ["528 hz", "sleep tone"]),
 "f285": _novo("285 Hz", "💧", "Calm Low Tone for Sleep", "Let a calm, steady tone carry the night. 💧",
   "A soft 285 Hz ambient drone for resting.", ["285 hz", "sleep tone"]),
"f396": _novo("396 Hz", "🕯️", "Warm Mellow Tone for Sleep", "Dim the lights and settle into a mellow tone. 🕯️",
   "A warm 396 Hz ambient drone for unwinding.", ["396 hz", "sleep tone"]),
"f639": _novo("639 Hz", "🍃", "Gentle Airy Tone for Sleep", "A gentle tone for a peaceful night. 🍃",
   "A gentle 639 Hz ambient drone for drifting off.", ["639 hz", "sleep tone"]),
"f741": _novo("741 Hz", "🌊", "Clear Calm Tone for Sleep", "A clear, steady tone for a quiet mind at bedtime. 🌊",
   "A calm 741 Hz ambient drone for winding down.", ["741 hz", "sleep tone"]),
"f777": _novo("777 Hz", "⭐", "Midnight Rain Signature Sleep Tone", "Our signature number, for a night under the stars. ⭐",
   "A soft 777 Hz ambient drone for falling asleep.", ["777 hz", "sleep tone"]),
"f888": _novo("888 Hz", "🔮", "Soft High Tone for Sleep", "Keep the volume low and let it glow softly all night. 🔮",
   "A soft 888 Hz ambient drone for resting.", ["888 hz", "sleep tone"]),
"f174": _novo("174 Hz", "🌌", "Deep Low Tone for Sleep", "Sink into a deep, low hum. 🌌",
   "A soft 174 Hz ambient drone for falling asleep.", ["174 hz", "low frequency sleep"]),
})
def _binaural(nome, emoji, onda, texto, puro=True):
    fim = "PURE Binaural Sync, No Noise" if puro else "Binaural Sync + Soft Noise"
    tipo = "PURE binaural: only two tones, no noise, no music." if puro else "MIXED version: binaural beat with soft background noise."
    return (f"{nome} 10 Hours {emoji} Black Screen | {fim}",
            f"Put on your headphones and let go. {emoji}",
            f"{tipo} {texto} Stereo headphones required: each ear hears a slightly different tone.",
            ["binaural beats", "binaural beats for sleep", onda + " waves", "pure binaural beats" if puro else "binaural with noise", "deep sleep"])

SONS.update({
    "delta": _binaural("DELTA WAVES", "🌌", "delta", "A slow 2 Hz beat."),
    "teta": _binaural("THETA WAVES", "🔮", "theta", "A 5 Hz beat for drifting off."),
    "deltamar": _binaural("DEEP DELTA", "🌑", "delta", "A very slow 1.5 Hz beat."),
    "delta_mix": _binaural("DELTA WAVES", "🌌", "delta", "A slow 2 Hz beat.", puro=False),
    "teta_mix": _binaural("THETA WAVES", "🔮", "theta", "A 5 Hz beat for drifting off.", puro=False),
})
SONS.update({   # gravacoes reais (26/12/2026)
 "tempestade": _novo("HEAVY STORM", "🌩️", "Real Thunder, Rain & Wind for Deep Sleep", "The storm is outside. You are safe and warm inside. 🌩️",
   "Heavy rain, gusts of wind and rolling thunder that comes and goes all night.", ["heavy storm sounds", "thunderstorm for sleeping", "storm sounds", "rain and thunder"]),
 "chuvaforte": _novo("HEAVY RAIN", "🌧️", "Real Downpour Sounds for Deep Sleep", "A real downpour to drown out the world. 🌧️",
   "Dense, steady heavy rain with no thunder and no sudden sounds.", ["heavy rain", "heavy rain sounds", "rain for sleeping"]),
 "mata": _novo("FOREST RAIN", "🌲", "Soft Outdoor Rain for Deep Sleep", "Rain in the trees and thunder far, far away. 🌲",
   "Light rain in the open air, a little wind and a rare, distant rumble.", ["forest rain", "rain in the woods", "rain sounds for sleeping"]),
 "trovaolonge": _novo("DISTANT THUNDER", "⚡", "Soft Rain & Far Rumbles for Deep Sleep", "The storm is leaving. Only the low rumble stays. ⚡",
   "Soft rain with deep thunder far on the horizon, never sharp or sudden.", ["distant thunder", "soft thunder", "rain and thunder sounds"]),
 "chuvavento": _novo("WINDY RAIN", "🌬️", "Real Rain & Wind Sounds for Deep Sleep", "Wind around the house, rain in every gust. 🌬️",
   "Rain that rises and falls with the wind all night long.", ["rain and wind", "wind and rain sounds", "stormy night"]),
 "nevasca": _novo("ARCTIC BLIZZARD", "❄️", "Howling Wind & Snow for Deep Sleep", "Let the blizzard howl. You are under the blankets. ❄️",
   "Strong howling wind and blowing snow outside a warm cabin.", ["blizzard sounds", "blizzard for sleeping", "howling wind", "winter storm sounds"]),
 "neve": _novo("SNOW STORM", "🌨️", "Heavy Winter Wind for Deep Sleep", "Let the storm rage outside. You are warm in bed. 🌨️",
   "Heavy winter wind with powerful gusts all night long.", ["snow storm sounds", "snowstorm for sleeping", "winter wind", "snow sounds"]),
})
# Ritmo (27/12/2026): um video a cada 48 horas no YouTube e o longo do TikTok junto; as chamadas curtas seguem todo dia,
# com o som do ultimo video. Ordem: um favorito ou som de ruido, depois chuva, neve ou binaural; nada repete por mais de dois meses.
VIRADA = dt.date(2026, 12, 28)
ESCALA = ["nevasca", "marrom", "ventilador", "neve", "teta_mix", "branco", "trovaolonge", "deltamar", "janela", "f528", "tempestade", "teta",
          "chuvaforte", "f396", "trovao", "delta", "verde", "barraca", "mar", "chuvavento", "delta_mix", "lareira", "mata", "f432", "cinza", "carro",
          "aviao", "chuva", "riacho", "azul", "f639", "grilos", "coracao", "rosa", "f174", "vento", "f741", "violeta", "f777", "f285", "f888"]
NO_CANAL = ["trovao", "teta", "chuva", "f528", "marrom", "delta", "f396", "mar", "f432", "verde", "violeta", "delta_mix", "rosa", "f777"]   # ja publicados ate 27/12
ANTES = {dt.date(2026, 12, 26): "trovao", dt.date(2026, 12, 27): "verde"}

def dia_de_video(dia): return dia < VIRADA or (dia - VIRADA).days % 2 == 0
def som_do_dia(dia):
    """Nos dias sem video longo, devolve um som que ja esta no canal (usado pelo Short e pela chamada curta)."""
    if dia < VIRADA: return ANTES[max(dia, min(ANTES))]
    n = (dia - VIRADA).days // 2; return ESCALA[n % len(ESCALA)] if dia_de_video(dia) else NO_CANAL[n % len(NO_CANAL)]

def origem(som):
    import natureza
    return natureza.creditos(som) if som in natureza.CENAS else "The sound is digitally generated."

def descricao(som):
    _, gancho, texto, _ = SONS[som]
    return f"""🖤 BLACK SCREEN after 1:30 | 10 HOURS 🖤

{gancho}
{texto}

⏳ 1:30 amber countdown, then a BLACK SCREEN all night long
🎧 Best enjoyed at a low, comfortable volume

✨ May you rest with ease and wake in peace. Good night.

🔔 Subscribe to Midnight Rain 777 for new sleep sounds every other day.

This is relaxation audio, not a medical treatment. {origem(som)}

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
    if os.environ.get("REPOR") == "1":   # reserva da noite: publica ja o som de hoje
        publico, quando = True, agora
    if not os.environ.get("SOM") and not publico and float(horas) >= 10 and not dia_de_video(quando.date()):
        print(f"Hoje nao tem envio: o canal publica a cada 48 horas ({quando:%d/%m} e dia de folga)."); return
    som = os.environ.get("SOM") or som_do_dia(quando.date())
    titulo, _, _, tags = SONS[som]
    cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
    yt = build("youtube", "v3", credentials=cred)
    canais = yt.channels().list(part="snippet", mine=True).execute(num_retries=5).get("items", [])
    canal = canais[0]["snippet"]["title"] if canais else "nenhum"
    if CANAL not in canal.lower().replace(" ", ""): conferencia.parar(f"a chave e do canal errado ({canal})")
    conf = {"canal": canal}
    r = subprocess.run([sys.executable, "midnight_rain.py", "--horas", horas, "--seed", str(quando.toordinal()),
                    "--som", som, "--saida", "video.mp4", "--capa", "capa.jpg", "--frase", frases.do_dia(quando.date())], stdout=subprocess.PIPE, text=True)
    print(r.stdout, flush=True); r.check_returncode()
    conf["tela preta"] = "ok" if "Tela preta conferida" in r.stdout else "nao se aplica"
    conf["duracao"] = conferencia.conferir_duracao("video.mp4", int(float(horas) * 3600))
    conf["som"] = conferencia.conferir_som("video.mp4")
    conf["abertura 3D"] = "ok" if "Abertura 3D pronta" in r.stdout else "AVISO"
    print("Conferido antes do envio:", conf, flush=True)
    agendar = not publico and float(horas) >= 10
    status = {"privacyStatus": "public" if publico else "private", "selfDeclaredMadeForKids": False}
    if agendar:
        status["publishAt"] = quando.isoformat()
    req = yt.videos().insert(part="snippet,status", body={
        "snippet": {"title": titulo[:100], "description": __import__("inscricao").com_link(descricao(som)), "categoryId": "22", "defaultLanguage": "en",
                    "tags": tags + ["black screen", "sleep sounds", "10 hours", "midnight rain 777"]},
        "status": status},
        media_body=MediaFileUpload("video.mp4", mimetype="video/mp4", chunksize=16 * 1024 * 1024, resumable=True))
    resposta = None
    while resposta is None:
        _, resposta = req.next_chunk(num_retries=5)
    try:
        yt.thumbnails().set(videoId=resposta["id"], media_body=MediaFileUpload("capa.jpg", mimetype="image/jpeg")).execute()
        print("Miniatura enviada"); conf["miniatura"] = "ok"
    except Exception as e:
        print("AVISO: miniatura nao enviada:", e); conf["miniatura"] = "AVISO"
    try:
        import playlists
        conf["playlist"] = "ok" if playlists.adicionar(yt, som, resposta["id"]) else "AVISO"
    except Exception as e:
        print("AVISO: playlist nao atualizada:", e); conf["playlist"] = "AVISO"
    print("Publicado:" if publico else "Agendado:" if agendar else "Teste privado:", titulo, f"(estreia {quando:%d/%m})", "https://youtu.be/" + resposta["id"])
    print("CONFERENCIA:", " | ".join(f"{k}: {v}" for k, v in conf.items()))

if __name__ == "__main__":
    main()
