import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "motores" / "stickman_ricks" / "runtime" / "dynamic_project.py"
spec = importlib.util.spec_from_file_location("dynamic_project", RUNTIME)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def sample_board():
    return {"title":"O relógio do escritório", "scenes":[
        {"id":"scene_01","environment":"escritorio","action":"correr","mood":"comedia","props":["relogio"],"camera":"macro_detalhe","cast":["protagonista","coadjuvante"],"narration":"O funcionário corre para o relógio."},
        {"id":"scene_02","environment":"antigo","action":"apontar","mood":"tensao","props":["documento"],"camera":"plano_aberto","cast":["protagonista"],"narration":"O rei aponta para o documento."},
    ]}


def test_story_module_is_dynamic_ricks_renderer():
    js = mod.generate_story_js(sample_board(), [2.0, 2.5])
    assert "T.rick(g,look,op)" in js
    assert "export const actorsAt" in js
    assert "romanFront" not in js
    assert "TOTAL = 135" in js
    assert '"set":"escritorio"' in js and '"set":"antigo"' in js


def test_blender_sets_use_original_toon_helpers_and_story_props():
    py = mod.generate_blender_sets(sample_board())
    assert "mat_toon" in py and "g_box" in py and "room(G" in py
    assert "story_clock" in py and "STORY_ENVS" in py
    compile(py, "d_sets_story.py", "exec")


def test_storyboard_without_known_environment_falls_back_to_street():
    board = {"scenes":[{"environment":"unknown","action":"reagir","mood":"curiosidade","cast":["protagonista"]}]}
    js = mod.generate_story_js(board, [2.0])
    assert '"set":"rua"' in js
