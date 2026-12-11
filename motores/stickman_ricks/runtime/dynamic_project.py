"""Build a per-story Ricksclips project using the supplied Ricks Clips Style Kit.

This is an adapter layer: it reuses the original rick.js character renderer,
Blender toon/ink stage, browser camera/card exporter and Blender frame driver.
"""
from __future__ import annotations
import json, re, shutil, hashlib
from pathlib import Path
from typing import Any

ENV_NAMES = {"escritorio":"escritorio", "escola":"escola", "rua":"rua", "casa":"casa", "antigo":"antigo", "floresta":"floresta", "espaco":"espaco", "laboratorio":"laboratorio"}


def _js(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _safe_env(value: str) -> str:
    return ENV_NAMES.get(str(value), "rua")


def _appearance(env: str, secondary: bool = False) -> dict[str, Any]:
    palettes = {
        "escritorio": ("suit", "#2d3f64", "#b5c7d9", "#e2b84f", "fedora"),
        "escola": ("overalls", "#e3a52d", "#466c9a", "#f0e5ce", "spiky"),
        "rua": ("hoodie", "#397e72", "#263c57", "#f2c14e", "beanie"),
        "casa": ("tee", "#c45b48", "#536c86", "#e8dfcf", "hair"),
        "antigo": ("toga", "#eee6d4", "#65417f", "#c6a34a", "laurel"),
        "floresta": ("trench", "#72583e", "#3f684a", "#c69b54", "hood"),
        "espaco": ("uniform", "#263b66", "#e9edf2", "#e0b84f", "pilot"),
        "laboratorio": ("lab", "#f0f2f2", "#668fb4", "#b53b3b", "hair"),
    }
    outfit, top, pants, accent, hat = palettes.get(env, palettes["rua"])
    if secondary:
        top, pants, accent = "#9a4f78", "#4b566d", "#e5a64b"
        outfit = "dress" if env in ("casa", "escola") else ("suit" if env == "escritorio" else outfit)
    result = {"outfit": outfit, "top": top, "pants": pants, "shoes": "#29232a", "trim": accent}
    if hat not in ("hood", "laurel"):
        result["hat"] = hat
        result["hatCol"] = accent
    if env == "antigo": result["sash"] = accent
    if env == "escritorio": result["tie"] = accent
    if env == "laboratorio": result["shirt"] = "#8dbbe4"
    return result


def _action_opts(action: str, mood: str, progress: str = "t") -> dict[str, Any]:
    # `t` is a JS expression in the generated story module.
    mood_expr = {"tensao":"nervous", "comedia":"smug", "drama":"sad", "triunfo":"laugh", "curiosidade":"think"}.get(mood, "think")
    if action == "correr": return {"expr":"nervous", "L":"hang", "R":"hang", "walk":"(t*2.8)%1", "headTilt":"-5+Math.sin(f*.16)*3"}
    if action == "cair": return {"expr":"shock", "L":"up", "R":"up", "headTilt":"18*Math.sin(t*Math.PI)"}
    if action == "apontar": return {"expr":"stern", "L":"hip", "R":"point", "headTilt":"-3"}
    if action == "entregar": return {"expr":"smile", "L":"hang", "R":"hold", "headTilt":"2"}
    if action == "pegar": return {"expr":"think", "L":"hang", "R":"hold", "headTilt":"-7+4*t"}
    if action == "olhar": return {"expr":"think", "L":"chin", "R":"hang", "look":".5*Math.sin(t*3)"}
    if action == "falar": return {"expr":"smile", "L":"hang", "R":"up", "talk":".5+.5*Math.sin(f*.6)"}
    if action == "comemorar": return {"expr":"laugh", "L":"up", "R":"up", "headTilt":"-5+Math.sin(f*.35)*5"}
    if action == "discutir": return {"expr":"angry", "L":"point", "R":"hip", "headTilt":"Math.sin(f*.5)*5"}
    if action == "trabalhar": return {"expr":"stern", "L":"hold", "R":"hold", "headTilt":"-4+Math.sin(f*.2)*2"}
    if action == "pensar": return {"expr":"think", "L":"chin", "R":"hip", "headTilt":"-8"}
    if action == "surpresa": return {"expr":"shock", "L":"up", "R":"up", "headTilt":"8"}
    return {"expr":mood_expr, "L":"hang", "R":"hang", "headTilt":"Math.sin(f*.2)*2"}


def generate_story_js(board: dict[str, Any], durations: list[float] | None = None, fps: int = 30) -> str:
    scenes = board.get("scenes") or []
    if not scenes: raise ValueError("Storyboard sem cenas.")
    durations = durations or []
    cursor = 0
    shots = []
    normalized = []
    for i, sc in enumerate(scenes):
        env = _safe_env(sc.get("environment", "rua"))
        seconds = float(durations[i]) if i < len(durations) else float(sc.get("duration_seconds") or sc.get("duration_frames", 90) / fps)
        frames = max(45, int(round(seconds * fps)))
        a, b = cursor, cursor + frames - 1
        item = {"id": f"s{i+1:02d}", "a": a, "b": b, "set": env, "env": env,
                "action": str(sc.get("action") or "reagir"), "mood": str(sc.get("mood") or "curiosidade"),
                "props": sc.get("props") or [], "camera": str(sc.get("camera") or "plano_aberto"),
                "support": len(sc.get("cast") or []) > 1, "narration": str(sc.get("narration") or "")}
        shots.append({k:item[k] for k in ("id","a","b","set")})
        normalized.append(item); cursor = b + 1
    payload = _js(normalized)
    cast_seed = int(hashlib.sha256(str(board.get("title") or "Ricksclips").encode("utf-8")).hexdigest()[:8], 16)
    return f'''// Generated from the approved script by the Ricksclips dynamic adapter.
export const FPS = {fps}, TOTAL = {cursor}, XF = 8;
const CAST_SEED = {cast_seed};
const DATA = {payload};
export const SHOTS = DATA.map(s => ({{ id:s.id, a:s.a, b:s.b, set:s.set, light:s.mood === 'tensao' ? 'night' : s.mood === 'drama' ? 'golden' : 'day' }}));
export const shotAt = (f) => SHOTS.find(s => f >= s.a && f <= s.b) || SHOTS[SHOTS.length-1];
const clamp = (x,a=0,b=1) => Math.max(a,Math.min(b,x));
const smooth = t => {{ t=clamp(t); return t*t*t*(t*(t*6-15)+10); }};
export const camAt = (f, sid) => {{
  const S = DATA.find(s => s.id === (sid || shotAt(f).id)) || DATA[0];
  const t = clamp((f-S.a)/Math.max(1,S.b-S.a));
  const drift = Math.sin(t*Math.PI*1.35)*0.42;
  const camera = S.camera;
  let z=8.2, y=2.65, fov=43, x=-0.2;
  if (camera === 'macro_detalhe') {{ z=5.4; y=2.0; fov=34; }}
  else if (camera === 'close_rosto') {{ z=4.8; y=2.25; fov=35; }}
  else if (camera === 'plano_conjunto') {{ z=9.4; y=2.9; fov=44; x=-1.2; }}
  else if (camera === 'follow_action') {{ z=7.2; y=2.55; fov=42; x=-1.2+2.4*t; }}
  else {{ z=10.2; y=3.2; fov=47; }}
  return {{ pos:[x+drift,y,z], look:[drift*.35,1.42,0], fov, roll:Math.sin(t*Math.PI*2)*1.2 }};
}};
export const dofAt = (f,sid) => {{ const C=camAt(f,sid); return {{focus:Math.hypot(C.pos[0],C.pos[1]-1.4,C.pos[2]),cinf:8}}; }};
const appearances = {{ hero: DATA.map(s=>s.env).reduce((a,b)=>a||b,'rua') }};
export const actorsAt = (f,T,sid) => {{
  const S = DATA.find(s => s.id === (sid || shotAt(f).id)) || DATA[0];
  const t=clamp((f-S.a)/Math.max(1,S.b-S.a));
  const actionOpts = (() => {{ switch(S.action) {{
    case 'correr': return {{expr:'nervous',L:'hang',R:'hang',walk:(t*2.8)%1,headTilt:-5+Math.sin(f*.16)*3}};
    case 'cair': return {{expr:'shock',L:'up',R:'up',headTilt:18*Math.sin(t*Math.PI),squash:.08*Math.sin(t*Math.PI)}};
    case 'apontar': return {{expr:'stern',L:'hip',R:'point',headTilt:-3}};
    case 'entregar': return {{expr:'smile',L:'hang',R:'hold',propR:'envelope',headTilt:2}};
    case 'pegar': return {{expr:'think',L:'hang',R:'hold',headTilt:-7+4*t}};
    case 'olhar': return {{expr:'think',L:'chin',R:'hang',look:.5*Math.sin(t*3)}};
    case 'falar': return {{expr:'smile',L:'hang',R:'up',talk:.5+.5*Math.sin(f*.6)}};
    case 'comemorar': return {{expr:'laugh',L:'up',R:'up',headTilt:-5+Math.sin(f*.35)*5}};
    case 'discutir': return {{expr:'angry',L:'point',R:'hip',headTilt:Math.sin(f*.5)*5}};
    case 'trabalhar': return {{expr:'stern',L:'hold',R:'hold',headTilt:-4+Math.sin(f*.2)*2}};
    case 'pensar': return {{expr:'think',L:'chin',R:'hip',headTilt:-8}};
    case 'surpresa': return {{expr:'shock',L:'up',R:'up',headTilt:8}};
    default: return {{expr:S.mood==='comedia'?'smirk':S.mood==='tensao'?'nervous':S.mood==='triunfo'?'laugh':'think',L:'hang',R:'hang',headTilt:Math.sin(f*.2)*2}};
  }} }})();
  const hero = {{...actionOpts, blink: ((f+17)%47<2)?1:0, look:actionOpts.look ?? Math.sin(f*.035)*.25}};
  const outfit = S.env==='escritorio'?'suit':S.env==='antigo'?'toga':S.env==='laboratorio'?'lab':S.env==='espaco'?'uniform':S.env==='floresta'?'trench':S.env==='escola'?'overalls':S.env==='casa'?'tee':'hoodie';
  const PALETTES = {{
    escritorio:[{{top:'#2d3f64',pants:'#b5c7d9',tie:'#e2b84f'}},{{top:'#4b334e',pants:'#c2b69c',tie:'#5ca3a5'}},{{top:'#34544b',pants:'#b6c1c9',tie:'#d88a52'}}],
    antigo:[{{top:'#eee6d4',pants:'#65417f'}},{{top:'#e2d2ad',pants:'#784333'}},{{top:'#d5dfd3',pants:'#3e596b'}}],
    laboratorio:[{{top:'#f0f2f2',pants:'#668fb4'}},{{top:'#e7eee7',pants:'#4c7d70'}},{{top:'#f3e9dc',pants:'#66718e'}}],
    espaco:[{{top:'#263b66',pants:'#e9edf2'}},{{top:'#384b6e',pants:'#d8d9d2'}},{{top:'#263d4b',pants:'#d7e1e8'}}],
    escola:[{{top:'#e3a52d',pants:'#466c9a'}},{{top:'#c65b4b',pants:'#456f67'}},{{top:'#8b6ca7',pants:'#d6b85e'}}],
    casa:[{{top:'#c45b48',pants:'#536c86'}},{{top:'#5d8c72',pants:'#66516e'}},{{top:'#b77a3f',pants:'#4d657c'}}],
    rua:[{{top:'#397e72',pants:'#263c57'}},{{top:'#9b5149',pants:'#344c70'}},{{top:'#6b6595',pants:'#3f655f'}}],
    floresta:[{{top:'#72583e',pants:'#3f684a'}},{{top:'#4f6f53',pants:'#72533e'}},{{top:'#8b6543',pants:'#455d48'}}]
  }};
  const choices=PALETTES[S.env]||PALETTES.rua; const palette=choices[CAST_SEED%choices.length];
  const make = (id, x, z, secondary=false) => {{
    const look = secondary ? {{outfit:S.env==='escritorio'?'suit':S.env==='casa'?'dress':outfit,top:'#9a4f78',pants:'#4b566d',shoes:'#29232a'}} : {{outfit, ...palette, shoes:'#29232a'}};
    const op = secondary ? {{expr:S.mood==='comedia'?'laugh':'stern',L:'hip',R:'point',blink:((f+29)%53<2)?1:0,headTilt:Math.sin(f*.22)*3}} : hero;
    const key = JSON.stringify([id,look,op]);
    return {{key,draw:({{g}})=>{{g.save();g.translate(300,900);T.rick(g,look,op);g.restore();}},x,y:0,z,s:1}};
  }};
  const out=[make('protagonista',-0.42,0.15,false)];
  if (S.support) out.push(make('coadjuvante',0.78,-0.55,true));
  return out;
}};
'''


def generate_blender_sets(board: dict[str, Any]) -> str:
    envs = sorted({_safe_env(s.get("environment", "rua")) for s in board.get("scenes", [])}) or ["rua"]
    env_json = _js(envs)
    return f'''# Generated Ricksclips Blender sets. Uses the original kit's toon materials, ink hulls and prop helpers.
import math, json, os
STORY_ENVS = {env_json}
STORYBOARD = json.load(open(os.path.join(DATA, 'storyboard.json'), encoding='utf-8'))
STORY_GROUPS = {{}}
STORY_ANIM = {{}}

def _story_box(parent, name, loc, dims, col, ink=0.012):
    return obj(name, g_box(*dims), mat_toon(col), loc, parent=parent, ink=ink)

def _build_story_set(env):
    G = grp('story_' + env, (0,0,0)); SETS[env] = G; SET_X[env] = 0
    looks = {{'escritorio':('#cbd8e8',0.75,2.0,(1.0,.93,.84)), 'escola':('#c7d8e8',.8,2.2,(1.0,.95,.82)), 'rua':('#c4d7e8',.7,2.5,(1.0,.94,.84)), 'casa':('#e7d7c5',.9,1.7,(1.0,.88,.72)), 'antigo':('#b8c5dc',.7,2.8,(1.0,.78,.58)), 'floresta':('#b7d3c4',.85,1.8,(.82,1.0,.82)), 'espaco':('#1a2342',.25,1.1,(.68,.78,1.0)), 'laboratorio':('#d8e5ed',.8,2.0,(.82,.92,1.0))}}
    SET_LOOK[env] = looks[env]
    floor = mat_toon({{'escritorio':'#6b6259','escola':'#9b8b73','rua':'#777b7e','casa':'#9b7b5c','antigo':'#82786a','floresta':'#496d42','espaco':'#252b42','laboratorio':'#7f929b'}}[env])
    wall = mat_toon({{'escritorio':'#b9c4cc','escola':'#c8d6dc','rua':'#b5a28c','casa':'#d7bfa2','antigo':'#9b8b72','floresta':'#4d7547','espaco':'#303b63','laboratorio':'#d5e2e6'}}[env])
    if env in ('escritorio','escola','casa','laboratorio'):
        room(G, 12, 10, 4.4, wall, floor, ceilcol='#3a3540')
        if env == 'escritorio':
            desk(G, 0, -1.7, '#754a32', 2.8, 1.25, .82); shelf(G,-4.2,-3.8,w=1.7); shelf(G,4.2,-3.8,w=1.7)
            lamp(G,0,3.3,-1.0,energy=210); _story_box(G,'monitor',(0,1.34,-1.7),(.9,.62,.12),'#283b55')
            _story_box(G,'office_chair',(0,.65,-2.8),(.8,1.25,.7),'#34465f')
        elif env == 'escola':
            _story_box(G,'blackboard',(0,2.5,-4.8),(5.5,1.5,.12),'#263f3d')
            for x in (-3,0,3):
                for z in (-1.4,-3.0): desk(G,x,z,'#9b6539',1.5,.8,.72)
            lamp(G,0,3.8,-2.0,energy=170)
        elif env == 'casa':
            _story_box(G,'sofa',(0,.55,-2.9),(3.2,1.0,1.1),'#8b5149'); _story_box(G,'coffee_table',(0,.38,-.8),(2.2,.12,1.0),'#7a4d32')
            _story_box(G,'kitchen_counter',(-3,.95,-4.0),(2.2,1.9,.8),'#d7d4c8'); lamp(G,0,3.4,-1.0,energy=150)
        else:
            desk(G,0,-1.7,'#d5dce0',3.2,1.2,.9); _story_box(G,'lab_bench',(0,1.35,-1.7),(3.2,.7,.12),'#607f8d')
            for x in (-1.0,0,1.0):
                obj('flask',g_sphere(.22,16,10),mat_toon('#82c8d9',.25,.6,'#7bd9e8',.25),(x,1.95,-1.7),parent=G,ink=.008,smooth=True)
            lamp(G,0,3.6,-1.0,energy=190,col=(.75,.88,1.0))
    elif env == 'rua':
        obj('ground',g_plane(32,28),floor,(0,0,0),(-P2,0,0),G,ink=0)
        for i,x in enumerate((-9,-4,2,8)):
            h=4.2+(i%2)*1.2; _story_box(G,'building',(x,h/2,-7),(4.2,h,2.5),['#c96f5d','#e1b968','#79a9b9','#9cb77a'][i])
            for wy in (1.4,2.8): _story_box(G,'window',(x,wy,-5.72),(.7,.8,.05),'#f5dca0')
        _story_box(G,'sidewalk',(0,.08,1),(32,.16,4),'#c8bda9')
        car,wheels=make_car(G,loc=(-4,0,3)); STORY_ANIM[env]=[car,wheels]
        for x in (-7,0,7): lamp(G,x,0,-1,energy=110)
    elif env == 'antigo':
        obj('courtyard',g_plane(24,20),mat_toon('#9b8a6e'),(0,0,0),(-P2,0,0),G,ink=0)
        _story_box(G,'temple_back',(0,3.1,-7),(12,6.2,1.2),'#b6a78d')
        for x in (-4,-2,0,2,4): obj('column',g_cyl(.42,.52,4.5,16),mat_toon('#d6c7a8'),(x,2.25,-5.9),parent=G,ink=.018)
        for x in (-8,8): _story_box(G,'stone_wall',(x,2.0,-3),(1,4,10),'#8d806d')
        lamp(G,-3,4,-1,energy=120,col=(1.0,.72,.45))
    elif env == 'floresta':
        obj('forest_floor',g_plane(36,30),mat_toon('#496b3e'),(0,0,0),(-P2,0,0),G,ink=0)
        for i in range(13):
            x=-12+(i%5)*6; z=-10+(i//5)*5; h=4.5+(i%3)*1.2
            obj('tree_trunk',g_cyl(.22,.34,h,10),mat_toon('#65472e'),(x,h/2,z),parent=G,ink=.012)
            obj('tree_crown',g_sphere(1.7,14,10),mat_toon(['#3d7542','#54894a','#6a9b52'][i%3]),(x,h+.6,z),parent=G,ink=.014,smooth=True)
        for i in range(8): obj('rock',g_sphere(.55,10,8),mat_toon('#77756a'),(-10+i*2.8,.35,3+(i%2)),parent=G,ink=.01)
    elif env == 'espaco':
        obj('platform',g_plane(24,20),mat_toon('#343b52'),(0,0,0),(-P2,0,0),G,ink=.012)
        for x in (-5,-2,2,5): _story_box(G,'console',(x,1.0,-3.2),(1.2,2.0,.65),'#394f77')
        obj('planet',g_sphere(2.5,32,20),mat_toon('#3e78a4',.35,.45,'#244c86',.2),(7,7,-15),parent=G,ink=.02,smooth=True)
        for i in range(30):
            x=((i*37)%19)-9; y=3+(i*13%12); z=-12-(i%4)*2
            obj('star',g_sphere(.045,8,6),mat_emit('#fff4d4',2.0),(x,y,z),parent=G,ink=0,shadow=False)
    # story-specific 3D prop family, placed in the foreground beside the actors
    prop_names = [p for sc in STORYBOARD.get('scenes',[]) if _safe_env(sc.get('environment','rua'))==env for p in sc.get('props',[]) ]
    props = set(prop_names)
    px,pz=1.45,.25
    if 'relogio' in props:
        obj('story_clock',g_cyl(.62,.62,.16,48),mat_toon('#d9c18a'),(px,1.55,pz),parent=G,ink=.018)
        obj('clock_hand',g_box(.045,.43,.035),mat_toon('#382b25'),(px,1.76,pz+.1),parent=G,ink=.006)
    if 'documento' in props:
        obj('story_paper',g_box(.72,.025,.9),mat_toon('#f0e8d4'),(px,.95,pz),parent=G,ink=.008)
    if 'sacola_pao' in props:
        # Saco de papel 3D simples, usando a geometria toon/ink do kit.
        _story_box(G,'story_bread_bag',(px,.95,pz),(.52,.72,.24),'#b98a55')
        _story_box(G,'story_bread_bag_fold',(px,1.34,pz),(.54,.12,.25),'#d1a873')
        obj('story_bread',(g_sphere(.16,12,8)),mat_toon('#d6a04b'),(px,1.12,pz+.16),parent=G,ink=.008,smooth=True)
    if 'telefone' in props:
        _story_box(G,'story_phone',(px,1.05,pz),(.34,.68,.12),'#242a35')
    if 'dinheiro' in props:
        for i in range(5): _story_box(G,'story_cash',(px-.25+i*.12,.95+i*.025,pz),(.52,.045,.28),'#6f9c5c')
        obj('story_coin',g_cyl(.16,.16,.045,24),mat_toon('#e0b13f'),(px+.55,.95,pz),parent=G,ink=.006)
    if 'veiculo' in props:
        make_car(G,loc=(px,0,pz+2.0))
    if 'comida' in props:
        obj('story_bowl',g_cyl(.45,.6,.22,24),mat_toon('#d9e0e4'),(px,.88,pz),parent=G,ink=.012)
        obj('story_food',g_sphere(.32,16,10),mat_toon('#d88a39'),(px,1.08,pz),parent=G,ink=.008)
    if 'ferramenta' in props:
        obj('story_hammer',g_box(.14,.65,.16),mat_toon('#805333'),(px,1.15,pz),parent=G,ink=.012)
        obj('story_hammer_head',g_box(.55,.18,.24),mat_toon('#7e858b'),(px,1.48,pz),parent=G,ink=.012)
    if 'arma' in props:
        obj('story_sword',g_box(.10,1.3,.12),mat_toon('#aeb9c4'),(px,1.25,pz),parent=G,ink=.014)
        obj('story_hilt',g_box(.55,.12,.22),mat_toon('#805333'),(px,.68,pz),parent=G,ink=.012)
    if 'computador' in props:
        _story_box(G,'story_monitor',(px,1.45,pz),(.9,.68,.12),'#344d72')
    if 'caixa' in props:
        _story_box(G,'story_box',(px,1.0,pz),(.85,.85,.85),'#b98242')
    if 'livro' in props:
        _story_box(G,'story_book',(px,.98,pz),(.72,.14,.9),'#9a3940')
    STORY_GROUPS[env]=G

for _env in STORY_ENVS: _build_story_set(_env)

def animate_sets(f,setname):
    for _key,_group in SETS.items(): show(_group,_key==setname)
    if setname in STORY_ANIM:
        _car,_wheels=STORY_ANIM[setname]; _car.location.x=-4+math.sin(f*.035)*2.0
        for _w in _wheels: _w.rotation_euler.x=f*.12
'''


def prepare_dynamic_workspace(project: Path, original: Path, board: dict[str, Any], durations: list[float] | None = None) -> tuple[int, Path]:
    project = project.resolve(); original = original.resolve()
    if not (original / "blender" / "parts" / "f_drive.py").is_file():
        raise FileNotFoundError(f"Kit Ricksclips incompleto em {original}")
    scenes = board.get("scenes") or []
    if not scenes: raise ValueError("Storyboard sem cenas.")
    work = project / "dynamic"
    if work.exists(): shutil.rmtree(work)
    (work / "web").mkdir(parents=True); (work / "data").mkdir(); (work / "frames").mkdir()
    shutil.copytree(original / "blender", work / "blender")
    # Keep the installed Playwright from the already validated demo project.
    demo_modules = project / "node_modules"
    if demo_modules.is_dir(): shutil.copytree(demo_modules, work / "node_modules", dirs_exist_ok=True)
    shutil.copy2(original / "blender" / "export.mjs", work / "export.mjs")
    shutil.copy2(original / "blender" / "web" / "export.html", work / "web" / "export.html")
    shutil.copy2(original / "blender" / "web" / "export_page.js", work / "web" / "export_page.js")
    shutil.copy2(original / "blender" / "web" / "textures.js", work / "web" / "textures.js")
    (work / "web" / "toon.js").write_text("\n".join([
        (original / "engine" / "web" / "toonbase.js").read_text(encoding="utf-8"),
        (original / "characters" / "rick.js").read_text(encoding="utf-8"),
        (original / "characters" / "rick_ext.js").read_text(encoding="utf-8"),
    ]), encoding="utf-8")
    (work / "web" / "story.js").write_text(generate_story_js(board, durations), encoding="utf-8")
    (work / "data" / "storyboard.json").write_text(json.dumps(board, ensure_ascii=False, indent=2), encoding="utf-8")
    (work / "blender" / "parts" / "d_sets_story.py").write_text(generate_blender_sets(board), encoding="utf-8")
    total = sum(max(45, int(round((float(durations[i]) if durations and i < len(durations) else float(s.get("duration_frames",90)/30))*30))) for i,s in enumerate(scenes))
    return total, work
