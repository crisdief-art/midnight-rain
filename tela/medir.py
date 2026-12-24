"""Confere a tela preta de um video pronto (nao envia nada)."""
import subprocess, sys, numpy as np
f = sys.argv[1]
d = float(subprocess.check_output(f'ffprobe -v error -show_entries format=duration -of csv=p=0 {f}', shell=True))
N = 1920*1080; n = N*3//2; ok = True
print(subprocess.check_output(f'ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate,duration,color_range -of compact {f}', shell=True, text=True))
for t in [90.0, 100, 685, 1290, d*.25, d*.5, d*.75, d-12]:
    if not 90 <= t < d: continue
    p = subprocess.Popen(f'ffmpeg -v error -ss {t} -t 10 -i {f} -map 0:v -f rawvideo -pix_fmt yuv420p -', shell=True, stdout=subprocess.PIPE)
    k = mud = 0; lo, hi, cl, ch = 255, 0, 255, 0; ant = None
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        a = np.frombuffer(b, np.uint8); k += 1
        lo, hi = min(lo, a[:N].min()), max(hi, a[:N].max()); cl, ch = min(cl, a[N:].min()), max(ch, a[N:].max())
        if ant is not None and not np.array_equal(a, ant): mud += 1
        ant = a
    bom = k > 200 and hi <= 10 and cl >= 126 and ch <= 130 and mud == 0; ok &= bom
    print('CONFERE' if bom else 'PROBLEMA', 'em', round(t), 's: quadros', k, 'Y', lo, hi, 'cor', cl, ch, 'mudancas', mud)
print('RESULTADO', 'OK' if ok else 'FALHOU'); sys.exit(not ok)
# Thu Dec 24 04:16:37 -03 2026
