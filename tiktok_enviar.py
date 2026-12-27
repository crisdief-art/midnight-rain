"""Publica no TikTok pelo Zernio, no mesmo horario do YouTube. tiktok.txt: desligado, conferir (testa a chave), teste (so monta) ou ligado."""
import datetime as dt, json, os, subprocess, sys, urllib.error, urllib.request
import tiktok
from canal_tiktok import CONTA, HORA, IA, FIXO, legenda, som_do_dia, dia_de_video   # CONTA e a trava: nunca publica em outra conta
API = "https://api.zernio.com/v2"; BRT = dt.timezone(dt.timedelta(hours=-3))
def chamar(met, cam, corpo=None, chave=None):
    h = {"Authorization": "Bearer " + os.environ["ZERNIO_API_KEY"].strip(), "Content-Type": "application/json", "User-Agent": "robo-tiktok"}
    if chave: h["Idempotency-Key"] = chave
    try: return json.load(urllib.request.urlopen(urllib.request.Request(API + cam, json.dumps(corpo).encode() if corpo else None, h, method=met), timeout=120))
    except urllib.error.HTTPError as e: raise SystemExit(f"Zernio recusou ({e.code}): {e.read().decode()[:400]}")
def conta():
    if not os.environ.get("ZERNIO_API_KEY"): raise SystemExit("Falta a chave ZERNIO_API_KEY no GitHub.")
    c = [a for a in chamar("GET", "/accounts?platform=tiktok&limit=100")["data"] if a["username"] == CONTA]
    if not c: raise SystemExit(f"A conta @{CONTA} nao esta conectada no Zernio. Nada foi publicado.")
    if c[0]["status"] != "connected": raise SystemExit(f"A conta @{CONTA} precisa ser reconectada no Zernio.")
    m = chamar("GET", f"/accounts/{c[0]['id']}/publishing-limits?mediaType=video")["postingLimits"]["maxVideoDurationSec"]
    print("Conta OK:", CONTA, "| limite:", m, "s")
    if m < tiktok.MIN * 60: raise SystemExit("O TikTok nao libera esta duracao nesta conta. Nada foi publicado.")
    return c[0]["id"]
def main():
    modo = open("tiktok.txt").read().strip(); evento = os.environ.get("EVENTO", "")
    if modo == "desligado": print("TikTok desligado."); return
    if modo == "conferir" or (modo == "ligado" and evento == "push"): conta(); print("Ligado: o proximo sai no horario." if modo == "ligado" else "Conferido, nada publicado."); return
    agora = dt.datetime.now(BRT); quando = agora.replace(hour=HORA, minute=0, second=0, microsecond=0); som = som_do_dia(agora.date())
    if modo == "ligado" and not dia_de_video(agora.date()): print("Hoje nao tem video longo: sai a cada 48 horas."); return
    if modo == "ligado": cid = conta()
    elif modo != "teste": raise SystemExit("Modo desconhecido: " + modo)
    arq = f"{CONTA.replace('.', '-')}-{agora:%Y%m%d}.mp4"; tiktok.gerar(som, agora.date().toordinal() + FIXO, arq); tam = os.path.getsize(arq)
    if tam > 2_000_000_000: raise SystemExit("Arquivo grande demais.")
    rodar = lambda *a, **k: subprocess.run(["gh", *a], check=k.get("check", True), capture_output=True, text=True)
    if rodar("release", "view", "tiktok", check=False).returncode: rodar("release", "create", "tiktok", "--title", "Versoes para o TikTok", "--notes", "Arquivos do robo")
    rodar("release", "upload", "tiktok", arq, "--clobber")
    for a in json.loads(rodar("release", "view", "tiktok", "--json", "assets").stdout)["assets"]:   # guarda so os 3 ultimos dias
        if a["name"][-12:-4] < f"{agora - dt.timedelta(days=3):%Y%m%d}": rodar("release", "delete-asset", "tiktok", a["name"], "-y", check=False)
    url = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/releases/download/tiktok/{arq}"; texto = legenda(som)[:2200]
    if modo == "teste": print("Teste pronto, nada publicado:", som, tam, "bytes", url); return
    corpo = {"content": texto, "externalId": arq[:-4], "mediaItems": [{"type": "video", "url": url, "mimeType": "video/mp4"}],
        "platforms": [{"platform": "tiktok", "accountId": cid, "platformOptions": {"privacyLevel": "PUBLIC_TO_EVERYONE", "allowComment": True, "allowDuet": False, "allowStitch": False, "contentPreviewConfirmed": True, "expressConsentGiven": True, "videoMadeWithAi": IA}}]}
    if quando > dt.datetime.now(BRT) + dt.timedelta(minutes=5): corpo["scheduledFor"] = quando.isoformat()
    else: corpo["publishNow"] = True
    r = chamar("POST", "/posts", corpo, arq[:-4]); r = r.get("data", r); print("Enviado:", som, r.get("status"), r.get("scheduledFor"), r.get("id"))
if __name__ == "__main__": main()
