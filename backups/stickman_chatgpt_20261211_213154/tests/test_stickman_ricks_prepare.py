from pathlib import Path
import importlib.util

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'motores' / 'stickman_ricks' / 'prepare_project.py'
spec = importlib.util.spec_from_file_location('stickman_prepare', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

def test_slug_normalization():
    assert mod.safe_slug(' Teste Stickman! ') == 'teste-stickman'

def test_prepare_uses_matching_kit_engine(tmp_path, monkeypatch):
    # Teste estrutural e isolado com cópia temporária do pacote original.
    root = tmp_path / 'repo'; original = root / 'motores' / 'stickman_ricks' / 'original'
    kit = original / 'kit'; (kit/'engine').mkdir(parents=True); (kit/'vendor').mkdir(); (kit/'example'/'soldier').mkdir(parents=True)
    (kit/'engine'/'index.html').write_text('<html></html>')
    (kit/'engine'/'main.js').write_text('import * as T from "./toon.js";')
    (kit/'engine'/'paint.js').write_text('export const x=1;')
    (kit/'engine'/'motion.js').write_text('export const x=1;')
    (kit/'engine'/'roman.js').write_text('export const romanFront = () => {};')
    (kit/'vendor'/'toon.ts').write_text('export const base = 1;')
    (kit/'example'/'soldier'/'story.js').write_text('T.romanFront();')
    (original/'engine'/'web'/'lib').mkdir(parents=True); (original/'engine'/'web'/'lib'/'three.module.js').write_text('export const THREE=1;')
    (original/'tools'/'fonts').mkdir(parents=True); (original/'tools'/'fonts'/'font.ttf').write_bytes(b'x')
    for f, content in [('render_pc.mjs',''),('RENDER.bat',''),('package.json','{}')]: (original/'tools'/f).write_text(content)
    monkeypatch.setattr(mod, 'ROOT', root); monkeypatch.setattr(mod, 'MOTOR', root/'motores'/'stickman_ricks'); monkeypatch.setattr(mod, 'ORIGINAL', original); monkeypatch.setattr(mod, 'KIT', kit); monkeypatch.setattr(mod, 'DEST_ROOT', root/'projetos'/'stickman_ricks')
    # Evita depender do Node no teste unitário: simula conversão TS.
    import subprocess
    old_run = subprocess.run
    def fake_run(args, check, cwd):
        target = mod.DEST_ROOT/'smoke'/'web'/'toonbase.js'; target.write_text('export const base=1;')
    monkeypatch.setattr(subprocess, 'run', fake_run)
    p = mod.prepare('smoke')
    bundle = (p/'web'/'toon.js').read_text()
    assert 'romanFront' in bundle
    assert (p/'web'/'main.js').exists()
    assert 'romanFront' in (p/'web'/'story.js').read_text()
