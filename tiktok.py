"""Versao em pe (1080x1920) para o TikTok: imagem e contagem regressiva do comeco ao fim, 59 minutos (sem tela preta).
Uso: python tiktok.py --som trovao --seed 1 --saida tiktok.mp4"""
import argparse, datetime as dt, os, shutil, subprocess, tempfile, textwrap
import frases
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import midnight_rain as mr
W, H, F, MIN = 1080, 1920, mr.FPS_V, 59
LORA = os.path.join(mr.PASTA_3D, "Lora-Variable.ttf")
COR = "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"

def _cabe(caminho, s, tam, larg):
    f = ImageFont.truetype(caminho, tam)
    while f.getlength(s) > larg: tam -= 2; f = ImageFont.truetype(caminho, tam)
    return f

def cena(tmp, som, saida):
    """Laco de 12 s: a gota em 3D filmada em pe, na cor do som, com logo e nome. Letras fora da area dos botoes e da legenda."""
    nome, _, cor = mr.TEMAS[som]; letra = lambda t: ImageFont.truetype(LORA, t)
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0)); s = Image.new("L", (W, H), 0)
    ImageDraw.Draw(s).ellipse([240, 1290, 840, 1580], fill=150); base.putalpha(s.filter(ImageFilter.GaussianBlur(70)))
    logo = mr.abrir_logo(290); base.alpha_composite(logo, ((W - logo.width) // 2, 150)); d = ImageDraw.Draw(base)
    d.text((W/2, 530), nome, font=_cabe(LORA, nome, 92, 900), fill=mr.AMBAR, anchor="mm", stroke_width=1, stroke_fill=(0, 0, 0))
    frase = frases.do_dia(dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date())   # a mesma mensagem do video do YouTube
    for y, t in zip((630, 688, 746), textwrap.wrap(frase, max(16, len(frase) // 2 + 5))): d.text((W/2, y), t, font=_cabe(LORA, t, 48, 860), fill=(236, 205, 158), anchor="mm")
    d.text((W/2, 1345), "SLEEP TIMER", font=letra(44), fill=mr.AMBAR, anchor="mm"); base.save(os.path.join(tmp, "base.png"))
    r, g, b = [0.62 * (c / max(cor)) ** 1.6 for c in cor]; e = "scale=in_color_matrix=bt709:in_range=tv,format=gbrp"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(mr.PASTA_3D, "agua-pe.mp4"), "-i", os.path.join(mr.PASTA_3D, "luz-pe.mp4"), "-i", os.path.join(tmp, "base.png"), "-filter_complex",
        f"[0:v]{e},colorchannelmixer=rr={r:.3f}:gg={g:.3f}:bb={b:.3f}[a];[1:v]{e}[l];[a][l]blend=all_mode=screen[c];[c][2:v]overlay=format=gbrp[v];"
        f"[v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,{COR}[f]", "-map", "[f]", "-frames:v", str(12*F), "-c:v", "libx264", "-preset", "veryfast", "-crf", "10", "-bf", "0", "-r", str(F), saida], check=True)

TX, TY, TW, TH = 240, 1375, 600, 160   # faixa da contagem
def contagem(seg):
    """Numeros em casas fixas, para nada tremer quando o numero muda."""
    im = Image.new("RGBA", (TW, TH), (0, 0, 0, 0)); d = ImageDraw.Draw(im); f = ImageFont.truetype(LORA, 140); s = f"{seg//60}:{seg%60:02d}"
    larg = [44 if c == ":" else 88 for c in s]; x = (TW - sum(larg)) / 2
    for c, l in zip(s, larg): d.text((x + l/2, 125), c, font=f, fill=mr.AMBAR, anchor="ms"); x += l
    return im.tobytes()

def gerar(som, seed, saida, minutos=MIN):
    tmp = tempfile.mkdtemp(); T = minutos * 60; p = lambda n: os.path.join(tmp, n)
    try:
        mr.gerar_audio(p("a.m4a"), T, seed, som); cena(tmp, som, p("laco.mkv"))
        ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", p("laco.mkv"), "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{TW}x{TH}", "-r", "1", "-i", "-", "-i", p("a.m4a"),
            "-filter_complex", f"[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[n];[0:v][n]overlay={TX}:{TY}:eof_action=repeat:format=yuv420,{COR}[v]", "-map", "[v]", "-map", "2:a",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-maxrate", "3500k", "-bufsize", "7000k", "-r", str(F), "-g", str(F*4), "-c:a", "copy", "-t", str(T), "-movflags", "+faststart", saida], stdin=subprocess.PIPE)
        for q in range(T): ff.stdin.write(contagem(MIN * 60 - q))
        ff.stdin.close()
        if ff.wait(): raise SystemExit("Erro no ffmpeg (video)")
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", saida], capture_output=True, text=True, check=True).stdout)
        if abs(d - T) > 1: raise SystemExit(f"Duracao errada: {d}s")
        print("Pronto:", saida, d)
    finally: shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--som", choices=list(mr.TEMAS), required=True); a.add_argument("--seed", type=int, default=1); a.add_argument("--saida", default="tiktok.mp4"); a.add_argument("--minutos", type=int, default=MIN)
    o = a.parse_args(); gerar(o.som, o.seed, o.saida, o.minutos)
