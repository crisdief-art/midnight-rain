"""Versao em pe (1080x1920) para o TikTok: contagem de 1:30 e tela preta, 59 minutos.
Uso: python tiktok.py --som trovao --seed 1 --saida tiktok.mp4 [--amostra]"""
import argparse, os, shutil, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import midnight_rain as mr
W, H, F, MIN = 1080, 1920, mr.FPS_V, 59
COR = "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"

def _cabe(caminho, s, tam, larg):
    f = ImageFont.truetype(caminho, tam)
    while f.getlength(s) > larg: tam -= 2; f = ImageFont.truetype(caminho, tam)
    return f

def abertura(tmp, som, saida, intro=mr.INTRO):
    """Mesma gota em 3D dos videos do canal, filmada em pe. Letras fora da area dos botoes e da legenda."""
    nome, _, cor = mr.TEMAS[som]; lora = os.path.join(mr.PASTA_3D, "Lora-Variable.ttf"); letra = lambda t: ImageFont.truetype(lora, t)
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0)); s = Image.new("L", (W, H), 0)
    ImageDraw.Draw(s).ellipse([240, 1290, 840, 1580], fill=150); base.putalpha(s.filter(ImageFilter.GaussianBlur(70)))
    logo = mr.abrir_logo(290); base.alpha_composite(logo, ((W - logo.width) // 2, 150)); d = ImageDraw.Draw(base)
    d.text((W/2, 530), nome, font=_cabe(lora, nome, 92, 900), fill=mr.AMBAR, anchor="mm", stroke_width=1, stroke_fill=(0, 0, 0))
    for y, t in ((624, "May you rest with ease"), (680, "and wake in peace. Good night.")): d.text((W/2, y), t, font=letra(44), fill=(236, 205, 158), anchor="mm")
    d.text((W/2, 1350), "BLACK SCREEN IN", font=letra(44), fill=mr.AMBAR, anchor="mm")
    for q in range(intro):
        im = base.copy(); r = intro - q
        ImageDraw.Draw(im).text((W/2, 1455), f"{r//60}:{r%60:02d}", font=letra(140), fill=mr.AMBAR, anchor="mm"); im.save(os.path.join(tmp, f"t{q:03d}.png"), compress_level=1)
    r, g, b = [0.62 * (c / max(cor)) ** 1.6 for c in cor]; v = lambda n: ["-stream_loop", "-1", "-i", os.path.join(mr.PASTA_3D, n)]; e = "scale=in_color_matrix=bt709:in_range=tv,format=gbrp"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *v("agua-pe.mp4"), *v("luz-pe.mp4"), "-framerate", "1", "-i", os.path.join(tmp, "t%03d.png"), "-filter_complex",
        f"[0:v]{e},colorchannelmixer=rr={r:.3f}:gg={g:.3f}:bb={b:.3f}[a];[1:v]{e}[l];[a][l]blend=all_mode=screen:shortest=1[c];[c][2:v]overlay=format=gbrp[v];"
        f"[v]fps={F},scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,fade=t=in:d=0.5,fade=t=out:st={intro-1}:d=1,{COR}[f]", "-map", "[f]", "-t", str(intro),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(F), "-g", str(F*2), saida], check=True)

def preto(tmp, dur, saida):
    bruto = os.path.join(tmp, "preto.yuv")
    with open(bruto, "wb") as f: f.write(bytes([mr.PRETO]) * (W*H) + bytes([128]) * (W*H//2))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-video_size", f"{W}x{H}", "-framerate", str(F), "-t", str(dur), "-i", bruto,
        "-vf", COR, "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(F), "-g", str(F*2), saida], check=True)

def gerar(som, seed, saida, minutos=MIN):
    tmp = tempfile.mkdtemp(); T = minutos * 60; p = lambda n: os.path.join(tmp, n)
    try:
        mr.gerar_audio(p("a.m4a"), T, seed, som); abertura(tmp, som, p("intro.mp4")); preto(tmp, 60, p("preto.mp4")); preto(tmp, 30, p("meio.mp4"))
        with open(p("l.txt"), "w") as f: f.write("file intro.mp4\nfile meio.mp4\n" + "file preto.mp4\n" * (minutos - 2))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", p("l.txt"), "-i", p("a.m4a"), "-map", "0:v", "-map", "1:a", "-c", "copy", "-t", str(T), "-movflags", "+faststart", saida], check=True)
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", saida], capture_output=True, text=True, check=True).stdout)
        if abs(d - T) > 1: raise SystemExit(f"Duracao errada: {d}s")
        print("Pronto:", saida, d)
    finally: shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--som", choices=list(mr.TEMAS), required=True); a.add_argument("--seed", type=int, default=1); a.add_argument("--saida", default="tiktok.mp4"); a.add_argument("--minutos", type=int, default=MIN)
    o = a.parse_args(); gerar(o.som, o.seed, o.saida, o.minutos)
