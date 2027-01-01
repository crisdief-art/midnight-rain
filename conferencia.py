"""Travas do video pronto (01/01/2027): duracao e som. Se algo estiver errado, para tudo ANTES do envio."""
import subprocess
import numpy as np

SR, TOL = 48000, 2.0        # TOL: diferenca aceita na duracao, em segundos
INICIO, FIM = 6, 12         # segundos ignorados nas pontas (o som entra em 5 s e sai em 10 s)
MUDO, LONGO = -65.0, 5      # silencio: 5 s seguidos abaixo de -65 dB, em qualquer um dos lados
ESTOURO, SEGUIDOS = .002, 3 # estouro: 3 s seguidos com mais de 0,2% do som colado no teto, ou pico muito acima dele
BAIXO, ALTO = -45.0, -12.0  # volume medio; os sons do canal medem de -31 a -19 dB

def parar(motivo): raise SystemExit(f"TRAVA: {motivo}. Nada foi enviado.")

def conferir_duracao(arquivo, esperado):
    """Precisa ter video e audio, os dois com a duracao pedida."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "csv=p=0", arquivo], capture_output=True, text=True)
    if r.returncode: parar("o arquivo do video nao abre")
    d = dict(l.split(",")[:2] for l in r.stdout.split())
    for tipo, nome in (("video", "imagem"), ("audio", "som")):
        if tipo not in d: parar(f"o video esta sem {nome}")
        if abs(float(d[tipo]) - esperado) > TOL: parar(f"{nome} com {float(d[tipo]):.1f} s, o esperado era {esperado} s")
    if abs(float(d["video"]) - float(d["audio"])) > TOL: parar("imagem e som com duracoes diferentes")
    return f"{float(d['video']):.0f} s"

def medir(arquivo):
    """Le so o audio, em blocos de 10 s, e devolve por segundo: volume de cada lado, pico e parte no teto."""
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-xerror", "-i", arquivo, "-vn", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], stdout=subprocess.PIPE)
    vol, pico, teto = [], [], []
    while b := ff.stdout.read(SR * 8 * 10):
        x = np.frombuffer(b[:len(b) // (SR * 8) * SR * 8], np.float32).reshape(-1, SR, 2); a = np.abs(x)
        vol.append((x * x).mean(1)); pico.append(a.max((1, 2))); teto.append((a > .98).mean(1).max(1))
    if ff.wait(): parar("o som do video esta corrompido")
    if not vol: parar("o video esta sem som")
    return np.concatenate(vol), np.concatenate(pico), np.concatenate(teto)

def sequencia(ruins):
    """Maior numero de segundos seguidos com defeito, e onde comeca."""
    maior = onde = n = 0
    for i, r in enumerate(ruins):
        n = n + 1 if r else 0
        if n > maior: maior, onde = n, i - n + 1
    return maior, onde

def conferir_som(arquivo):
    vol, pico, teto = (v[INICIO:-FIM] for v in medir(arquivo))
    if not len(vol): parar("som curto demais para conferir")
    n, i = sequencia(10 * np.log10(vol.min(1) + 1e-12) < MUDO)
    if n >= LONGO: parar(f"silencio de {n} s no som, aos {i + INICIO} s")
    n, i = sequencia((teto > ESTOURO) | (pico > 1.4))
    if n >= SEGUIDOS: parar(f"som estourado por {n} s, aos {i + INICIO} s")
    media = 10 * np.log10(vol.mean() + 1e-12)
    if not BAIXO < media < ALTO: parar(f"volume medio fora do normal ({media:.1f} dB)")
    return f"volume {media:.1f} dB, pico {20 * np.log10(pico.max() + 1e-12):.1f} dB"
