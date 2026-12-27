"""Chuva, tempestade e neve feitas com GRAVACOES REAIS (pasta gravacoes/, creditos em gravacoes/CREDITOS.md).
Cada cena junta camadas gravadas ao ar livre, em trechos sorteados e emendados sem corte, e sorteia os trovoes:
as 10 horas nunca repetem a mesma sequencia. Igual nos dois canais (Midnight Rain e Night Studio Sleep)."""
import json, os, subprocess
import numpy as np

SR = 48000
PASTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gravacoes")
_cache = {}

def abrir(nome):
    if nome not in _cache:
        b = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(PASTA, nome + ".opus"), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                           capture_output=True, check=True).stdout
        x = np.frombuffer(b, np.float32).reshape(-1, 2)
        if len(x) < SR * 5: raise RuntimeError("gravacao curta: " + nome)
        _cache[nome] = x
    return _cache[nome]

def filtrar(x, corte=None, base=None, tilt=0.0):
    """Abafa (corte), tira o ronco (base) ou inclina o timbre, sem mexer na fase."""
    n = len(x); m = 1 << int(np.ceil(np.log2(n + SR // 2)))
    f = np.fft.rfftfreq(m, 1 / SR).astype(np.float32); g = np.ones_like(f)
    if corte: g /= np.sqrt(1 + (f / corte) ** 4)
    if base: g *= 1 / np.sqrt(1 + (base / np.maximum(f, 1)) ** 6)
    if tilt: g *= np.clip((np.maximum(f, 40) / 1000) ** tilt, .1, 4)
    return np.stack([np.fft.irfft(np.fft.rfft(x[:, c], m) * g, m)[:n].astype(np.float32) for c in range(x.shape[1])], 1)

def curva(rng, passo, fundo):
    """Volume que anda devagar, como a chuva de verdade: pontos sorteados ligados por cosseno."""
    a = rng.uniform(-fundo, fundo)
    while True:
        b = rng.uniform(-fundo, fundo); n = int(SR * rng.uniform(.6, 1.5) * passo)
        yield a + (b - a) * (.5 - .5 * np.cos(np.linspace(0, np.pi, n, endpoint=False, dtype=np.float32))); a = b

class Fila:
    """Junta pedacos de tamanhos diferentes e entrega do tamanho pedido."""
    def __init__(self, gerador): self.g, self.r = gerador, None
    def tirar(self, n):
        p = [] if self.r is None else [self.r]; t = sum(map(len, p))
        while t < n: p.append(next(self.g)); t += len(p[-1])
        x = np.concatenate(p); self.r = x[n:]; return x[:n]

def velocidade(x, v):
    """Fita mais lenta ou mais rapida: a mesma ventania soa como outra."""
    pos = np.arange(int(len(x) / v) - 1) * v; i = pos.astype(np.int64); r = (pos - i).astype(np.float32)[:, None]
    return x[i] * (1 - r) + x[np.minimum(i + 1, len(x) - 1)] * r

RITMOS = {"vento": (.68, .8, .92, 1.08, 1.2), "temporal": (.75, .88, 1), "vento_uivo": (.84, .92, 1, 1.07)}   # o resto: quase igual ao real
def trechos(rng, xs, minimo, maximo, emenda):
    """Trechos sorteados da gravacao, sempre longe do anterior, com emenda longa de potencia igual."""
    e = int(emenda * SR); fase = np.linspace(0, np.pi / 2, e, dtype=np.float32)[:, None]
    cauda, antes = None, None
    while True:
        x = xs[int(rng.integers(len(xs)))]; n = len(x)
        if x.shape[1] == 2 and rng.random() < .5: x = x[:, ::-1]   # troca os lados
        d = int(min(rng.uniform(minimo, maximo) * SR, n * .7)); folga = n - d
        for _ in range(12):
            i = int(rng.integers(0, folga + 1))
            if antes is None or abs(i / n - antes) > folga / n * .22: break
        antes = i / n; s = x[i:i + d].copy()
        if cauda is not None: s[:e] = s[:e] * np.sin(fase) + cauda * np.cos(fase)
        cauda = s[-e:]; yield s[:-e]

def nivel(x):
    """Volume medio sentido pelo ouvido (tira o ronco abaixo de 150 Hz da conta)."""
    p = x[:SR * 120]; return float(np.sqrt(np.mean(filtrar(p, base=150) ** 2))) + 1e-9

class Camada:
    def __init__(self, rng, nome, db, corte=None, base=35, tilt=0., largo=False, passo=70, fundo=1.5, trecho=(35, 80), emenda=6.):
        x = filtrar(abrir(nome), corte, base, tilt); x = x * (10 ** (db / 20) / nivel(x)); xs = [velocidade(x, v) for v in RITMOS.get(nome, (.95, 1, 1.05))]
        self.largo = largo   # gravacao mono: dois trechos diferentes, um em cada ouvido
        self.f = [Fila(trechos(rng, [x[:, c:c + 1] for x in xs] if largo else xs, *trecho, emenda)) for c in range(2 if largo else 1)]
        self.v = Fila(curva(rng, passo, fundo))
    def tirar(self, n):
        if self.largo:
            a, b = (f.tirar(n) for f in self.f); s = np.concatenate([.94 * a + .34 * b, .34 * a + .94 * b], 1)
        else: s = self.f[0].tirar(n)
        return s * (10 ** (self.v.tirar(n) / 20)).astype(np.float32)[:, None]

class Trovoes:
    """Trovoes gravados, um por um. Distancia, lado, velocidade e intervalo mudam a cada vez."""
    def __init__(self, rng, intervalo, corte, db):
        self.rng, self.intervalo, self.corte, self.db = rng, intervalo, corte, db
        self.lista = json.load(open(os.path.join(PASTA, "trovoes.json"))); self.usados = []
        self.falta = int(SR * rng.uniform(12, 30)); self.pend = np.zeros((0, 2), np.float32)
    def um(self):
        r = self.rng; livres = [k for k in range(len(self.lista)) if k not in self.usados[-(len(self.lista) // 2):]]
        k = int(r.choice(livres)); self.usados.append(k); t = self.lista[k]
        x = abrir(t["arquivo"])[int(t["ini"] * SR):int(t["fim"] * SR)]
        v = r.uniform(.86, 1.05); m = int(len(x) / v); pos = np.arange(m) * v     # mais lento = maior e mais grave
        x = np.stack([np.interp(pos, np.arange(len(x)), x[:, c]) for c in range(2)], 1).astype(np.float32)
        x = filtrar(x, r.uniform(*self.corte), 28)
        e = np.ones(m, np.float32); a, b = int(.25 * SR), int(min(5 * SR, m * .45))
        e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; e[-b:] *= np.cos(np.linspace(0, np.pi / 2, b)) ** 2
        x *= e[:, None] * (10 ** (r.uniform(*self.db) / 20) / (np.sort(np.abs(x).max(1))[int(m * .995)] + 1e-6))
        if r.random() < .5: x = x[:, ::-1]
        p = r.uniform(-.35, .35); return x * np.array([1 - max(p, 0), 1 + min(p, 0)], np.float32)
    def tirar(self, n):
        s = np.zeros((n, 2), np.float32); k = min(n, len(self.pend)); s[:k] = self.pend[:k]; self.pend = self.pend[k:]; i = self.falta
        while i < n:
            x = self.um(); k = min(n - i, len(x)); s[i:i + k] += x[:k]; resto = x[k:]
            if len(resto):
                if len(resto) > len(self.pend): self.pend = np.concatenate([self.pend, np.zeros((len(resto) - len(self.pend), 2), np.float32)])
                self.pend[:len(resto)] += resto
            i += int(SR * self.rng.uniform(*self.intervalo))
        self.falta = i - n; return s

def C(*a, **k): return a, k
V = dict(trecho=(8, 10.4), emenda=3.5)   # ventos curtos: emendas mais juntas
# camada: gravacao, volume em dB, corte (abafado), base (tira ronco), tilt, largo (mono vira estereo), passo e fundo da variacao
CENAS = {
 "chuva": dict(camadas=[C("chuva", -27, corte=7500, tilt=-.12), C("chuva_leve", -31, trecho=(12, 20), emenda=4)]),
 "chuvaforte": dict(camadas=[C("chuva", -24, corte=9500), C("chuva", -29, corte=2200, base=60), C("chuva_leve", -32, trecho=(12, 20), emenda=4)]),
 "mata": dict(camadas=[C("chuva_leve", -28, corte=9000, trecho=(12, 20), emenda=4), C("chuva", -34, corte=3000), C("vento", -40, corte=700, fundo=4, passo=25, **V)],
              trovoes=dict(intervalo=(110, 300), corte=(140, 420), db=(-19, -13))),
 "janela": dict(camadas=[C("janela", -26, base=110, tilt=.18, largo=True, passo=45), C("chuva", -35, corte=2600)]),
 "barraca": dict(camadas=[C("janela", -28, base=160, tilt=.3, largo=True), C("chuva", -28, corte=3200, base=140, tilt=-.15)]),
 "carro": dict(camadas=[C("chuva", -27, corte=900, tilt=-.2), C("janela", -30, corte=2600, base=90, largo=True)]),
 "trovao": dict(camadas=[C("chuva", -27, corte=8000, tilt=-.08), C("chuva_leve", -31, trecho=(12, 20), emenda=4)],
                trovoes=dict(intervalo=(45, 130), corte=(300, 1100), db=(-15, -8))),
 "trovaolonge": dict(camadas=[C("chuva_leve", -30, corte=6000, trecho=(12, 20), emenda=4), C("chuva", -32, corte=1800)],
                     trovoes=dict(intervalo=(30, 95), corte=(110, 330), db=(-16, -10))),
 "tempestade": dict(camadas=[C("chuva", -24.5, corte=10000, fundo=2.5, passo=40), C("vento", -33, corte=1200, fundo=5, passo=14, **V), C("temporal", -36, corte=1500, fundo=4, passo=20, trecho=(11, 17), emenda=4)],
                    trovoes=dict(intervalo=(18, 65), corte=(500, 2600), db=(-12, -5.5))),
 "chuvavento": dict(camadas=[C("chuva", -27, corte=7000, fundo=3, passo=16), C("vento", -30, corte=1300, fundo=5, passo=12, **V), C("vento_uivo", -42, corte=800, base=120, largo=True, fundo=5, passo=18)]),
 "nevasca": dict(camadas=[C("vento", -26, corte=1500, fundo=4, passo=10, **V), C("vento", -28, corte=800, fundo=4, passo=17, **V), C("vento", -31, corte=1000, base=230, largo=True, fundo=5, passo=15, **V), C("vento", -37, corte=3500, base=1100, fundo=5, passo=11, **V)]),   # so vento: sem chuva nem temporal (soavam como agua) e sem o vento_uivo (assobio afinado, soava como sino)
 "neve": dict(camadas=[C("vento",-22,corte=3000,base=60,tilt=.35,fundo=8,passo=5, **V),C("vento",-22.5,corte=900,base=28,fundo=7,passo=8,tilt=-.1, **V),C("vento",-24,corte=1800,base=250,largo=True,fundo=8,passo=6, **V),C("vento",-28.5,corte=5000,base=1000,fundo=9,passo=4.5, **V)]),   # Snow Storm: o mais forte de todos, aprovado em 27/12/2026; neve sempre sem agua
}
GANHO = {"chuva": -5.1, "chuvaforte": -7.0, "mata": -4.7, "janela": -4.4, "barraca": -4.9, "carro": -5.5, "trovao": -4.4, "trovaolonge": -3.6, "tempestade": -5.9, "chuvavento": -5.5, "nevasca": -7.4, "neve": -6.7}   # volume final de cada cena, medido em LUFS
def blocos(som, seed, n=SR * 10):
    """Som continuo da cena, em blocos de n amostras. Limite suave: o trovao cresce, mas nunca estoura nem assusta."""
    rng = np.random.default_rng([seed, 77]); c = CENAS[som]
    cam = [Camada(rng, *a, **k) for a, k in c["camadas"]] + ([Trovoes(rng, **c["trovoes"])] if "trovoes" in c else [])
    while True:
        s = sum(x.tirar(n) for x in cam) * 10 ** (GANHO[som] / 20); teto = .4
        yield np.where(np.abs(s) < teto, s, np.sign(s) * (teto + .25 * np.tanh((np.abs(s) - teto) / .25)))


AUTORES = {"chuva": "alex36917 (freesound.org/s/524605)", "chuva_leve": "RHumphries (Wikimedia Commons)", "trovoada": "RHumphries (Wikimedia Commons)",
           "temporal": "digifishmusic (freesound.org/s/41739)"}   # so as CC BY exigem credito
def creditos(som):
    """Texto em ingles para a descricao do video (obrigatorio nas gravacoes CC BY)."""
    c = CENAS[som]; usados = [a[0] for a, _ in c["camadas"]] + (["trovoada"] if "trovoes" in c else [])
    nomes = list(dict.fromkeys(AUTORES[u] for u in usados if u in AUTORES))
    return "Made from real nature recordings, edited and mixed for this channel." + (
        " Recordings by " + ", ".join(nomes) + ", licensed under CC BY (creativecommons.org/licenses/by/4.0 and /3.0)." if nomes else "")

def gravar(caminho, segundos, seed, som):
    """Escreve o audio inteiro (10 horas) direto no ffmpeg."""
    total = int(segundos * SR); feito = 0; g = blocos(som, seed)
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "aac", "-b:a", "192k", caminho], stdin=subprocess.PIPE)
    while feito < total:
        x = next(g)[:total - feito]; k = np.arange(feito, feito + len(x))
        x = x * np.clip(np.minimum(k / (SR * 5), (total - k) / (SR * 10)), 0, 1)[:, None]
        ff.stdin.write((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()); feito += len(x)
    ff.stdin.close()
    if ff.wait(): raise RuntimeError("ffmpeg (audio)")
