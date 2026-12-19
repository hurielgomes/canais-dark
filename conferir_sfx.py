"""Confere a pasta de efeitos sonoros:  python conferir_sfx.py [CANAL]
Procura em canais/<CANAL>/sfx e em sfx/ e mostra, por categoria, quantos arquivos há, duração e volume de pico."""
import re, subprocess, sys
from pathlib import Path

RAIZ = Path.cwd()
CANAL = sys.argv[1] if len(sys.argv) > 1 else None
CATS = {"whoosh": ("transição, mergulho, cartão final", 3), "pop": ("rótulos e exclamação", 3), "ding": ("LIKE/HYPE (sem ele usa pop)", 2),
        "impacto": ("batida, queda, tremor", 2), "moeda": ("moedas e notas", 1), "brilho": ("faíscas", 1)}
pastas = ([RAIZ / "canais" / CANAL / "sfx"] if CANAL else []) + [RAIZ / "sfx"]
arqs = [p for d in pastas if d.is_dir() for p in sorted(d.iterdir()) if p.suffix.lower() in (".wav", ".mp3", ".ogg", ".m4a")]
print("Pastas verificadas:", ", ".join(str(p) for p in pastas))
if not arqs:
    sys.exit("Nenhum arquivo de som encontrado. Veja sfx/LEIA.txt (nomes e onde baixar).")

def info(p):
    try:
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout.strip() or 0)
        v = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
        m = re.search(r"max_volume: (-?[\d.]+) dB", v)
        return d, float(m.group(1)) if m else None
    except FileNotFoundError:
        sys.exit("ffmpeg/ffprobe não encontrados no PATH.")

faltam, avisos = [], []
for cat, (uso, ideal) in CATS.items():
    lista = [a for a in arqs if a.stem.lower().startswith(cat)]
    marca = "OK " if len(lista) >= ideal else ("ok~" if lista else "FALTA")
    print(f"\n[{marca}] {cat:8s} {len(lista)} arquivo(s) (ideal {ideal}+)  -> {uso}")
    if not lista and cat not in ("ding",): faltam.append(cat)
    for a in lista:
        d, pico = info(a)
        nota = []
        if d > 2.5: nota.append("longo demais para efeito (>2,5 s)")
        if pico is not None and pico > -1: nota.append("pico muito alto (pode distorcer)")
        if pico is not None and pico < -24: nota.append("muito baixo")
        print(f"      {a.name:28s} {d:4.1f}s  pico {pico if pico is not None else '?'} dB  {'  <- ' + '; '.join(nota) if nota else ''}")
        if nota: avisos.append(a.name)
outros = [a.name for a in arqs if not any(a.stem.lower().startswith(c) for c in CATS)]
if outros: print("\nIgnorados (nome não começa com uma categoria):", ", ".join(outros))
print("\nResumo:", "tudo certo." if not faltam and not avisos else f"faltam categorias: {faltam or 'nenhuma'}; arquivos com aviso: {len(avisos)}.")
