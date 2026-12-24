import subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
W,H,F=1280,720,30
f=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',s)
p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt yuv420p -s {W}x{H} -r {F} -i - -f lavfi -i anoisesrc=c=brown:a=0.05:r=48000 -shortest -c:v libx264 -preset veryfast -crf 12 -g 60 -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 96k -movflags +faststart teste-tela-preta.mp4'.split(),stdin=subprocess.PIPE)
def q(y): return np.full(W*H,y,np.uint8)
for n in (1,2,3,4):
    im=Image.new('L',(W,H),0);d=ImageDraw.Draw(im);d.text((W/2,330),f'TESTE {n}',font=f(110),fill=150,anchor='mm');d.text((W/2,440),'2 minutos de tela preta',font=f(34),fill=120,anchor='mm')
    c=(16+np.asarray(im).astype(int)*219//255).astype(np.uint8).ravel()
    y=q({1:16,2:17,3:18,4:16}[n])
    if n==4:
        y=y.reshape(H,W);y[704:712,1264:1272]=26;y=y.ravel()
    uv=np.full(W*H//2,128,np.uint8).tobytes()
    for a,k in((c,6*F),(y,120*F)):
        b=a.tobytes()+uv
        for _ in range(k):p.stdin.write(b)
p.stdin.close();print('rc',p.wait())
def med(f,t):
    r=np.frombuffer(subprocess.run(f'ffmpeg -v error -ss {t} -t 20 -i {f} -vf fps=5 -f rawvideo -pix_fmt yuv420p -',shell=True,capture_output=True).stdout,np.uint8).reshape(-1,W*H*3//2)
    return len(r),'Y',int(r[:,:W*H].min()),int(r[:,:W*H].max()),'cor',int(r[:,W*H:].min()),int(r[:,W*H:].max()),'mudou entre quadros',int((r[1:]!=r[:-1]).any(1).sum())
for i in range(4):print(i+1,med('teste-tela-preta.mp4',126*i+40))
