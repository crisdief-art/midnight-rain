"""O que muda de um canal para outro na versao do TikTok."""
import midnight_rain as mr
from publicar import SONS, origem, som_do_dia
CONTA, HORA, IA, FIXO = "midnightrain777ofc", 16, False, 500000
def legenda(som):
    _, g, t, _ = SONS[som]
    return f"{mr.TEMAS[som][0]} | 59 minutes | Black screen after 1:30\n\n{g}\n{t}\n\nMay you rest with ease and wake in peace. Good night.\n\n10 hours on YouTube: Midnight Rain 777\n\n#sleepsounds #blackscreen #sleep #relax #rainsounds\n\n{origem(som)}"
