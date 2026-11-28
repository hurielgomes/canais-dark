from pathlib import Path
import sys
ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
TARGET = ROOT / "criar_video.py"
FRAGMENT = Path(__file__).with_name("branding_functions.txt").read_text(encoding="utf-8")
if not TARGET.is_file():
    raise SystemExit("Nao encontrei criar_video.py na pasta informada.")
s = TARGET.read_text(encoding="utf-8")
start_marker, end_marker = "# BRANDING_PATCH_V2_BEGIN", "# BRANDING_PATCH_V2_END"
if start_marker in s and end_marker in s:
    a, b = s.index(start_marker), s.index(end_marker, s.index(start_marker)) + len(end_marker)
    s = s[:a] + FRAGMENT + s[b:]
else:
    a = s.find("def _identidade_canal(canal):")
    b = s.find("\ndef aplicar_logo_miniatura(image_path, canal):", a)
    if a < 0 or b < 0:
        raise SystemExit("Nao localizei bloco de identidade esperado. Arquivo nao foi alterado.")
    s = s[:a] + FRAGMENT + "\n\n" + s[b+1:]
s = s.replace('identidade.setdefault("logo_arquivo", "identidade/logo.png")', 'identidade.setdefault("logo_arquivo", "logo.png")')
s = s.replace('identidade.setdefault("marca_dagua", {"ativa": True, "opacidade": 0.22, "posicao": "inferior_direita", "largura_percentual": 10})', 'identidade.setdefault("marca_dagua", {"ativa": True, "opacidade": 0.62, "posicao": "superior_direita"})')
backup = TARGET.with_suffix(".py.branding_backup")
if not backup.exists():
    backup.write_text(TARGET.read_text(encoding="utf-8"), encoding="utf-8")
TARGET.write_text(s, encoding="utf-8")
print("Patch aplicado. Backup criado:", backup.name)

# Ajusta a indicacao de logo na lista de canais da interface, quando app.py estiver presente.
APP = ROOT / "app.py"
if APP.is_file():
    app_s = APP.read_text(encoding="utf-8")
    # Aplicacao explicita e robusta do fallback da logo no bloco conhecido.
    old = '                    if not logo_path.is_absolute():\n                        logo_path = p / logo_path\n                    saida.append({"nome": p.name, "titulo": identidade.get("nome_exibicao") or c.get("nome", p.name), "nicho": c.get("nicho", ""),\n                                  "duracao": c.get("duracao_alvo_segundos", 60), "logo_configurada": logo_path.is_file()})'
    new = '                    if not logo_path.is_absolute():\n                        logo_path = p / logo_path\n                    if not logo_path.is_file():\n                        logo_path = next((candidate for candidate in (p / "logo.png", p / "identidade" / "logo.png") if candidate.is_file()), logo_path)\n                    saida.append({"nome": p.name, "titulo": identidade.get("nome_exibicao") or c.get("nome", p.name), "nicho": c.get("nicho", ""),\n                                  "duracao": c.get("duracao_alvo_segundos", 60), "logo_configurada": logo_path.is_file()})'
    if old in app_s:
        app_backup = APP.with_suffix(".py.branding_backup")
        if not app_backup.exists():
            app_backup.write_text(app_s, encoding="utf-8")
        app_s = app_s.replace(old, new, 1)
        APP.write_text(app_s, encoding="utf-8")
        print("app.py atualizado para reconhecer logo.png na pasta do canal.")
    else:
        print("Aviso: verificacao de logo em app.py nao foi atualizada (trecho diferente).")
