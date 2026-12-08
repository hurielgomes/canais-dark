"""Prepara smoke test usando o renderer do cartoon-short-kit que acompanha o Ricksclips.
Nao modifica os arquivos originais.
"""
from __future__ import annotations
import argparse, re, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
MOTOR = ROOT / 'motores' / 'stickman_ricks'
ORIGINAL = MOTOR / 'original'
KIT = ORIGINAL / 'kit'
DEST_ROOT = ROOT / 'projetos' / 'stickman_ricks'

def safe_slug(value: str) -> str:
    slug = re.sub(r'[^a-zA-Z0-9_-]+', '-', value.strip()).strip('-_').lower()
    if not slug: raise ValueError('Informe um identificador valido para o projeto.')
    return slug[:64]

def prepare(slug: str, overwrite: bool = False) -> Path:
    slug = safe_slug(slug); project = DEST_ROOT / slug
    if project.exists():
        if not overwrite: raise FileExistsError(f'Projeto ja existe: {project}. Use --overwrite para recriar.')
        shutil.rmtree(project)
    web = project / 'web'; (web / 'lib').mkdir(parents=True)
    # IMPORTANTE: o exemplo soldier pertence ao subkit cartoon-short-kit.
    # Portanto, usa o engine/main/paint/motion/roman desse mesmo subkit.
    for name in ('index.html', 'main.js', 'paint.js', 'motion.js', 'roman.js'):
        shutil.copy2(KIT / 'engine' / name, web / name)
    shutil.copy2(ORIGINAL / 'engine' / 'web' / 'lib' / 'three.module.js', web / 'lib' / 'three.module.js')
    shutil.copy2(KIT / 'example' / 'soldier' / 'story.js', web / 'story.js')
    shutil.copy2(ORIGINAL / 'tools' / 'render_pc.mjs', project / 'render_pc.mjs')
    shutil.copy2(ORIGINAL / 'tools' / 'RENDER.bat', project / 'RENDER.bat')
    shutil.copy2(ORIGINAL / 'tools' / 'package.json', project / 'package.json')
    shutil.copytree(ORIGINAL / 'tools' / 'fonts', project / 'fonts', dirs_exist_ok=True)
    # Gera toonbase.js a partir do TypeScript original do kit e acrescenta roman.js.
    vendor = KIT / 'vendor' / 'toon.ts'
    if not vendor.exists(): raise FileNotFoundError(f'Arquivo original ausente: {vendor}')
    js = r'''const fs = require('node:fs');
const mod = require('node:module');
const src = fs.readFileSync(''' + repr(str(vendor)) + r''', 'utf8');
const out = mod.stripTypeScriptTypes(src, { mode: 'transform' });
fs.writeFileSync(''' + repr(str(web / 'toonbase.js')) + r''', out);
'''
    subprocess.run(['node', '-e', js], check=True, cwd=ROOT)
    (web / 'toon.js').write_text((web / 'toonbase.js').read_text(encoding='utf-8') + '\n' + (web / 'roman.js').read_text(encoding='utf-8'), encoding='utf-8')
    for d in ('Raw', 'Rendered', 'frames'): (project / d).mkdir(exist_ok=True)
    (project / 'script.txt').write_text('TESTE VISUAL ORIGINAL RICKSCLIPS / CARTOON-SHORT-KIT\n\nRoteiro de exemplo do kit, somente para smoke test.\n', encoding='utf-8')
    (project / 'LEIA-ME-TESTE.txt').write_text(
        'SMOKE TEST CORRIGIDO - RICKSCLIPS\n\n'
        'Este projeto usa em conjunto o engine de motores/kit/engine e a historia kit/example/soldier.\n'
        'A funcao romanFront e fornecida pelo roman.js original do subkit.\n\n'
        '1. Abra o terminal nesta pasta.\n'
        '2. Se Playwright ainda nao estiver instalado: npm install --save-dev playwright\n'
        '3. Execute: node render_pc.mjs frames 0-90\n'
        '4. Confira frames/f0000.jpg ate frames/f0090.jpg.\n\n'
        'O render usa Microsoft Edge quando disponivel e tenta Brave/Chromium como fallback.\n'
        'Este teste gera quadros, nao um MP4 final com voz/mixagem/legendas.\n', encoding='utf-8')
    return project

def main() -> int:
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--slug', required=True); ap.add_argument('--overwrite', action='store_true'); a=ap.parse_args()
    try: p=prepare(a.slug,a.overwrite)
    except Exception as e: print(f'ERRO: {e}',file=sys.stderr); return 2
    print(f'Projeto de teste preparado: {p}')
    print('Engine e historia agora pertencem ao mesmo subkit; romanFront incluido em toon.js.')
    print('Execute: node render_pc.mjs frames 0-90')
    return 0
if __name__=='__main__': raise SystemExit(main())
