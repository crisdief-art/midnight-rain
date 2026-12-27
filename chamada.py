"""Chamada curta em pe (17 s) para o TikTok, com dois finais: convite para o video longo do perfil (tiktok) ou para o canal (youtube).
Uso: python chamada.py --som trovao --seed 1 --final tiktok --saida chamada.mp4"""
import argparse, os, shutil, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import midnight_rain as mr
from tiktok import LORA, COR, W, H, F, _cabe
T, SR = 17, 48000
CLARO = (244, 226, 192)
FINAIS = {"tiktok": [("Full 60 minutes", 104, mr.AMBAR), ("on this profile.", 84, CLARO)],
          "youtube": [("10 hours,", 104, mr.AMBAR), ("black screen.", 104, mr.AMBAR), ("Midnight Rain 777", 84, CLARO), ("on YouTube", 64, CLARO)],
          "shorts": [("Full 10 hours,", 104, mr.AMBAR), ("black screen.", 104, mr.AMBAR), ("On this channel.", 84, CLARO)]}

def texto(linhas, y, arq, logo=0):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ys = []; d = ImageDraw.Draw(im)
    if logo: l = mr.abrir_logo(logo); im.alpha_composite(l, ((W - l.width) // 2, y - logo - 90))
    s = Image.new("L", (W, H), 0); ds = ImageDraw.Draw(s)
    for t, tam, c in linhas:
        f = _cabe(LORA, t, tam, 860); f.set_variation_by_axes([600]); ys.append((t, f, y, c)); ds.text((W/2, y + 4), t, font=f, fill=230, anchor="mm", stroke_width=6); y += int(tam * 1.28)
    som = Image.new("RGBA", (W, H), (0, 0, 0, 255)); som.putalpha(s.filter(ImageFilter.GaussianBlur(14)))
    im = Image.alpha_composite(som, im); d = ImageDraw.Draw(im)
    for t, f, yy, c in ys: d.text((W/2, yy), t, font=f, fill=c, anchor="mm")
    im.save(arq)

def audio(som, seed, arq):
    """Escolhe, em 4 minutos do som do canal, o trecho em que o momento mais forte cai logo no comeco."""
    mr.gerar_audio(arq + ".m4a", 240, seed, som)
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", arq + ".m4a", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
    p = SR // 10; e = np.sqrt((x[:len(x)//p*p].mean(1).reshape(-1, p) ** 2).mean(1)); n = np.convolve(e, np.ones(8) / 8, "same")
    k = 20 + int(np.argmax(n[20:-(T * 10)])); base = np.median(n); i = k
    while i > 20 and n[i - 1] < n[i] or n[i] > 1.35 * base and i > 20: i -= 1
    raio = n[k] > 1.5 * base; i = min(i, k) if k - i < 40 else k - 10
    ini = max(0, i / 10 - 0.9); print(f"trecho {ini:.1f}s, pico {k/10:.1f}s, pico/fundo {n[k]/base:.2f}")
    return ini, (k / 10 - ini if raio else None)

def gerar(som, seed, final, saida):
    tmp = tempfile.mkdtemp(); p = lambda n: os.path.join(tmp, n)
    try:
        ini, pico = audio(som, seed, p("a")); nome, _, cor = mr.TEMAS[som]
        texto([("Can't sleep?", 150, mr.AMBAR)], 560, p("0.png")); texto([("Headphones on." if som in mr.BINAURAL else "Listen to this.", 104, CLARO)], 740, p("1.png"))
        texto([(nome, 104, mr.AMBAR), ("Breathe in...", 84, CLARO)], 560, p("2.png")); texto([(nome, 104, mr.AMBAR), ("and let the day go.", 84, CLARO)], 560, p("3.png"))
        texto(FINAIS[final], 720, p("4.png"), 380)
        g = np.zeros((H, W, 4), np.uint8); yy = np.linspace(0, 1, H)[:, None]; xx = np.linspace(-1, 1, W)[None]
        g[..., :3] = (205, 215, 255); g[..., 3] = 150 * np.exp(-(yy / 0.42) ** 2 - ((xx - .25) / 0.9) ** 2); Image.fromarray(g).save(p("5.png"))
        quando = [(0, 4.0), (1.3, 4.0), (4.4, 7.6), (7.8, 11.0), (11.4, T + 1)]
        r, gg, b = [1.45 * (c / max(cor)) ** 1.3 for c in cor]; e = "scale=in_color_matrix=bt709:in_range=tv,format=gbrp"
        fl = [f"[0:v]{e},colorchannelmixer=rr={r:.3f}:gg={gg:.3f}:bb={b:.3f}[a];[1:v]{e}[l];[a][l]blend=all_mode=screen[v0]"]; u = "v0"
        if pico is not None:   # um clarao suave, um pouco antes do trovao
            c = max(0.25, pico - 0.9); fl.append(f"[7:v]format=rgba,fade=in:st={c:.2f}:d=0.12:alpha=1,fade=out:st={c+.18:.2f}:d=1.1:alpha=1[c];[v0][c]overlay=format=gbrp[vc]"); u = "vc"
        for k, (a, z) in enumerate(quando):
            ent = "" if k == 0 else f"fade=in:st={a}:d=0.5:alpha=1,"
            fl.append(f"[{k+2}:v]format=rgba,{ent}fade=out:st={z}:d=0.4:alpha=1[t{k}];[{u}][t{k}]overlay=format=gbrp[w{k}]"); u = f"w{k}"
        fl.append(f"[{u}]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,{COR}[f]")
        fl.append(f"[8:a]afade=in:d=0.15,loudnorm=I=-16:TP=-1.5:LRA=11,aresample={SR},afade=out:st={T-1.2}:d=1.2[s]")
        ent = []
        for v in ("agua-pe.mp4", "luz-pe.mp4"): ent += ["-stream_loop", "-1", "-t", str(T), "-i", os.path.join(mr.PASTA_3D, v)]
        for k in range(6): ent += ["-loop", "1", "-framerate", str(F), "-t", str(T), "-i", p(f"{k}.png")]
        subprocess.run(["ffmpeg", "-y", "-v", "error", *ent, "-ss", f"{ini:.2f}", "-t", str(T), "-i", p("a.m4a"), "-filter_complex", ";".join(fl), "-map", "[f]", "-map", "[s]",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-r", str(F), "-c:a", "aac", "-b:a", "192k", "-t", str(T), "-movflags", "+faststart", saida], check=True)
        print("Pronto:", saida)
    finally: shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--som", choices=list(mr.TEMAS), required=True); a.add_argument("--seed", type=int, default=1); a.add_argument("--final", choices=list(FINAIS), required=True); a.add_argument("--saida", default="chamada.mp4")
    o = a.parse_args(); gerar(o.som, o.seed, o.final, o.saida)
