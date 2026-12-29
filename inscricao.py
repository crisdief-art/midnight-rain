"""Convite para inscricao: botao sobre os videos, link na 1a linha das descricoes e video de boas-vindas.
Aprovado pelo dono em 29/12/2026. com_link() e usado no envio dos videos novos. Rodar este arquivo (workflow inscricao):
ORDEM=ler so mostra; ORDEM=aplicar aplica nos videos no ar e nos agendados. Pode repetir: nao duplica o link.
So videos longos: em Short o link da descricao nao abre."""
import json, os, re, urllib.error, urllib.request
CHAMADA = "🔔 Subscribe for new sleep sounds:"   # vazio: canal so de Shorts, sem link na descricao
LINK = "https://www.youtube.com/@midnightrain777?sub_confirmation=1"
BOTAO_MS = 85000   # quanto tempo o botao fica na tela, desde o inicio (nos canais de tela preta, some antes dela)

def com_link(texto):
    if not CHAMADA or LINK in texto: return texto
    novo = f"{CHAMADA} {LINK}\n\n{texto}"
    return novo if len(novo.encode()) <= 5000 else texto

def seg(d):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", d)
    d, h, mi, s = (int(x or 0) for x in m.groups()) if m else (0, 0, 0, 0)
    return d * 86400 + h * 3600 + mi * 60 + s

def main():
    from comentarios import chave
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    e = {k: os.environ.get(k, "").strip() for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")}
    token = chave(e)[0]; yt = build("youtube", "v3", credentials=Credentials(token))
    ver = lambda: yt.channels().list(part="snippet,brandingSettings,contentDetails", mine=True).execute()["items"][0]
    c = ver(); cid = c["id"]
    if os.environ["CANAL"] not in c["snippet"]["title"].lower().replace(" ", ""): raise SystemExit("Canal errado. Nada foi feito.")
    print("CANAL", c["snippet"]["title"], c["snippet"].get("customUrl"), "| boas-vindas atual:", c["brandingSettings"]["channel"].get("unsubscribedTrailer"))
    ids, pag, vs = [], None, []
    while True:
        r = yt.playlistItems().list(part="contentDetails", playlistId=c["contentDetails"]["relatedPlaylists"]["uploads"], maxResults=50, pageToken=pag).execute()
        ids += [i["contentDetails"]["videoId"] for i in r["items"]]; pag = r.get("nextPageToken")
        if not pag: break
    for i in range(0, len(ids), 50): vs += yt.videos().list(part="snippet,status,contentDetails,statistics", id=",".join(ids[i:i+50])).execute()["items"]
    publicos = [v for v in vs if v["status"]["privacyStatus"] == "public"]
    longos = [v for v in vs if (v["status"]["privacyStatus"] == "public" or v["status"].get("publishAt")) and seg(v["contentDetails"].get("duration", "")) > 180]
    escolha = [v for v in longos if v in publicos] or publicos   # prefere video longo
    top = max(escolha, key=lambda v: int(v["statistics"].get("viewCount", 0)), default=None)
    if top: print("MAIS VISTO", top["id"], top["snippet"]["title"], top["statistics"].get("viewCount"), top["contentDetails"]["duration"])
    print("PUBLICOS", len(publicos), "LONGOS", len(longos))
    for v in longos: print("VIDEO", v["id"], v["status"]["privacyStatus"], v["status"].get("publishAt", ""), LINK in v["snippet"]["description"], v["snippet"]["title"])
    if os.environ.get("ORDEM") != "aplicar": return
    if ("/" + (c["snippet"].get("customUrl") or "")).lower() not in LINK.lower(): raise SystemExit("O link nao e deste canal. Nada foi feito.")
    feitos = {}
    for v in longos:
        s = v["snippet"]; nova = com_link(s["description"])
        if nova == s["description"]: continue
        n = {k: s[k] for k in ("title", "categoryId", "tags", "defaultLanguage", "defaultAudioLanguage") if k in s}
        try: yt.videos().update(part="snippet", body={"id": v["id"], "snippet": {**n, "description": nova}}).execute(); feitos[v["id"]] = v
        except Exception as x: print("FALHOU", v["id"], str(x)[:300])
    if top:
        try:
            b = dict(c["brandingSettings"]["channel"]); b["unsubscribedTrailer"] = top["id"]
            yt.channels().update(part="brandingSettings", body={"id": cid, "brandingSettings": {"channel": b}}).execute()
        except Exception as x: print("FALHOU boas-vindas", str(x)[:300])
    # envio direto do botao: a biblioteca do Google falha neste metodo
    meta = {"timing": {"type": "offsetFromStart", "offsetMs": "0", "durationMs": str(BOTAO_MS)}, "position": {"type": "corner", "cornerPosition": "bottomRight"}, "targetChannelId": cid}
    corpo = (b"--xyz\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n" + json.dumps(meta).encode()
             + b"\r\n--xyz\r\nContent-Type: image/png\r\n\r\n" + open("botao.png", "rb").read() + b"\r\n--xyz--\r\n")
    q = urllib.request.Request("https://www.googleapis.com/upload/youtube/v3/watermarks/set?uploadType=multipart&channelId=" + cid, corpo,
                               {"Authorization": "Bearer " + token, "Content-Type": "multipart/related; boundary=xyz"})
    try: print("BOTAO", urllib.request.urlopen(q).status)
    except urllib.error.HTTPError as h: print("FALHOU botao", h.read().decode()[:300])
    d = ver()["brandingSettings"]["channel"]; a = c["brandingSettings"]["channel"]
    print("BOAS-VINDAS", d.get("unsubscribedTrailer"), "| resto do canal igual:", {k: x for k, x in d.items() if k != "unsubscribedTrailer"} == {k: x for k, x in a.items() if k != "unsubscribedTrailer"})
    ch = list(feitos)
    for i in range(0, len(ch), 50):
        for v in yt.videos().list(part="snippet,status", id=",".join(ch[i:i+50])).execute()["items"]:
            s, o = v["snippet"], feitos[v["id"]]; t = o["snippet"]
            ok = s["description"].strip() == com_link(t["description"]).strip() and s["title"] == t["title"] and sorted(s.get("tags", [])) == sorted(t.get("tags", [])) and v["status"].get("publishAt") == o["status"].get("publishAt") and v["status"]["privacyStatus"] == o["status"]["privacyStatus"]
            print("CONFERIDO", v["id"], ok)

if __name__ == "__main__": main()
