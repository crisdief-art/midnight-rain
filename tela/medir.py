"""Mede o preto que o robo diario produz neste computador (nao envia nada)."""
import subprocess, sys, os, numpy as np
sys.path.insert(0, '.')
import midnight_rain as m
print(subprocess.run('ffmpeg -version', shell=True, capture_output=True, text=True).stdout.split('\n')[0])
def medir(f, ini):
    p = subprocess.Popen(f'ffmpeg -v error -ss {ini} -i {f} -f rawvideo -pix_fmt yuv420p -', shell=True, stdout=subprocess.PIPE)
    n = 1280*720*3//2; ant = None; k = mud = 0; tipos = {}
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        a = np.frombuffer(b, np.uint8); Y = a[:921600]; U = a[921600:1152000]; V = a[1152000:]
        c = tuple(int(x) for x in (Y.min(), Y.max(), U.min(), U.max(), V.min(), V.max()))
        tipos[c] = tipos.get(c, 0) + 1
        if ant is not None and not np.array_equal(a, ant): mud += 1; print('  muda no quadro', k) if mud < 12 else None
        ant = a; k += 1
    print('MEDIDA', f, 'quadros', k, 'mudancas', mud, 'YminYmax Umin Umax Vmin Vmax:', tipos)
for som in ('f432', 'violeta'):
    os.makedirs('w', exist_ok=True)
    m.gerar_video('w', 240, 5, som)
    subprocess.run(f'ffmpeg -v error -y -f concat -safe 0 -i w/lista.txt -c copy {som}.mp4', shell=True, check=True)
    medir(som + '.mp4', 91)
    subprocess.run(f'ffmpeg -v error -y -i {som}.mp4 -c:v libx264 -b:v 60k -maxrate 90k -bufsize 180k -g 11 re_{som}.mp4', shell=True)
    medir(f're_{som}.mp4', 91)
