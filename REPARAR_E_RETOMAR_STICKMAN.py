from pathlib import Path
import subprocess, sys

ROOT = Path(__file__).resolve().parent
BLENDER_DIR = ROOT / 'projetos' / 'stickman_ricks' / 'teste-stickman' / 'dynamic' / 'blender'
SCENE = BLENDER_DIR / 'scene.py'
DATA = BLENDER_DIR.parent / 'data'
FRAMES = BLENDER_DIR.parent / 'frames'
BLENDER = Path(r'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe')

if not SCENE.is_file():
    print(f'ERRO: não encontrei {SCENE}')
    print('Execute este arquivo na raiz C:\\ProjetoDark.')
    sys.exit(1)
if not DATA.is_dir():
    print(f'ERRO: pasta de dados não encontrada: {DATA}')
    sys.exit(1)
if not BLENDER.is_file():
    print(f'ERRO: Blender não encontrado em: {BLENDER}')
    print('Edite a variável BLENDER neste arquivo para apontar para seu blender.exe.')
    sys.exit(1)

src = SCENE.read_text(encoding='utf-8')
if 'def _safe_env(' not in src:
    helper = '''\n# Compatibilidade: normaliza os ambientes usados pelo storyboard dinâmico.\ndef _safe_env(value):\n    _names = {\n        "escritorio": "escritorio", "escola": "escola", "rua": "rua",\n        "casa": "casa", "antigo": "antigo", "floresta": "floresta",\n        "espaco": "espaco", "laboratorio": "laboratorio",\n    }\n    return _names.get(str(value or "rua").strip().lower(), "rua")\n\n'''
    anchor = 'def _build_story_set(env):'
    if anchor not in src:
        print('ERRO: não encontrei o ponto de inserção def _build_story_set(env). Nenhuma alteração foi feita.')
        sys.exit(1)
    backup = SCENE.with_suffix('.py.before_safe_env.bak')
    if not backup.exists():
        backup.write_text(src, encoding='utf-8')
    src = src.replace(anchor, helper + anchor, 1)
    SCENE.write_text(src, encoding='utf-8')
    print('Correção aplicada: função _safe_env adicionada ao scene.py.')
else:
    print('A função _safe_env já existe. Mantendo scene.py sem alterações.')

FRAMES.mkdir(parents=True, exist_ok=True)
cmd = [str(BLENDER), '-b', '-P', 'scene.py', '--', '--data', '../data', '--out', '../frames', '--frames', '0-1265', '--aspect', '9:16', '--engine', 'EEVEE', '--samples', '16']
print('\nRetomando somente a etapa de renderização Blender.')
print('Roteiro, narrações, storyboard e exportação de cards serão preservados.')
print('Comando:', subprocess.list2cmdline(cmd), flush=True)
result = subprocess.run(cmd, cwd=str(BLENDER_DIR))
if result.returncode:
    print(f'\nBlender terminou com código {result.returncode}. Os arquivos de roteiro e áudio continuam preservados.')
    sys.exit(result.returncode)
print('\nRender Blender concluído. Os frames estão em:', FRAMES)
