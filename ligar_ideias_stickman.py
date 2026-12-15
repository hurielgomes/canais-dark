"""Liga o botão "Buscar ideias" da interface ao gerador de temas virais do Stickman.
Rode na raiz da Fábrica:  python ligar_ideias_stickman.py        (desfazer: python ligar_ideias_stickman.py --desfazer)
Altera SOMENTE a função sugerir_ideias de criar_video.py (insere 8 linhas no início, só vale quando o motor escolhido é o Stickman).
Guarda cópia em criar_video.py.bak_stickman_ideias e confere a sintaxe; se falhar, restaura sozinho."""
import py_compile, re, shutil, sys
from pathlib import Path

alvo = Path.cwd() / "criar_video.py"
bak = alvo.with_name("criar_video.py.bak_stickman_ideias")
MARCA = "# >>> stickman_ideias"
if not alvo.is_file():
    sys.exit("Rode na pasta da Fábrica (onde fica criar_video.py).")
if "--desfazer" in sys.argv:
    if not bak.is_file(): sys.exit("Não há cópia para restaurar.")
    shutil.copy(bak, alvo); sys.exit("Restaurado: criar_video.py voltou ao original.")
bruto = alvo.read_bytes().decode("utf-8"); crlf = "\r\n" in bruto; txt = bruto.replace("\r\n", "\n")
if MARCA in txt:
    sys.exit("Já está ligado. Reinicie a interface (app.py) se o botão ainda gerar ideias do estilo antigo.")
m = re.search(r'def sugerir_ideias\(canal, nome_canal, n, cfg, categoria=None, motor="classico"\):\n(?:    """.*?"""\n)?', txt, re.S)
if not m:
    sys.exit("Não reconheci a função sugerir_ideias deste criar_video.py. Nada foi alterado. Me envie o trecho.")
HOOK = f'''    {MARCA}
    if motor == "stickman":
        try:
            from motores.stickman_ricks.motor import temas as _tm_stickman
            _r = _tm_stickman.sugerir(canal, nome_canal, n, cfg, categoria, titulos_anteriores(nome_canal, RAIZ), RAIZ, info, erro)
            if _r: return _r
        except SystemExit: raise
        except Exception as _e:  # noqa
            info(f"   temas do Stickman indisponíveis ({{str(_e)[:160]}}); usando o gerador padrão.")
    # <<< stickman_ideias
'''
shutil.copy(alvo, bak)
novo = txt[:m.end()] + HOOK + txt[m.end():]
alvo.write_bytes((novo.replace("\n", "\r\n") if crlf else novo).encode("utf-8"))
try:
    py_compile.compile(str(alvo), doraise=True)
except Exception as e:
    shutil.copy(bak, alvo); sys.exit(f"Erro de sintaxe após a alteração ({e}). Original restaurado.")
print(f"OK: {alvo.name} alterado (cópia em {bak.name}). Reinicie a interface e clique em Buscar ideias com o motor Stickman selecionado.")
