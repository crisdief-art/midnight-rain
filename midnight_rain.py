"""Midnight Rain - gera video de chuva: contagem regressiva de 1:30 e depois tela preta.
Uso:  python midnight_rain.py --horas 10 --seed 1 --saida noite01.mp4
Requer: Python 3, numpy, pillow e ffmpeg no PATH."""
import argparse, os, random, shutil, subprocess, tempfile
import numpy as np
import base64, io
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SR, W, H, FPS, INTRO = 48000, 1280, 720, 2, 90
BLOCO = SR * 10          # blocos de 10 s
FADE = SR                # emenda de 1 s

def ruido(rng, n, inclinacao, baixo, alto):
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR); f[0] = 1
    ganho = (f / 1000.0) ** inclinacao
    ganho *= 1 / (1 + (baixo / f) ** 4) / (1 + (f / alto) ** 4)
    x = np.fft.irfft(spec * ganho, n)
    return x / (np.std(x) + 1e-9)

def bloco(rng, perfil):
    n = BLOCO + FADE
    canais = []
    for _ in range(2):
        x = (ruido(rng, n, -0.35, 250, perfil["brilho"]) * 0.070 +   # chuva
             ruido(rng, n, -1.0, 30, 500) * perfil["grave"])         # ruido marrom
        for _ in range(rng.poisson(perfil["gotas"] * n / SR)):       # gotas
            d = int(SR * rng.uniform(0.004, 0.02)); i = rng.integers(0, n - d)
            t = np.arange(d) / SR
            x[i:i+d] += (np.sin(2*np.pi*rng.uniform(900, 3500)*t)
                         * np.exp(-t * rng.uniform(250, 600)) * rng.uniform(0.01, 0.07))
        canais.append(x)
    return np.stack(canais, axis=1)

def bloco_violeta(rng):
    """Ruido violeta: potencia sobe 6 dB por oitava."""
    n = BLOCO + FADE
    return np.stack([ruido(rng, n, 1.0, 100, 15000) * 0.045 for _ in range(2)], axis=1)

def bloco_cinza(rng):
    """Ruido cinza: inverso da curva A, soa igual em todas as alturas para o ouvido."""
    n = BLOCO + FADE
    f = np.fft.rfftfreq(n, 1 / SR); f[0] = 1
    f2 = f * f
    a = (12194**2 * f2**2) / ((f2 + 20.6**2) * np.sqrt((f2 + 107.7**2) * (f2 + 737.9**2)) * (f2 + 12194**2))
    ganho = np.clip(1 / (a / a.max()), 1, 10) / (1 + (25 / f) ** 4) / (1 + (f / 14000) ** 4)
    canais = []
    for _ in range(2):
        x = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * ganho, n)
        canais.append(x / (np.std(x) + 1e-9) * 0.075)
    return np.stack(canais, axis=1)

def bloco_lareira(rng):
    """Lareira: brasa grave e abafada, com estalos de lenha."""
    n = BLOCO + FADE
    b = np.stack([ruido(rng, n, -1.0, 30, 900) * 0.060 + ruido(rng, n, -0.5, 200, 4000) * 0.006
                  for _ in range(2)], axis=1)
    for _ in range(rng.poisson(14 * n / SR)):
        d = int(rng.integers(40, 400)); i = int(rng.integers(0, n - d)); t = np.arange(d) / SR
        forte = rng.uniform(0.03, 0.10) if rng.random() < 0.9 else rng.uniform(0.12, 0.22)
        estalo = ruido(rng, max(d, 64), 0.2, 400, 9000)[:d] * np.exp(-t * rng.uniform(80, 300)) * forte
        lado = rng.uniform(0.3, 0.7)
        b[i:i+d, 0] += estalo * (1 - lado); b[i:i+d, 1] += estalo * lado
    return b

def bloco_riacho(rng):
    """Riacho: agua correndo com bolhas pequenas."""
    n = BLOCO + FADE
    b = np.stack([ruido(rng, n, -0.4, 250, 6000) * 0.065 for _ in range(2)], axis=1)
    for _ in range(rng.poisson(35 * n / SR)):
        d = int(SR * rng.uniform(0.01, 0.04)); i = int(rng.integers(0, n - d)); t = np.arange(d) / SR
        f0 = rng.uniform(350, 1100)
        bolha = np.sin(2*np.pi*(f0*t + f0*0.5*t*t/(d/SR))) * np.exp(-t * rng.uniform(60, 150)) * rng.uniform(0.008, 0.03)
        b[i:i+d, int(rng.integers(0, 2))] += bolha
    return b

def camadas(rng, amp, incl, baixo, alto):
    return np.stack([ruido(rng, BLOCO + FADE, incl, baixo, alto) * amp for _ in range(2)], axis=1)

def trovoes(rng, b):
    """Trovao distante e suave, de vez em quando."""
    if rng.random() < 0.18:
        d = int(SR * rng.uniform(4, 7)); i = int(rng.integers(0, BLOCO - d)); t = np.arange(d) / SR
        env = (1 - np.exp(-t * 3)) * np.exp(-t * rng.uniform(0.6, 1.0)) * np.minimum(1, (d / SR - t))
        ronco = np.stack([ruido(rng, d, -1.2, 25, 220) for _ in range(2)], axis=1)
        b[i:i+d] += ronco * env[:, None] * rng.uniform(0.08, 0.16)
    return b

def moldar(out, k, som):
    """Efeitos continuos, calculados pelo tempo absoluto (sem emendas)."""
    t = k / SR
    if som == "mar":
        onda = (0.5 - 0.5 * np.cos(2*np.pi*t/9)) ** 2
        onda2 = (0.5 - 0.5 * np.cos(2*np.pi*t/14 + 1.7)) ** 2
        out *= (0.25 + 0.7 * onda + 0.35 * onda2)[:, None]
    if som == "vento":
        rajada = 0.55 + 0.25*np.sin(2*np.pi*t/17) + 0.18*np.sin(2*np.pi*t/7.3 + 2)
        out *= rajada[:, None]
    if som == "grilos":
        for freq, ritmo, fase, vol in ((4200, 1.3, 0.0, 0.060), (3700, 0.9, 0.4, 0.042), (4600, 0.7, 0.7, 0.025)):
            canto = np.clip(np.sin(2*np.pi*ritmo*t + fase*6), 0, 1) ** 4 * np.clip(np.sin(2*np.pi*24*t), 0, 1)
            out += (np.sin(2*np.pi*freq*t) * canto * vol)[:, None]
    if som == "riacho":
        out *= (0.85 + 0.10*np.sin(2*np.pi*0.7*t) + 0.07*np.sin(2*np.pi*1.9*t + 1))[:, None]
    if som == "aviao":
        out += ((0.010*np.sin(2*np.pi*115*t) + 0.006*np.sin(2*np.pi*230*t)) * (0.85 + 0.15*np.sin(2*np.pi*0.03*t)))[:, None]
    if som == "coracao":
        T = 60 / 62                                     # 62 batidas por minuto
        batida = np.zeros_like(t)
        for atraso, forca in ((0.0, 0.32), (0.28, 0.22)):  # "tum-tum"
            p = (t - atraso) % T
            batida += (np.sin(2*np.pi*52*p) + 0.5*np.sin(2*np.pi*104*p)) * np.exp(-p * 22) * forca
        out += batida[:, None]
    if som == "ventilador":
        out += (0.012*np.sin(2*np.pi*100*t) + 0.006*np.sin(2*np.pi*200*t))[:, None]
    if som in BINAURAL:
        base, dif = BINAURAL[som]
        for canal, f in ((0, base), (1, base + dif)):
            if som.endswith("_mix"):
                out[:, canal] += 0.060*np.sin(2*np.pi*f*t) + 0.018*np.sin(2*np.pi*2*f*t)
            else:
                out[:, canal] = 0.070*np.sin(2*np.pi*f*t)   # puro: sem ruido nem harmonicos
    if som in ("f528", "f174", "f285", "f396", "f639", "f741", "f777", "f888"):
        base = int(som[1:])
        tom = 0.050*np.sin(2*np.pi*base*t) + 0.035*np.sin(2*np.pi*(base/2)*t)
        out += (tom * (0.8 + 0.2*np.sin(2*np.pi*0.05*t)))[:, None]
    if som == "f432":
        pulso = 0.8 + 0.2 * np.sin(2*np.pi*0.05*t)
        tom = (0.050*np.sin(2*np.pi*432*t) + 0.040*np.sin(2*np.pi*216*t) + 0.030*np.sin(2*np.pi*108*t))
        out += (tom * pulso)[:, None]
    return out

RESERVA = {"tempestade": "trovao", "trovaolonge": "trovao", "chuvaforte": "chuva", "mata": "chuva", "chuvavento": "chuva", "nevasca": "vento", "neve": "vento"}
def gerar_audio(caminho, segundos, seed, som="chuva"):
    import natureza
    if som in natureza.CENAS:   # chuva, tempestade e neve: gravacoes reais (26/12/2026)
        try: natureza.gravar(caminho, segundos, seed, som); print("Som de gravacoes reais:", som); return
        except Exception as e: print("Gravacoes falharam, usando o som sintetizado:", e); som = RESERVA.get(som, som)
    rng = np.random.default_rng(seed)
    perfil = dict(brilho=rng.uniform(4500, 8000), grave=rng.uniform(0.04, 0.08),
                  gotas=rng.uniform(8, 30))
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(SR),
        "-ac", "2", "-i", "-", "-c:a", "aac", "-b:a", "160k", caminho], stdin=subprocess.PIPE)
    fase = np.linspace(0, np.pi / 2, FADE)[:, None]
    cauda, feito, total, forca = None, 0, int(segundos * SR), 1.0
    while feito < total:
        if som == "violeta":
            b = bloco_violeta(rng)
        elif som == "lareira":
            b = bloco_lareira(rng)
        elif som == "riacho":
            b = bloco_riacho(rng)
        elif som == "aviao":
            b = camadas(rng, 0.11, -0.9, 30, 1500)
        elif som == "coracao":
            b = camadas(rng, 0.035, -1.2, 20, 400)
        elif som == "janela":
            b = bloco(rng, dict(brilho=6000, grave=0.035, gotas=60))
        elif som == "cinza":
            b = bloco_cinza(rng)
        elif som == "verde":
            b = camadas(rng, 0.085, -0.2, 220, 1100)   # ruido verde: centro perto de 500 Hz
        elif som == "azul":
            b = camadas(rng, 0.045, 0.5, 100, 15000)   # ruido azul: sobe 3 dB por oitava
        elif som == "marrom":
            b = camadas(rng, 0.10, -1.0, 25, 6000)
        elif som == "rosa":
            b = camadas(rng, 0.065, -0.5, 30, 14000)
        elif som == "mar":
            b = camadas(rng, 0.085, -0.75, 40, 5000)
        elif som in ("f432", "f528", "f174", "f285", "f396", "f639", "f741", "f777", "f888"):
            b = camadas(rng, 0.012, -0.5, 60, 4000)
        elif som in ("delta", "teta", "delta_mix", "teta_mix"):
            b = camadas(rng, 0.022, -0.6, 40, 6000)
        elif som == "deltamar":
            b = camadas(rng, 0.040, -0.75, 40, 4000)
        elif som == "branco":
            b = camadas(rng, 0.050, 0.0, 60, 11000)
        elif som == "ventilador":
            b = camadas(rng, 0.075, -0.8, 50, 2500)
        elif som == "vento":
            b = camadas(rng, 0.095, -0.9, 80, 1400)
        elif som == "grilos":
            b = camadas(rng, 0.030, -1.0, 30, 2000)
        elif som == "barraca":
            b = bloco(rng, dict(brilho=3500, grave=0.04, gotas=55))
        elif som == "carro":
            b = bloco(rng, dict(brilho=2200, grave=0.11, gotas=18))
        else:
            forca = float(np.clip(forca + rng.normal(0, 0.03), 0.75, 1.2))  # chuva varia devagar
            b = bloco(rng, perfil) * forca
            if som == "trovao":
                b = trovoes(rng, b)
        if cauda is not None:
            b[:FADE] = b[:FADE] * np.sin(fase) + cauda * np.cos(fase)
        cauda = b[BLOCO:].copy()
        out = b[:min(BLOCO, total - feito)].copy()
        k = np.arange(feito, feito + len(out))
        out = moldar(out, k, som)
        out *= np.clip(np.minimum(k / (SR*5), (total - k) / (SR*10)), 0, 1)[:, None]
        ff.stdin.write((np.clip(out, -1, 1) * 32767).astype("<i2").tobytes())
        feito += len(out)
    ff.stdin.close()
    if ff.wait(): raise SystemExit("Erro no ffmpeg (audio)")

LOGO = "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gqaWnqS05rAcUPVc+lzEchqGk1cgdJdA5DkQnAqRRZZJ9BqvOc0iHhx3WAoYJ0szffp4mgjU4E//WwM/K2PFM0jSRxH6RyH4PgLfgzj5BfL1P3CXbxkY+VS2JlDd2ykMAomIqJIwICQioopWzqg9sUzGWl8n371iCZ7oPxk17mT0JS9Hzr0Aglcg1uV45lQErnFS+Tht/JLKAxDXi8g5FOQhhP5nCPB9JHgYz6p5EPfVHxitA+ghr3lEIx0iIqJKw4CQiIjmldJwdi0vHS9IHEluv6AOyfG1iPsE/cnRz30NgSBsdO7iG/cdbeMcEvwpBoBERDSPHP2kSEREVOFsDSI2OnTuzQJF1dJSXp831YYt5fJVVXpszVQWAz99VnYEJSKi+YwBIRERVb0sYJy8w9cvEhEREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREdHsc7P/lEQZkckdf85BZmvbTea1TfV1TeY5RjOV5xVg+rei0wedvX0zmsluy6lsu5LJPpea6vNN5blKpvqcxyJ7vRsdOvc6nPj4+OeXJ5YJ2pcL0GH/aiaPoWM97ieyLWd7Xx3L8023iWyf2Xas+/wIM3yMziTZ3B4c8fjty8W5jnQmn3c8x7p/pnrMTfZzM9Xnmco1zrGcK4iOFQNCIjpmdpLtbPflIKClJYXrkJm8yD8W+nqP5URPGbuo21zc7y09ybFsU5GNHt3d3h64wo8fWphkIzzObM9udtgNjc70WI75uaaf30r9jq4UPFfQQsGAkOaMXH92PY47JcCBvMPwoMeSES+lPzn02NwPuLfetm+2XqxsuWjpqM/VEAieAdAYCQqhIH9A8N3b+10HJn2nVa5fX48wDtEXO0QFN+b71+dU+ryFSNAYCoIkcat39k92e8jWNTVYlMvZNo9ih7CQbefDt/fR6GsarEsRhzGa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da09z0z0WLIbdU1Pn4dIwjG/P4/4YBXPg3o+0vfUN/SEW9Nz30Ses7yttjefisbak8vvbbzP5OHvcxL7ZqRqO1cQEdEElANEmlW6ds66TW5uz7riVbmF8B7Hou/d9vU0tNa346X4WAt5m9L8xGOWjobHCFWyqr9Yo8plF5GdxZERE3Xv0TNNpXUdE80sTOl1jDDR5zncXDxvdkLSkqoJmMy+adey3A579Kms9TpWdpd7sqx8dZq6WI48ljd0ptOxDcrrk6ZqGt/fRJRfr3YdVKVB13Zs6LS0EZ/1kT9zb6d2G5Xp2GZjsY6bZ7ZP7LgfzVG2ZSXuq2N+zyUT+M6tRNZldLMuLZi6yX63T+h7SLvsTrA5knXiPHOS58gpfO4n9LrHM4n3VHKsx+dk9035eavwXEFEREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREREtFD8/6zV5iqaRs44AAAAAElFTkSuQmCC"
AMBAR = (255, 183, 66)

def fonte(tam):
    nomes = ["DejaVuSerif.ttf"]
    try:
        import matplotlib
        nomes.append(os.path.join(matplotlib.get_data_path(), "fonts/ttf/DejaVuSerif.ttf"))
    except ImportError: pass
    for nome in nomes:
        try: return ImageFont.truetype(nome, tam)
        except OSError: pass
    return ImageFont.load_default(tam)

# Tela preta aprovada na TV em 24/12/2026: preto reforcado (Y=8), 1080p e 30 quadros/s.
# Com o preto comum (Y=16) ou 2 quadros/s a luz da TV oscilava ou ficava acesa. NAO MUDAR.
FPS_V, PRETO = 30, 8

def codificar(entrada, filtro, saida):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *entrada, "-vf",
        filtro + ",setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", "-r", str(FPS_V), "-g", str(FPS_V*2), saida], check=True)

def conferir_preto(arquivo, inicio):
    """Trava: para tudo se a tela preta nao for a aprovada na TV."""
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(inicio), "-i", arquivo, "-map", "0:v", "-frames:v", "90",
        "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], capture_output=True, check=True).stdout
    q = np.frombuffer(b, np.uint8).reshape(-1, 1920*1080*3//2)
    y, cor = q[:, :1920*1080], q[:, 1920*1080:]
    if len(q) < 30 or y.max() > PRETO + 2 or cor.min() < 126 or cor.max() > 130 or (q != q[0]).any():
        raise SystemExit(f"Tela preta fora do padrao em {inicio}s (Y {y.min()}-{y.max()}, cor {cor.min()}-{cor.max()}). Nada sera publicado.")
    print("Tela preta conferida em", inicio, "s: Y", y.max())

VIOLETA = (150, 90, 255)

def espectro(d, t, base, altura):
    """Barras que crescem para os agudos, como o espectro do ruido violeta."""
    for lado, x0 in ((0, 50), (1, 990)):
        for i in range(16):
            frac = (lado * 16 + i + 1) / 32
            h = altura * frac * (0.85 + 0.15 * np.sin(t * 2.3 + i * 1.7 + lado))
            x = x0 + i * 15
            d.rounded_rectangle([x, base - h - 6, x + 9, base], radius=4,
                                fill=tuple(int(c * (0.45 + 0.55 * frac)) for c in VIOLETA))

TEMAS = {   # nome na tela, cor de fundo, cor do desenho
    "chuva":   ("GENTLE RAIN",   (8, 14, 28),  (95, 135, 200)),
    "trovao":  ("THUNDER STORM", (10, 9, 20),  (170, 185, 255)),
    "marrom":  ("BROWN NOISE",   (28, 15, 8),  (170, 105, 55)),
    "rosa":    ("PINK NOISE",    (30, 8, 22),  (255, 105, 170)),
    "mar":     ("OCEAN WAVES",   (4, 18, 30),  (50, 150, 180)),
    "f432":    ("432 HZ",        (6, 24, 22),  (70, 215, 180)),
    "violeta": ("VIOLET NOISE",  (14, 6, 32),  VIOLETA),
}

TEMAS.update({
    "barraca":  ("TENT RAIN",    (8, 20, 14),  (120, 190, 130)),
    "carro":    ("CAR RAIN",     (16, 14, 18), (150, 150, 190)),
    "grilos":   ("NIGHT CRICKETS", (6, 18, 10), (150, 210, 100)),
    "vento":    ("NIGHT WIND",   (14, 18, 24), (150, 175, 200)),
    "ventilador": ("FAN NOISE",  (16, 18, 20), (140, 190, 200)),
    "branco":   ("WHITE NOISE",  (20, 20, 24), (215, 215, 225)),
    "lareira":  ("COZY FIREPLACE", (26, 12, 6), (240, 140, 60)),
    "riacho":   ("FOREST STREAM", (6, 20, 22), (90, 190, 200)),
    "janela":   ("RAIN ON WINDOW", (8, 14, 28), (120, 160, 215)),
    "aviao":    ("AIRPLANE CABIN", (14, 16, 24), (160, 175, 210)),
    "coracao":  ("CALM HEARTBEAT", (26, 6, 12), (230, 90, 110)),
    "verde":    ("GREEN NOISE",  (6, 22, 12),  (90, 200, 120)),
    "cinza":    ("GREY NOISE",   (18, 18, 20), (170, 170, 180)),
    "azul":     ("BLUE NOISE",   (6, 12, 32),  (90, 140, 240)),
    "f528":     ("528 HZ",       (26, 20, 6),  (225, 190, 80)),
    "f174":     ("174 HZ",       (12, 10, 30), (140, 130, 235)),
    "f285":     ("285 HZ",       (6, 22, 30),  (90, 190, 225)),
    "f396":     ("396 HZ",       (28, 10, 12), (235, 125, 120)),
    "f639":     ("639 HZ",       (10, 24, 12), (130, 215, 140)),
    "f741":     ("741 HZ",       (8, 14, 34),  (110, 160, 240)),
    "f777":     ("777 HZ",       (24, 16, 4),  (245, 200, 90)),
    "f888":     ("888 HZ",       (22, 8, 30),  (200, 140, 235)),
})
TEMAS.update({   # chuva e neve com gravacoes reais
    "tempestade":  ("HEAVY STORM",     (8, 8, 22),   (125, 130, 240)),
    "chuvaforte":  ("HEAVY RAIN",      (6, 14, 30),  (70, 140, 235)),
    "mata":        ("FOREST RAIN",     (6, 20, 14),  (95, 200, 150)),
    "trovaolonge": ("DISTANT THUNDER", (14, 10, 26), (175, 140, 235)),
    "chuvavento":  ("WINDY RAIN",      (8, 18, 24),  (100, 185, 205)),
    "nevasca":     ("ARCTIC BLIZZARD", (12, 18, 28), (95, 175, 255)),
    "neve":        ("SNOW STORM",      (16, 18, 26), (135, 160, 250)),
})
DESENHO = {"tempestade": "trovao", "trovaolonge": "trovao", "chuvaforte": "chuva", "mata": "chuva", "chuvavento": "chuva", "nevasca": "marrom", "neve": "marrom", "lareira": "marrom", "riacho": "mar", "janela": "chuva", "aviao": "marrom", "coracao": "f432", "verde": "rosa", "cinza": "marrom", "azul": "rosa", "barraca": "chuva", "carro": "chuva", "grilos": "f432", "vento": "marrom",
           "ventilador": "f432", "branco": "rosa", "f528": "f432", "f174": "f432",
           "f285": "f432", "f396": "f432", "f639": "f432",
           "f741": "f432", "f777": "f432", "f888": "f432"}

BINAURAL = {   # tom base (ouvido esquerdo), diferenca em Hz no direito
    "delta": (100.0, 2.0), "teta": (150.0, 5.0), "deltamar": (90.0, 1.5),
    "delta_mix": (100.0, 2.0), "teta_mix": (150.0, 5.0),
}
TEMAS.update({
    "delta":    ("PURE DELTA", (8, 8, 30),  (110, 140, 255)),
    "delta_mix": ("DELTA + NOISE", (8, 8, 30),  (110, 140, 255)),
    "teta_mix": ("THETA + NOISE", (24, 8, 30), (200, 120, 240)),
    "teta":     ("PURE THETA", (24, 8, 30), (200, 120, 240)),
    "deltamar": ("DEEP DELTA",  (4, 14, 34), (80, 170, 220)),
})
DESENHO.update({"delta_mix": "f432", "teta_mix": "f432", "delta": "f432", "teta": "f432", "deltamar": "f432"})

def cena(d, som, t, gotas, miniatura=False):
    """Desenho de fundo que remete ao som escolhido."""
    cor = TEMAS[som][2]
    som = DESENHO.get(som, som)
    escura = tuple(c // 2 for c in cor)
    if som == "violeta":
        espectro(d, t, 700 if miniatura else 600, 430 if miniatura else 420)
    if som in ("chuva", "trovao"):
        for x, y, c, v in gotas:
            yy = (y + v * t) % H
            d.line([(x, yy), (x - 4, yy + c)], fill=escura, width=2 if miniatura else 1)
    if som == "trovao":
        for cx in (90, 210, 330, 950, 1070, 1190):
            d.ellipse([cx - 110, -60, cx + 110, 75 + (cx // 10) % 25], fill=(38, 40, 62))
        brilho = tuple(int(c * (0.8 + 0.2 * np.sin(t * 1.3))) for c in cor)
        for x0 in (175, 1105):
            pts = [(x0, 90), (x0 - 40, 230), (x0 + 5, 230), (x0 - 55, 420), (x0 + 55, 200), (x0 + 8, 200), (x0 + 48, 90)]
            d.polygon(pts, fill=brilho)
    if som in ("marrom", "rosa"):
        freq, vel = (0.022, 0.8) if som == "marrom" else (0.055, 1.6)
        for lado, x0 in enumerate((30, 980)):
            for j in range(7):
                base = 190 + j * 70
                pts = [(x0 + x, base + 24 * np.sin(x * freq + t * vel + j + lado)) for x in range(0, 271, 6)]
                d.line(pts, fill=cor if j % 2 == 0 else escura, width=9 if som == "marrom" else 5, joint="curve")
    if som == "mar":
        d.ellipse([90, 80, 230, 220], fill=(225, 232, 240))
        d.ellipse([130, 65, 270, 205], fill=TEMAS[som][1])
        for j, y0 in enumerate((662, 682, 702)):
            pts = [(x, y0 + 10 * np.sin(x * 0.03 + t * 1.2 + j * 2)) for x in range(0, W + 9, 8)]
            d.polygon(pts + [(W, H), (0, H)], fill=tuple(int(c * (0.45 + 0.22 * j)) for c in cor))
        for lado, x0 in enumerate((40, 1000)):
            for j in range(4):
                pts = [(x0 + x, 380 + j * 62 + 14 * np.sin(x * 0.045 + t * 1.1 + j + lado)) for x in range(0, 241, 6)]
                d.line(pts, fill=escura, width=4, joint="curve")
    if som == "f432":
        for cx in (160, 1120):
            for j in range(6):
                r = 18 + (j * 24 + t * 10) % 144
                forca = 1 - r / 190
                d.ellipse([cx - r, 360 - r, cx + r, 360 + r], outline=tuple(int(c * forca) for c in cor), width=4)

def chover(seed):
    r = random.Random(seed)
    return [(r.randrange(W), r.randrange(H), r.randrange(12, 45), r.randrange(220, 520)) for _ in range(260)]

def abrir_logo(altura=None):
    logo = Image.open(io.BytesIO(base64.b64decode(LOGO))).convert("RGBA")
    if altura:
        logo = logo.resize((int(logo.width * altura / logo.height), altura), Image.LANCZOS)
    return logo

def capa(saida, som, seed):
    """Capa do YouTube (a classica; voltou a ser a oficial em 27/12/2026). A abertura do video segue em 3D."""
    nome, fundo, _ = TEMAS[som]
    img = Image.new("RGB", (W, H), fundo); d = ImageDraw.Draw(img)
    cena(d, som, 1.0, chover(seed), miniatura=True)
    logo = abrir_logo(270)
    img.paste(logo, ((W - logo.width) // 2, 20), logo)
    a, b = nome.split(" ", 1)
    cabe = 1100 if DESENHO.get(som, som) in ("chuva", "trovao") else 620   # nao encosta nos desenhos dos lados
    for texto, y, tam in ((a, 370, 118), (b, 498, 118), ("10 HOURS", 610, 56), ("BLACK SCREEN", 672, 38)):
        while fonte(tam).getlength(texto) > cabe: tam -= 2
        d.text((W/2, y), texto, font=fonte(tam), fill=AMBAR, anchor="mm", stroke_width=3, stroke_fill=fundo)
    img.save(saida, quality=92)

PASTA_3D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "abertura")
POPPINS = os.path.join(PASTA_3D, "Poppins-Bold.ttf")

def _quadro3d(arq, t):
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", os.path.join(PASTA_3D, arq), "-frames:v", "1", "-vf", "scale=in_color_matrix=bt709:in_range=tv",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.uint8).reshape(1080, 1920, 3) / 255.0

def _letreiro(im, xy, s, tam, cor, larg, anc="lm", brilho=None):
    """Letra enorme com sombra; diminui se nao couber."""
    f = ImageFont.truetype(POPPINS, tam)
    while f.getlength(s) > larg: tam -= 4; f = ImageFont.truetype(POPPINS, tam)
    for k, desf, extra in ((( 0, 0, 0, 235), 16, 10), ((*brilho, 150), 26, 0)) if brilho else (((0, 0, 0, 235), 16, 10),):
        c = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(c).text(xy, s, font=f, fill=k, anchor=anc, stroke_width=extra, stroke_fill=k)
        im.alpha_composite(c.filter(ImageFilter.GaussianBlur(desf)))
    ImageDraw.Draw(im).text(xy, s, font=f, fill=cor, anchor=anc)

def _selo(im, x, y, s, tam, fundo, cor, meio=False):
    f = ImageFont.truetype(POPPINS, tam); w = f.getlength(s) + 60; x -= w / 2 if meio else 0; d = ImageDraw.Draw(im)
    d.rounded_rectangle([x, y, x + w, y + tam * 1.5], radius=18, fill=fundo); d.text((x + w / 2, y + tam * .75), s, font=f, fill=cor, anchor="mm")

def capa_3d(saida, som):
    """Miniatura chamativa (aprovada em 25/12/2026): letras enormes sobre a gota em 3D, na cor do som."""
    nome, _, cor = TEMAS[som]; k = [c - .55 * min(cor) for c in cor]; k = np.array([c / max(k) for c in k])
    f = 1 - (1 - np.clip(_quadro3d("agua.mp4", 2.6) * k * 2.6, 0, 1)) * (1 - np.clip(_quadro3d("luz.mp4", 2.6) ** 1.35 * 2.3, 0, 1))
    im = Image.fromarray((f * 255).astype(np.uint8)).crop((160, 150, 1760, 1050)).resize((1920, 1080), Image.BICUBIC)
    yy, xx = np.mgrid[0:1080, 0:1920]
    f = (np.asarray(im) / 255.0) ** 1.25 * np.clip(1.25 - np.hypot((xx - 960) / 1500, (yy - 640) / 820), .12, 1)[..., None]
    im = Image.fromarray((f * 255).astype(np.uint8)).convert("RGBA"); a, b = nome.split(" ", 1)
    _letreiro(im, (960, 205), a, 300, (255, 255, 255), 1700, "mm"); _letreiro(im, (960, 480), b.replace("HZ", "Hz"), 300, (255, 190, 70), 1700, "mm", (255, 150, 40))
    _selo(im, 960, 905, "10 HOURS  BLACK SCREEN", 84, (255, 183, 66), (12, 12, 20), True)
    l = abrir_logo(150); l = l.crop((l.width // 2 - 90, 0, l.width // 2 + 90, 96)); im.alpha_composite(l.resize((230, 123)), (1660, 30))
    im.convert("RGB").resize((W, H), Image.LANCZOS).save(saida, quality=92)

LEMA = "May you rest with ease and wake in peace. Good night."
def abertura_3d(tmp, intro, som, saida, frase=LEMA):
    """Gota caindo na agua, feita em Three.js (laco de 12 s em abertura/). A agua pega a cor do som do dia."""
    nome, _, cor = TEMAS[som]
    letra = lambda tam: ImageFont.truetype(os.path.join(PASTA_3D, "Lora-Variable.ttf"), tam)
    base = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    sombra = Image.new("L", (1920, 1080), 0)
    ImageDraw.Draw(sombra).ellipse([640, 860, 1280, 1120], fill=165)
    base.putalpha(sombra.filter(ImageFilter.GaussianBlur(70)))
    logo = abrir_logo(262); base.alpha_composite(logo, ((1920 - logo.width) // 2, 34))
    d = ImageDraw.Draw(base)
    d.text((960, 352), nome, font=letra(58), fill=AMBAR, anchor="mm", stroke_width=1, stroke_fill=(0, 0, 0))
    d.text((960, 424), frase, font=letra(44), fill=(236, 205, 158), anchor="mm")
    d.text((960, 918), "BLACK SCREEN IN", font=letra(32), fill=AMBAR, anchor="mm")
    for q in range(intro):
        img = base.copy(); resta = intro - q
        ImageDraw.Draw(img).text((960, 992), f"{resta//60}:{resta%60:02d}", font=letra(96), fill=AMBAR, anchor="mm")
        img.save(os.path.join(tmp, f"t{q:03d}.png"), compress_level=1)
    r, g, b = [0.62 * (c / max(cor)) ** 1.6 for c in cor]   # escura, como na amostra aprovada
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", os.path.join(PASTA_3D, "agua.mp4"),
        "-stream_loop", "-1", "-i", os.path.join(PASTA_3D, "luz.mp4"), "-framerate", "1", "-i", os.path.join(tmp, "t%03d.png"), "-filter_complex",
        f"[0:v]scale=in_color_matrix=bt709:in_range=tv,format=gbrp,colorchannelmixer=rr={r:.3f}:gg={g:.3f}:bb={b:.3f}[a];"
        "[1:v]scale=in_color_matrix=bt709:in_range=tv,format=gbrp[l];[a][l]blend=all_mode=screen:shortest=1[c];[c][2:v]overlay=format=gbrp[v];"
        f"[v]fps={FPS_V},scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,fade=t=in:d=1,fade=t=out:st={max(intro-1, 0)}:d=1,"
        "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709[f]", "-map", "[f]", "-t", str(intro),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", "-r", str(FPS_V), "-g", str(FPS_V*2), saida], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", saida], capture_output=True, text=True, check=True).stdout)
    if abs(dur - intro) > 0.1: raise RuntimeError(f"abertura 3D com {dur}s")

def abertura_desenho(tmp, intro, seed, som, saida):
    """Abertura antiga, desenhada: reserva se a 3D falhar."""
    nome, fundo, _ = TEMAS[som]
    logo, gotas = abrir_logo(), chover(seed)
    for q in range(intro * FPS):
        t = q / FPS
        img = Image.new("RGB", (W, H), fundo); d = ImageDraw.Draw(img)
        cena(d, som, t, gotas)
        resta = int(np.ceil(intro - t))
        img.paste(logo, ((W - logo.width) // 2, 20), logo)
        d.text((W/2, 392), nome, font=fonte(46), fill=AMBAR, anchor="mm", stroke_width=2, stroke_fill=fundo)
        d.text((W/2, 440), "BLACK SCREEN IN", font=fonte(24), fill=AMBAR, anchor="mm")
        d.text((W/2, 500), f"{resta//60}:{resta%60:02d}", font=fonte(84), fill=AMBAR, anchor="mm")
        d.text((W/2, 585), "May you rest with ease and wake in peace.", font=fonte(30), fill=AMBAR, anchor="mm")
        d.text((W/2, 630), "Good night.", font=fonte(30), fill=AMBAR, anchor="mm")
        img.save(os.path.join(tmp, f"i{q:05d}.png"))
    codificar(["-framerate", str(FPS), "-i", os.path.join(tmp, "i%05d.png")],
        f"fps={FPS_V},scale=1920:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p,fade=t=out:st={max(intro-1, 0)}:d=1", saida)

def gerar_video(tmp, segundos, seed, som="chuva", frase=LEMA):
    intro = min(INTRO, int(segundos))
    partes = [os.path.join(tmp, "intro.mp4")]
    try:
        abertura_3d(tmp, intro, som, partes[0], frase); print("Abertura 3D pronta")
    except Exception as e:
        print("AVISO: abertura 3D falhou, usando a desenhada:", e)
        abertura_desenho(tmp, intro, seed, som, partes[0])
    resto = int(segundos) - intro
    for nome, dur, vezes in [("preto", 600, resto // 600), ("fim", resto % 600, 1)]:
        if dur and vezes:
            arq = os.path.join(tmp, nome + ".mp4")
            bruto = os.path.join(tmp, "preto.yuv")   # quadro pronto: nenhum conversor de cor mexe nele
            with open(bruto, "wb") as f: f.write(bytes([PRETO]) * (1920*1080) + bytes([128]) * (1920*1080//2))
            codificar(["-stream_loop", "-1", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-video_size", "1920x1080",
                "-framerate", str(FPS_V), "-t", str(dur), "-i", bruto], "null", arq)
            partes += [arq] * vezes
    lista = os.path.join(tmp, "lista.txt")
    with open(lista, "w") as f:
        f.writelines(f"file '{os.path.basename(p)}'\n" for p in partes)
    return lista

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--horas", type=float, default=10)
    a.add_argument("--seed", type=int, default=1, help="mude a cada video")
    a.add_argument("--saida", default="midnight_rain.mp4")
    a.add_argument("--som", choices=list(TEMAS), default="chuva")
    a.add_argument("--capa", help="salva a miniatura neste arquivo")
    a.add_argument("--frase", default=LEMA, help="mensagem na abertura")
    o = a.parse_args()
    if o.capa:
        capa(o.capa, o.som, o.seed); print("Capa classica pronta")   # capa_3d fica guardada, sem uso
    seg = int(o.horas * 3600)
    tmp = tempfile.mkdtemp()
    try:
        audio = os.path.join(tmp, "audio.m4a")
        gerar_audio(audio, seg, o.seed, o.som)
        lista = gerar_video(tmp, seg, o.seed, o.som, o.frase)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lista,
            "-i", audio, "-c", "copy", "-t", str(seg), "-movflags", "+faststart", o.saida], check=True)
        if seg > INTRO + 10:
            for t in (INTRO, seg // 2, seg - 6): conferir_preto(o.saida, max(t, INTRO))
        print("Pronto:", o.saida)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
