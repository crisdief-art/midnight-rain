"""O que muda de um canal para outro nas chamadas curtas do TikTok."""
import midnight_rain as mr
from publicar import SONS, origem, som_do_dia, dia_de_video
HORAS, FIXO = {"youtube": 11, "tiktok": 21}, 900000   # 5 horas de distancia do video longo das 16h
CONVITE = {"youtube": "10 hours with black screen on YouTube: Midnight Rain 777", "tiktok": "The full hour is on this profile, with a sleep timer on screen."}
def legenda(som, final):
    fone = "\n\nStereo headphones required." if som in mr.BINAURAL else ""
    return f"Can't sleep? {mr.TEMAS[som][0]}, just for tonight.\n\n{SONS[som][1]}{fone}\n\n{CONVITE[final]}\n\n#cantsleep #sleepsounds #sleep #relax #asmr\n\n{origem(som)}"
