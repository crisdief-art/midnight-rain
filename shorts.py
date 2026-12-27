"""Um Short por dia no YouTube (pedido de 27/12/2026), feito com a chamada curta e final proprio. shorts.txt: desligado, teste (so monta) ou ligado."""
import datetime as dt, os
import chamada
import midnight_rain as mr
from publicar import SONS, origem, som_do_dia
CANAL, HORA, FIXO = "midnightrain", 21, 920000   # CANAL e a trava: nunca publica em outro canal
BRT = dt.timezone(dt.timedelta(hours=-3))
GANCHOS = ["Can't sleep? Listen to this", "Close your eyes for 17 seconds", "Let this sound turn your mind off", "Tonight, fall asleep to this", "One sound for a noisy mind"]
def textos(som, dia):
    nome = mr.TEMAS[som][0].title().replace(" Hz", " Hz"); emoji = SONS[som][0].split("10 Hours ")[1].split(" ")[0]; fone = "\n\nStereo headphones required." if som in mr.BINAURAL else ""
    return (f"{GANCHOS[dia.toordinal() % len(GANCHOS)]} {emoji} {nome} #shorts",
        f"{SONS[som][1]}{fone}\n\nThe full 10 hours with BLACK SCREEN are on this channel: Midnight Rain 777.\n\nThis is relaxation audio, not a medical treatment. {origem(som)}\n\n#sleepsounds #blackscreen #shorts",
        SONS[som][3] + ["sleep sounds", "black screen", "midnight rain 777"])
def conectar():
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    e = {k: os.environ[k].strip() for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")}
    yt = build("youtube", "v3", credentials=Credentials(None, refresh_token=e["YT_REFRESH_TOKEN"], client_id=e["YT_CLIENT_ID"], client_secret=e["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token"))
    c = yt.channels().list(part="snippet", mine=True).execute().get("items", []); nome = c[0]["snippet"]["title"] if c else "nenhum"
    if CANAL not in nome.lower().replace(" ", ""): raise SystemExit(f"A autorizacao e do canal errado ({nome}). Nada foi publicado.")
    return yt
def main():
    modo = open("shorts.txt").read().strip()
    if modo == "desligado": print("Shorts desligados."); return
    if modo not in ("ligado", "teste"): raise SystemExit("Modo desconhecido: " + modo)
    if modo == "ligado" and os.environ.get("EVENTO") == "push": conectar(); print("Shorts ligados: o proximo sai no horario."); return
    dia = dt.datetime.now(BRT).date(); som = som_do_dia(dia); titulo, desc, tags = textos(som, dia)
    yt = conectar() if modo == "ligado" else None
    chamada.gerar(som, dia.toordinal() + FIXO, "shorts", "short.mp4")
    if modo == "teste": print("Teste pronto, nada publicado:", titulo); return
    from googleapiclient.http import MediaFileUpload
    agora = dt.datetime.now(BRT); quando = agora.replace(hour=HORA, minute=0, second=0, microsecond=0); st = {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    if quando > agora + dt.timedelta(minutes=15): st.update(privacyStatus="private", publishAt=quando.isoformat())
    r = yt.videos().insert(part="snippet,status", body={"snippet": {"title": titulo[:100], "description": desc, "tags": tags, "categoryId": "22", "defaultLanguage": "en"}, "status": st},
        media_body=MediaFileUpload("short.mp4", mimetype="video/mp4", resumable=True)).execute(num_retries=5)
    print("Short:", titulo, "|", f"{quando:%d/%m %H:%M}" if "publishAt" in st else "no ar", "https://youtu.be/" + r["id"])
if __name__ == "__main__": main()
