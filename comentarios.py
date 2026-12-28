"""Comentarios do canal no YouTube. ORDEM=ler: lista os comentarios dos ultimos 30 dias que o canal ainda nao respondeu.
ORDEM=responder: publica as respostas de RESPOSTAS, um JSON [{"id": "ID do comentario", "texto": "resposta"}].
Travas: so no canal certo, so em video do proprio canal, nunca responde duas vezes, no maximo 20 por vez, sem links."""
import datetime, json, os, re, urllib.parse, urllib.request
CANAL = os.environ["CANAL"]

def chave(e):
    d = urllib.parse.urlencode({"client_id": e["YT_CLIENT_ID"], "client_secret": e["YT_CLIENT_SECRET"], "refresh_token": e["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    r = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", d))
    return r["access_token"], sorted(x.rsplit("/", 1)[-1] for x in r.get("scope", "").split())

def respondido(t, canal):
    """True se o canal escreveu o comentario ou ja respondeu a ele."""
    s = t["snippet"]
    autores = [s["topLevelComment"]] + t.get("replies", {}).get("comments", [])
    return any(c["snippet"].get("authorChannelId", {}).get("value") == canal for c in autores)

def completo(yt, t):
    """A lista traz so algumas respostas; com mais que isso, busca todas antes de decidir."""
    tem = t.get("replies", {}).get("comments", [])
    if t["snippet"]["totalReplyCount"] > len(tem):
        pag, todas = None, []
        while True:
            r = yt.comments().list(part="snippet", parentId=t["id"], maxResults=100, pageToken=pag).execute()
            todas += r.get("items", []); pag = r.get("nextPageToken")
            if not pag: break
        t["replies"] = {"comments": todas}
    return t

def ler(yt, canal):
    limite = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    pag, n = None, 0
    for _ in range(5):
        r = yt.commentThreads().list(part="snippet,replies", allThreadsRelatedToChannelId=canal, maxResults=100, order="time", textFormat="plainText", pageToken=pag).execute()
        for t in r.get("items", []):
            c = t["snippet"]["topLevelComment"]["snippet"]
            if t["snippet"].get("channelId") != canal or not t["snippet"].get("videoId") or c["publishedAt"] < limite or respondido(completo(yt, t), canal): continue
            n += 1
            print("COMENTARIO", json.dumps({"id": t["id"], "video": t["snippet"]["videoId"], "data": c["publishedAt"], "texto": c["textDisplay"][:1000]}, ensure_ascii=False))
        pag = r.get("nextPageToken")
        if not pag: break
    print("TOTAL SEM RESPOSTA:", n)

def responder(yt, canal):
    lista = json.loads(os.environ.get("RESPOSTAS") or "[]")
    if len(lista) > 20: raise SystemExit("Mais de 20 respostas de uma vez. Nada foi publicado.")
    for x in lista:
        i, texto = str(x["id"]), str(x["texto"]).strip()
        if not texto or len(texto) > 400 or re.search(r"https?://|www\.", texto, re.I): print("RECUSADA (texto fora da regra):", i); continue
        t = yt.commentThreads().list(part="snippet,replies", id=i).execute().get("items", [])
        if not t or t[0]["snippet"].get("channelId") != canal: print("RECUSADA (nao e deste canal):", i); continue
        if respondido(completo(yt, t[0]), canal): print("JA RESPONDIDA:", i); continue
        r = yt.comments().insert(part="snippet", body={"snippet": {"parentId": i, "textOriginal": texto}}).execute()
        print("RESPONDIDA:", i, r["id"])

def main():
    e = {k: os.environ.get(k, "").strip() for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")}
    if not all(e.values()): raise SystemExit("Chaves do YouTube nao configuradas.")
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    token, escopos = chave(e)
    print("PERMISSOES:", ", ".join(escopos)); pode = "youtube.force-ssl" in escopos
    print("PODE RESPONDER:", "sim" if pode else "nao, falta youtube.force-ssl")
    yt = build("youtube", "v3", credentials=Credentials(token))
    c = yt.channels().list(part="snippet,statistics", mine=True).execute().get("items", []); nome = c[0]["snippet"]["title"] if c else "nenhum"
    if CANAL not in nome.lower().replace(" ", ""): raise SystemExit(f"A chave abre '{nome}', nao o canal certo. Nada foi feito.")
    print("CANAL OK:", nome)
    if not pode: print("Sem a permissao, nao da para ler nem responder por aqui."); return
    (responder if os.environ.get("ORDEM") == "responder" else ler)(yt, c[0]["id"])

if __name__ == "__main__": main()
