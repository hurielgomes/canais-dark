# Blender stage, part 4 (substitui d_sets_example.py): cenários, objetos, placas e efeitos lidos de data/plan.json.
SETS = {}; SET_X = {}; SET_LOOK = {}
SK = json.load(open(os.path.join(DATA, 'plan.json'), encoding='utf-8')) if not DEMO else {'biblia': {'cenarios': [], 'objetos': []}, 'shots': []}
SK_BASE = {}; SK_LIFE = {}; SK_OBJ = {}
T = mat_toon

def sk_shade(c, k):
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(int(c[i:i + 2], 16) * k))) for i in (1, 3, 5))
def bx(g, w, h, d, c, p, ink=0.01, r=0.025, rot=(0, 0, 0)):
    return obj('b', g_rbox(w, h, d, min(r, min(w, h, d) / 3), 2), T(c), p, rot, g, ink=ink)
def cy(g, rt, rb, h, c, p, ink=0.008, seg=18, rot=(0, 0, 0)):
    return obj('c', g_cyl(rt, rb, h, seg), T(c), p, rot, g, ink=ink)
def sp(g, r, c, p, ink=0.01):
    return obj('s', g_sphere(r, 16, 12), T(c), p, parent=g, ink=ink, smooth=True)

# ---------- peças: cada uma desenhada em torno de (0,0,0) no chão ----------
def pc_gol(g, c, life):
    # trave: dois postes + travessão + rede translúcida atrás (largura 4,8 m; altura 2,1 m)
    for x in (-2.4, 2.4): cy(g, 0.06, 0.06, 2.1, '#f4f4ee', (x, 1.05, 0), 0.01)
    cy(g, 0.06, 0.06, 4.86, '#f4f4ee', (0, 2.1, 0), 0.01, rot=(0, 0, P2))
    for x in (-2.4, 2.4): cy(g, 0.035, 0.035, 1.3, '#d9d9d2', (x, 1.9, -0.65), 0.004, rot=(P2, 0, 0))           # varões do teto
    for x in (-2.4, 2.4): cy(g, 0.04, 0.04, 1.4, '#d9d9d2', (x, 0.7, -1.3), 0.004)
    cy(g, 0.035, 0.035, 4.8, '#d9d9d2', (0, 1.4, -1.3), 0.004, rot=(0, 0, P2))
    rede = mat_fade('#ffffff'); set_alpha(rede, 0.18)
    obj('rede', g_plane(4.8, 1.4), rede, (0, 0.7, -1.3), parent=g, ink=0, shadow=False)
    for sx in (-2.4, 2.4): obj('rede', g_plane(1.3, 1.9), rede, (sx, 0.95, -0.65), (0, P2, 0), g, ink=0, shadow=False)
    for k in range(-11, 12): bx(g, 0.012, 1.4, 0.012, '#ffffff', (k * 0.2, 0.7, -1.29), 0, 0.004)
    for y in (0.35, 0.7, 1.05): bx(g, 4.8, 0.012, 0.012, '#ffffff', (0, y, -1.29), 0, 0.004)
def pc_arquibancada(g, c, life):
    rnd = random.Random(int(abs(hash(('arq', c or 'x'))) % 9973)).uniform
    cores = ['#e2453c', '#f2c14e', '#2f7bd9', '#ffffff', '#3fa35a', '#8a3fd1', '#f08a24']
    for t in range(4):
        topo = 0.7 + t * 0.75; z = -t * 1.15
        bx(g, 17, topo, 1.2, '#b9b3a6' if t % 2 else '#aaa498', (0, topo / 2, z), 0.012, 0.02)
        for k in range(21):
            x = -8 + k * 0.8 + rnd(-0.12, 0.12)
            tor = grp('torcedor', (x, topo, z + 0.1), parent=g); tor['y0'] = topo; life.append(('torcida', tor, rnd(0, 6.28)))
            cor = cores[(k + t * 3) % len(cores)]
            sp(tor, 0.27, cor, (0, 0.3, 0), 0.008); sp(tor, 0.19, '#f4e6d8', (0, 0.7, 0.02), 0.008)
    for k in range(-4, 5): bx(g, 1.8, 0.7, 0.08, cores[k % len(cores)], (k * 1.95, 0.35, 1.0), 0.008)               # painéis de publicidade
def pc_casa(g, c, life):
    c = c or '#d9776a'; bx(g, 2.4, 2.4, 1.8, c, (0, 1.2, 0), 0.016)
    obj('roof', g_rbox(2.8, 0.9, 2.1, 0.05, 2, 0.15, 1.0), T('#7a3b2e'), (0, 2.85, 0), parent=g, ink=0.014)
    for i in range(7): bx(g, 2.42, 0.025, 0.02, sk_shade(c, 0.78), (0, 0.3 + i * 0.3, 0.91), 0)
    bx(g, 0.6, 1.1, 0.08, '#5a3420', (-0.55, 0.55, 0.93)); sp(g, 0.04, '#e5c158', (-0.36, 0.55, 0.99), 0.004)
    for x in (0.25, 0.85):
        bx(g, 0.46, 0.56, 0.05, '#ffe9a8', (x, 1.45, 0.93)); bx(g, 0.04, 0.56, 0.03, '#f6f3ee', (x, 1.45, 0.97), 0); bx(g, 0.46, 0.04, 0.03, '#f6f3ee', (x, 1.45, 0.97), 0)
        bx(g, 0.56, 0.07, 0.16, '#f6f3ee', (x, 1.12, 0.97), 0.006)
        for k in range(3): sp(g, 0.06, ['#e2453c', '#f2c14e', '#8a3fd1'][k], (x - 0.15 + k * 0.15, 1.2, 1.0), 0.004)
    bx(g, 0.3, 0.7, 0.3, '#8a4a3a', (0.8, 3.0, -0.2))
def pc_predio(g, c, life):
    c = c or '#79a9b9'; bx(g, 2.6, 5.2, 2.0, c, (0, 2.6, 0), 0.018); bx(g, 2.85, 0.2, 2.2, sk_shade(c, 0.7), (0, 5.25, 0))
    for r in range(4):
        for x in (-0.75, 0, 0.75):
            bx(g, 0.45, 0.65, 0.05, '#f5dca0' if (r + int(x * 4)) % 3 else '#6d93b5', (x, 1.0 + r * 1.15, 1.03), 0.007)
            bx(g, 0.55, 0.07, 0.12, '#f0e8d4', (x, 0.63 + r * 1.15, 1.04), 0.005)
def pc_arvore(g, c, life):
    cy(g, 0.12, 0.18, 1.7, '#6a4428', (0, 0.85, 0)); top = grp('copa', (0, 2.2, 0), parent=g); life.append(('balanca', top, 0))
    for p, r in (((0, 0, 0), 0.85), ((-0.55, -0.2, 0.2), 0.55), ((0.55, -0.1, 0.1), 0.6), ((0.1, 0.55, 0), 0.55)): sp(top, r, c or '#4f9a45', p, 0.014)
    for k in range(5): sp(top, 0.07, '#e2453c', (math.cos(k * 2.3) * 0.65, math.sin(k * 1.7) * 0.4, 0.62), 0.004)
def pc_pinheiro(g, c, life):
    cy(g, 0.1, 0.14, 0.6, '#6a4428', (0, 0.3, 0))
    for i in range(3): obj('pine', g_cone(0.9 - i * 0.2, 1.1, 14), T(c or '#2f7a4a'), (0, 1.1 + i * 0.6, 0), parent=g, ink=0.012)
def pc_poste(g, c, life):
    cy(g, 0.04, 0.07, 2.8, c or '#2c2a33', (0, 1.4, 0)); bx(g, 0.26, 0.06, 0.26, '#2c2a33', (0, 3.02, 0))
    obj('bulb', g_sphere(0.14, 12, 10), mat_emit('#fff1c4', 2.0), (0, 2.85, 0), parent=g, ink=0.004)
def pc_carro(g, c, life):
    car, wheels = make_car(g, body=c or '#3fc1c9'); car.scale = (0.65, 0.65, 0.65); car.rotation_euler = (0, P2, 0)
def pc_banco(g, c, life):
    for i in range(3): bx(g, 1.4, 0.07, 0.14, c or '#a8743f', (0, 0.48, -0.15 + i * 0.16)); bx(g, 1.4, 0.12, 0.05, c or '#a8743f', (0, 0.68 + i * 0.16, -0.27))
    for x in (-0.6, 0.6): bx(g, 0.07, 0.48, 0.45, '#2c2a33', (x, 0.24, 0))
def pc_cerca(g, c, life):
    for i in range(8): bx(g, 0.14, 0.85, 0.05, c or '#f0e8d4', (-0.98 + i * 0.28, 0.43, 0), 0.008)
    for y in (0.3, 0.65): bx(g, 2.2, 0.08, 0.04, c or '#f0e8d4', (0, y, -0.04), 0.006)
def pc_arbusto(g, c, life):
    for x, r in ((-0.3, 0.28), (0, 0.38), (0.34, 0.26)): sp(g, r, c or '#54894a', (x, r * 0.8, 0))
    for k in range(4): sp(g, 0.045, '#f2c14e', (-0.3 + k * 0.2, 0.35 + (k % 2) * 0.15, 0.34), 0.004)
def pc_pedra(g, c, life):
    for x, r in ((0, 0.35), (0.4, 0.2), (-0.35, 0.16)): obj('rock', g_sphere(r, 8, 6), T(c or '#8d887c'), (x, r * 0.6, 0), parent=g, ink=0.01)
def pc_montanha(g, c, life):
    for x, r, h in ((0, 3.2, 4.2), (2.8, 2.2, 2.8), (-2.6, 2.4, 3.1)):
        obj('mnt', g_cone(r, h, 10), T(c or '#6f8fa8'), (x, h / 2, -x * 0.1), parent=g, ink=0.025)
        obj('snow', g_cone(r * 0.3, h * 0.3, 10), T('#f4f8fb'), (x, h * 0.87, -x * 0.1 + 0.05), parent=g, ink=0.01)
def pc_barraca(g, c, life):
    bx(g, 1.8, 0.8, 0.7, '#a8743f', (0, 0.4, 0))
    for x in (-0.85, 0.85): cy(g, 0.04, 0.04, 2.0, '#5a3420', (x, 1.0, -0.3))
    for i in range(7): bx(g, 0.29, 0.07, 1.0, (c or '#d8282f') if i % 2 else '#f6f3ee', (-0.87 + i * 0.29, 2.05, 0), 0.007, rot=(0.25, 0, 0))
    for i in range(10): sp(g, 0.09, ['#e2453c', '#f2a02e', '#8fbf6a'][i % 3], (-0.75 + i * 0.165, 0.89, 0.12), 0.005)
def pc_fonte(g, c, life):
    cy(g, 0.9, 1.0, 0.35, c or '#c9bfae', (0, 0.18, 0)); cy(g, 0.8, 0.8, 0.05, '#5aaec4', (0, 0.37, 0)); cy(g, 0.1, 0.14, 0.9, '#c9bfae', (0, 0.8, 0))
    for i in range(8):
        d = sp(g, 0.045, '#bfe8f5', (0, 1.3, 0), 0.003); life.append(('jorro', d, i))
def pc_lixeira(g, c, life):
    cy(g, 0.26, 0.22, 0.7, c or '#4c7d70', (0, 0.35, 0)); cy(g, 0.29, 0.29, 0.07, '#2f4f48', (0, 0.73, 0))
def pc_mesa(g, c, life):
    desk(g, 0, 0, c or '#8a5a34', 1.3, 0.7, 0.75); cy(g, 0.05, 0.04, 0.12, '#f6f3ee', (0.4, 0.84, 0)); bx(g, 0.3, 0.015, 0.22, '#f0e8d4', (-0.3, 0.79, 0.05), 0.004)
def pc_cadeira(g, c, life):
    bx(g, 0.5, 0.07, 0.5, c or '#a8743f', (0, 0.5, 0)); bx(g, 0.5, 0.6, 0.06, c or '#a8743f', (0, 0.85, -0.23))
    for x in (-0.2, 0.2):
        for z in (-0.2, 0.2): bx(g, 0.05, 0.5, 0.05, '#4a3020', (x, 0.25, z), 0.004)
def pc_estante(g, c, life): shelf(g, 0, 0)
def pc_balcao(g, c, life):
    c = c or '#8a5a34'; bx(g, 1.9, 0.95, 0.6, c, (0, 0.48, 0), 0.012); bx(g, 2.05, 0.09, 0.72, '#e9e1d2', (0, 1.0, 0))
    for x in (-0.62, 0, 0.62): bx(g, 0.5, 0.65, 0.03, sk_shade(c, 1.25), (x, 0.45, 0.31), 0.006)
    for i in range(5): sp(g, 0.09, '#d99a4e', (-0.7 + i * 0.2, 1.12, 0.05), 0.006)
    bx(g, 0.36, 0.3, 0.3, '#3b3f52', (0.65, 1.2, 0))
def pc_sofa(g, c, life):
    c = c or '#8b5149'; bx(g, 1.9, 0.4, 0.8, c, (0, 0.3, 0), 0.012, 0.1); bx(g, 1.9, 0.65, 0.25, c, (0, 0.72, -0.3), 0.012, 0.1)
    for x in (-0.98, 0.98): bx(g, 0.24, 0.6, 0.85, sk_shade(c, 0.85), (x, 0.42, 0), 0.012, 0.1)
    for x in (-0.45, 0.45): bx(g, 0.8, 0.14, 0.6, sk_shade(c, 1.2), (x, 0.55, 0.05), 0.008, 0.06)
def pc_cama(g, c, life):
    bx(g, 1.4, 0.35, 2.0, '#8a5a34', (0, 0.22, 0)); bx(g, 1.34, 0.18, 1.5, c or '#4f7fb8', (0, 0.48, 0.22), 0.01, 0.08)
    bx(g, 0.9, 0.18, 0.4, '#f6f3ee', (0, 0.5, -0.72), 0.01, 0.08); bx(g, 1.46, 0.9, 0.12, '#6a4428', (0, 0.6, -1.03))
def pc_armario(g, c, life):
    bx(g, 1.1, 2.1, 0.5, c or '#7a4d32', (0, 1.05, 0), 0.012)
    for x in (-0.27, 0.27): bx(g, 0.46, 1.85, 0.03, sk_shade(c or '#7a4d32', 1.2), (x, 1.05, 0.26), 0.007); sp(g, 0.035, '#e5c158', (x * 0.25, 1.05, 0.31), 0.004)
def pc_caixote(g, c, life):
    for x, y, s in ((0, 0.28, 0.55), (0.5, 0.2, 0.4), (0.08, 0.74, 0.36)):
        bx(g, s, s, s, c or '#b8864a', (x, y, 0)); bx(g, s * 0.12, s * 1.2, 0.02, '#8a5a34', (x, y, s / 2 + 0.01), 0.004, rot=(0, 0, 0.7))
def pc_barril(g, c, life):
    cy(g, 0.28, 0.28, 0.8, c or '#8a5a34', (0, 0.4, 0))
    for y in (0.15, 0.65): cy(g, 0.3, 0.3, 0.06, '#3a3a44', (0, y, 0), 0.004)
def pc_planta(g, c, life):
    cy(g, 0.2, 0.14, 0.35, '#b8603a', (0, 0.18, 0)); top = grp('fol', (0, 0.35, 0), parent=g); life.append(('balanca', top, 3))
    for i in range(9):
        a = i * 0.7; sp(top, 0.13, c or ('#3d8a46' if i % 2 else '#54a354'), (math.cos(a) * 0.17, 0.1 + (i % 3) * 0.16, math.sin(a) * 0.17), 0.006)
def pc_tapete(g, c, life):
    cy(g, 1.2, 1.2, 0.015, c or '#a83a4a', (0, 0.01, 0), 0.004, 40); cy(g, 0.8, 0.8, 0.017, '#e8c26a', (0, 0.012, 0), 0, 40); cy(g, 0.45, 0.45, 0.019, c or '#a83a4a', (0, 0.014, 0), 0, 40)
def pc_quadro(g, c, life):
    bx(g, 0.85, 0.65, 0.05, '#e0b04a', (0, 2.0, 0)); bx(g, 0.72, 0.52, 0.02, c or '#7fb3c9', (0, 2.0, 0.035), 0.004)
    obj('m', g_cone(0.2, 0.28, 8), T('#3d7542'), (-0.1, 1.92, 0.06), parent=g, ink=0.004); sp(g, 0.07, '#f2c14e', (0.18, 2.14, 0.06), 0.004)
def pc_janela(g, c, life):
    bx(g, 1.3, 1.3, 0.05, '#f6f3ee', (0, 2.0, 0)); obj('ceu', g_plane(1.14, 1.14), mat_emit('#a9dcff', 0.9), (0, 2.0, 0.035), parent=g, ink=0)
    bx(g, 0.06, 1.2, 0.04, '#f6f3ee', (0, 2.0, 0.06), 0.005); bx(g, 1.2, 0.06, 0.04, '#f6f3ee', (0, 2.0, 0.06), 0.005)
    for x in (-0.78, 0.78): bx(g, 0.3, 1.55, 0.12, c or '#c0392b', (x, 1.95, 0.06), 0.01, 0.07)
def pc_porta(g, c, life):
    bx(g, 1.15, 2.3, 0.08, '#f0e8d4', (0, 1.15, -0.02)); bx(g, 0.95, 2.15, 0.07, c or '#7a4d32', (0, 1.08, 0.03))
    for y in (0.55, 1.55): bx(g, 0.62, 0.75, 0.03, sk_shade(c or '#7a4d32', 1.2), (0, y, 0.08), 0.006)
    sp(g, 0.05, '#e5c158', (0.32, 1.05, 0.1), 0.004)
def pc_relogio(g, c, life):
    cy(g, 0.36, 0.36, 0.08, c or '#e0b04a', (0, 2.45, 0), rot=(P2, 0, 0)); cy(g, 0.3, 0.3, 0.09, '#f6f3ee', (0, 2.45, 0), 0.004, rot=(P2, 0, 0))
    for ln, spd, k in ((0.24, 0.2, 'm'), (0.16, 0.03, 'h')):
        pv = grp(k, (0, 2.45, 0.07), parent=g); bx(pv, 0.025, ln, 0.012, '#2a1d16', (0, ln / 2, 0), 0); life.append(('ponteiro', pv, spd))
def pc_luminaria(g, c, life):
    cy(g, 0.01, 0.01, 0.9, '#2c2a33', (0, 3.75, 0), 0.003); obj('cup', g_cone(0.34, 0.3, 18, True), T(c or '#2fa35a'), (0, 3.25, 0), parent=g, ink=0.008)
    obj('lb', g_sphere(0.1, 10, 8), mat_emit('#ffe9b0', 2.5), (0, 3.12, 0), parent=g, ink=0)
    lamp(g, 0, 2.95, 0, energy=60).data.use_shadow = False
def pc_coluna(g, c, life):
    c = c or '#d6c7a8'; cy(g, 0.3, 0.34, 3.4, c, (0, 1.8, 0), 0.014)
    for y in (0.08, 3.55): bx(g, 0.85, 0.18, 0.85, c, (0, y, 0))
def pc_computador(g, c, life):
    desk(g, 0, 0, '#8a5a34', 1.2, 0.65, 0.74); bx(g, 0.6, 0.42, 0.05, '#2a2f3a', (0, 1.08, -0.1))
    scr = obj('scr', g_plane(0.52, 0.34), mat_emit(c or '#7cc4ff', 1.2), (0, 1.08, -0.07), parent=g, ink=0); bx(g, 0.08, 0.1, 0.06, '#2a2f3a', (0, 0.81, -0.1), 0.004); bx(g, 0.5, 0.03, 0.18, '#d5dce0', (0, 0.79, 0.18), 0.004)
def pc_lousa(g, c, life):
    bx(g, 2.5, 1.4, 0.07, '#a8743f', (0, 1.9, 0)); bx(g, 2.34, 1.24, 0.03, c or '#2f5a4c', (0, 1.9, 0.05), 0.004)
    for i in range(5): bx(g, 0.5 + (i * 37 % 8) / 10, 0.025, 0.01, '#e9f2ee', (-0.4 + (i % 2) * 0.2, 2.35 - i * 0.22, 0.075), 0)
def pc_bandeira(g, c, life):
    cy(g, 0.03, 0.03, 3.0, '#c9c3b8', (0, 1.5, 0)); sp(g, 0.07, '#e5c158', (0, 3.05, 0))
    for i in range(6):
        t = bx(g, 0.17, 0.6, 0.025, c or '#d8282f', (0.11 + i * 0.16, 2.65, 0), 0.005); life.append(('onda', t, i))
def pc_cofre(g, c, life):
    c = c or '#5c6b7a'; bx(g, 1.0, 1.1, 0.8, c, (0, 0.55, 0), 0.014, 0.06); bx(g, 0.8, 0.9, 0.05, sk_shade(c, 1.2), (0, 0.55, 0.42))
    obj('dial', g_torus(0.16, 0.035, 28, 8), T('#e5c158', 0.3, 0.7), (-0.1, 0.62, 0.48), parent=g, ink=0.005)
    for a in range(4): bx(g, 0.36, 0.035, 0.035, '#e5c158', (-0.1, 0.62, 0.49), 0.004, rot=(0, 0, a * 0.785))

SK_SKY = {'dia': ('#a9d4f5', 0.8, 2.4, (1.0, 0.95, 0.85)), 'entardecer': ('#f6b98a', 0.8, 2.2, (1.0, 0.72, 0.5)), 'noite': ('#3d5aa8', 0.75, 1.3, (0.65, 0.76, 1.0))}

def build_set(i, c):
    g = grp('sk_' + c['id'], (i * 60, 0, 0)); life = []; rnd = random.Random(c['id']).uniform
    SK_BASE[c['id']] = g; SK_LIFE[c['id']] = life
    floor, wall = c['cor_chao'], c['cor_parede']
    if c['tipo'] == 'interior':
        room(g, 10, 10, 4.4, T(wall), T(floor, 0.75))
        for k in range(21): bx(g, 0.012, 0.008, 10, sk_shade(floor, 0.72), (-5 + k * 0.5, 0.004, 0), 0)          # tábuas
        for k in range(24): bx(g, 0.07, 1.0, 0.03, sk_shade(wall, 0.82), (-4.8 + k * 0.42, 0.55, -4.96), 0)    # lambri
        bx(g, 10, 0.09, 0.09, sk_shade(wall, 0.6), (0, 1.1, -4.93)); bx(g, 10, 0.16, 0.14, sk_shade(wall, 1.15), (0, 4.3, -4.9))
        for x in (-4.7, 4.7): bx(g, 0.28, 4.4, 0.28, sk_shade(wall, 0.65), (x, 2.2, -4.82))
        for x in (-2.6, 2.6): lamp(g, x, 3.6, -0.5, energy=110).data.use_shadow = False
    else:
        if c.get('terreno') == 'campo':                                                              # gramado listrado com linhas
            obj('chao', g_plane(70, 60), T('#3b9638', 0.9), (0, 0, -10), (-P2, 0, 0), g, ink=0)
            for k in range(-9, 10, 2): bx(g, 2.0, 0.004, 46, '#49a944', (k * 2.0, 0.003, -9), 0, 0.001)
            L = '#f4f4ee'
            bx(g, 14, 0.006, 0.14, L, (0, 0.006, -5.2), 0, 0.002)                                            # linha de fundo
            bx(g, 12, 0.006, 0.14, L, (0, 0.006, -0.2), 0, 0.002)                                            # grande área
            for sx in (-6, 6): bx(g, 0.14, 0.006, 5.0, L, (sx, 0.006, -2.7), 0, 0.002)
            bx(g, 4.5, 0.006, 0.14, L, (0, 0.006, -3.2), 0, 0.002); cy(g, 0.12, 0.12, 0.006, L, (0, 0.006, 0.9), 0, 12)   # pequena área e marca do pênalti
            for k in range(5):
                cl = grp('nuvem', (-12 + k * 6, rnd(6, 9), -17), parent=g); life.append(('nuvem', cl, -12 + k * 6))
                for j in range(3): sp(cl, 0.8 - j * 0.15, '#ffffff', (j * 0.8 - 0.8, 0.15 * (j % 2), 0))
        else:
            obj('chao', g_plane(60, 50), T(floor, 0.9), (0, 0, -8), (-P2, 0, 0), g, ink=0)
            for k in range(90):                                                                                       # sujeira/tufos no chão
                x, z = rnd(-7, 7), rnd(-7, 3.5)
                if k % 3: obj('pb', g_sphere(rnd(0.02, 0.07), 6, 4), T(sk_shade(floor, rnd(0.7, 1.3))), (x, 0.01, z), parent=g, ink=0.003)
                else: obj('tf', g_cone(0.04, rnd(0.1, 0.22), 5), T('#5d9a45'), (x, 0.08, z), parent=g, ink=0.003)
            for k in range(9):                                                                                       # horizonte
                sp(g, rnd(1.8, 3.2), '#6fa86a' if c['ceu'] != 'noite' else '#2f4f6a', (-24 + k * 6 + rnd(-1, 1), -0.6, -19 + rnd(-2, 2)), 0.02)
            for k in range(5):
                cl = grp('nuvem', (-12 + k * 6, rnd(6, 9), -17), parent=g); life.append(('nuvem', cl, -12 + k * 6))
                for j in range(3): sp(cl, 0.8 - j * 0.15, '#ffffff' if c['ceu'] != 'noite' else '#7f93c8', (j * 0.8 - 0.8, 0.15 * (j % 2), 0))
            for k in range(3):
                bird = grp('ave', parent=g); life.append(('ave', bird, k))
                for s_ in (-1, 1): bx(bird, 0.22, 0.02, 0.08, '#2a2430', (s_ * 0.11, 0, 0), 0.003)
        if c['ceu'] == 'noite':
            for k in range(40): obj('st', g_octa(rnd(0.03, 0.07)), mat_emit('#fff4d4', 2.5), (rnd(-14, 14), rnd(4, 14), -22), parent=g, ink=0, shadow=False)
            for x in (-3, 3): lamp(g, x, 3, 1, energy=160, col=(1.0, 0.8, 0.55)).data.use_shadow = False
    for p in c['pecas']:
        pg = grp(p['peca'], (p['x'], 0, p['z']), (0, math.radians(p['giro']), 0), g); pg.scale = (p['escala'],) * 3
        globals()['pc_' + p['peca']](pg, p['cor'], life)
    for k, s_ in enumerate(c['placas']):
        sg = grp('placa', (s_['x'], s_['y'], s_['z']), parent=g)
        bx(sg, 1.7, 0.6, 0.08, sk_shade(s_['cor'], 0.6), (0, 0, -0.05), 0.012)
        obj('txt', g_plane(1.58, 0.49), mat_tex(f"placa_{i}_{k}", unlit=True), (0, 0, 0.001), parent=sg, ink=0)

for i_, c_ in enumerate(SK['biblia']['cenarios']):
    build_set(i_, c_)

SK_OBJDEF = {o['id']: o for o in SK['biblia']['objetos']}
def build_object(parent, ident):
    g = grp('o_' + ident, parent=parent)
    for p in SK_OBJDEF[ident]['partes']:
        w, h, d = p['tam']; lum = (0.3 * int(p['cor'][1:3], 16) + 0.59 * int(p['cor'][3:5], 16) + 0.11 * int(p['cor'][5:7], 16)) / 255
        if p['brilho'] and max(w, h, d) >= 0.3 and lum > 0.55:      # peça grande, clara e "brilhante" = vidro (aquário, vitrine): translúcida, senão vira bola branca
            m = mat_fade(p['cor']); set_alpha(m, 0.3)
        else: m = mat_emit(p['cor'], 1.6) if p['brilho'] else T(p['cor'])
        if p['forma'] == 'esfera':
            bm = g_sphere(0.5, 18, 12); bmesh.ops.scale(bm, vec=(w, h, d), verts=bm.verts)
        elif p['forma'] == 'cilindro': bm = g_cyl(w / 2, w / 2, h, 22)
        elif p['forma'] == 'cone': bm = g_cone(w / 2, h, 18)
        elif p['forma'] == 'toro': bm = g_torus(w / 2, max(0.008, d / 2), 28, 8)
        else: bm = g_rbox(w, h, d, min(w, h, d) * 0.12, 2)
        obj('p', bm, m, p['pos'], tuple(math.radians(a) for a in p['rot']), g, ink=min(0.01, 0.05 * min(w, h, d) + 0.003), smooth=p['forma'] == 'esfera')
    return g

# um grupo por PLANO (objetos); o cenário-base é ligado em animate_sets
SK_X = {c['id']: i * 60 for i, c in enumerate(SK['biblia']['cenarios'])}
for s_ in SK['shots']:
    sid = s_['id']; cid = SK['cenario_de'][sid]; c_ = next(c for c in SK['biblia']['cenarios'] if c['id'] == cid)
    grp_ = grp('shot_' + sid, (SK_X[cid], 0, 0)); SETS[sid] = grp_; SET_X[sid] = SK_X[cid]; SET_LOOK[sid] = SK_SKY[c_['ceu']]
    SK_OBJ[sid] = [(build_object(grp_, o['id']), o) for o in SK['objetos'][sid]]

def sk_show(o, v):
    o.hide_render = not v
    for ch in o.children_recursive: ch.hide_render = not v

def animate_sets(f, sid):
    cid = SK['cenario_de'][sid]
    for k, g in SK_BASE.items(): sk_show(g, k == cid)
    t = f / 30
    for kind, o, k in SK_LIFE[cid]:
        if kind == 'nuvem': o.location.x = k + f * 0.008
        elif kind == 'balanca': o.rotation_euler = (0, 0, 0.045 * math.sin(t * 1.9 + k + o.location.x))
        elif kind == 'torcida': o.location.y = o.get('y0', o.location.y) + 0.07 * abs(math.sin(t * 5 + k))
        elif kind == 'ponteiro': o.rotation_euler = (0, 0, -f * k * 0.2)
        elif kind == 'onda': o.location.z = 0.09 * math.sin(t * 6 - k * 0.9) * (k + 1) / 6
        elif kind == 'jorro':
            u = (t * 1.3 + k / 8) % 1; a = k * 0.785; o.location = (math.cos(a) * u * 0.55, 1.25 + 1.2 * u - 2.0 * u * u, math.sin(a) * u * 0.55)
        elif kind == 'ave':
            o.location = (-7 + (t * 1.4 + k * 4.2) % 14, 4.2 + k * 0.6 + 0.2 * math.sin(t * 3 + k), -9 - k * 2)
            for j, w in enumerate(o.children): w.rotation_euler = (0, 0, (1 if j else -1) * 0.6 * math.sin(t * 14 + k))
    for g, o in SK_OBJ[sid]:
        u = (f - o['f0']) / 30.0; v = True; sc = o['escala']; x, y, z = o['x'], o['y'], o['z']; rz = 0.0; ry = 0.0; an = o['anim']
        if 'trilha' in o:
            x, y, z = o['trilha'].get(str(f), (x, y, z))
        if an in ('surgir', 'cair') and u < 0: v = False
        if an == 'surgir':
            k = clamp01(u / 0.3) - 1; sc *= max(0.01, k * k * (2.7 * k + 1.7) + 1)
        elif an == 'cair':
            k = clamp01(u / 0.4); y += 2.2 * (1 - k * k) + (0.18 * abs(math.sin((u - 0.4) * 14)) * math.exp(-(u - 0.4) * 7) if u > 0.4 else 0); rz = (1 - k) * 1.2
        elif an == 'girar': ry = t * 3.5
        elif an == 'tremer' and u >= 0: x += 0.04 * math.sin(f * 2.4); rz = 0.12 * math.sin(f * 1.9)
        elif an in ('mover', 'voar') and u >= 0:
            to = o.get('para') or [-x, y, z]; k = clamp01(u / 1.1); k = k * k * (3 - 2 * k)
            x, y, z = [a + (b - a) * k for a, b in zip((x, y, z), to)]
            if an == 'voar': y += 1.1 * math.sin(math.pi * k); rz = k * 6.283
        elif an == 'crescer': sc *= 1 + 0.9 * clamp01(u / 0.8)
        elif an == 'flutuar': y += 0.1 * math.sin(t * 3); ry = 0.4 * math.sin(t * 1.5)
        g.location = (x, y, z); g.scale = (sc,) * 3; g.rotation_euler = (0, ry, rz); sk_show(g, v)
    sk_fx(f, sid)

def clamp01(x): return max(0.0, min(1.0, x))

def sk_fx(f, sid):
    for o_ in FXG.children_recursive: o_.hide_render = True
    for k, a in enumerate(AMB[:8]):                       # poeira/brilhos sempre vivos
        px, py, pz = a['p']; a['o'].hide_render = False; a['o'].location = (px + 0.15 * math.sin(f * 0.03 + a['k']), py + 0.12 * math.sin(f * 0.05 + k), pz - 1.5)
        a['o'].scale = (0.012 + 0.006 * math.sin(f * 0.2 + a['k']),) * 3
    for e in SK['efeitos'][sid]:
        u = (f - e['f0']) / 30.0
        if u < 0: continue
        x, y, z = e['em']; kind = e['tipo']
        if kind == 'moedas':
            for c in COINS[:36]:
                r = c['r']; yy = y + 1.4 + r[3] - (u + r[4] * 0.2) ** 2 * 2.6
                if yy > 0.02: sk_show(c['o'], True); c['o'].location = (x + (r[0] - 0.5) * 1.5, yy, z + (r[1] - 0.5) * 0.7); c['o'].rotation_euler = (u * 7 * r[2] + 1.2, u * 5 * r[0], 0)
        elif kind == 'notas':
            for c in BILLS:
                r = c['r']; c['o'].hide_render = False
                c['o'].location = (x + (r[0] - 0.5) * 1.8 + 0.12 * math.sin(u * 5 + r[1] * 6), max(0.05, y + 0.9 + r[2] * 0.6 - u * 0.9), z + (r[3] - 0.5) * 0.6); c['o'].rotation_euler = (math.sin(u * 4 + r[0] * 6), u * 2, r[1] * 3)
        elif kind in ('fumaca', 'impacto') and u < 1.2:
            pool = SMOKE if kind == 'fumaca' else CRASHP
            for j, p in enumerate(pool):
                a = j * 2.4; spread = u * (0.35 if kind == 'fumaca' else 0.9)
                p['o'].hide_render = False; p['o'].location = (x + math.cos(a) * spread, (y - 0.2 + u * 0.7 + 0.08 * j) if kind == 'fumaca' else 0.15 + abs(math.sin(a)) * spread * 0.5, z - 0.25 + math.sin(a) * 0.2)
                p['o'].scale = (0.06 + u * 0.13,) * 3; set_alpha(p['m'], 0.85 * (1 - u / 1.2))
        elif kind == 'exclamacao' and u < 1.3:
            sk_show(BANG, True); BANG.location = (x + 0.34, y + 0.42 + 0.04 * math.sin(u * 12), z + 0.05); BANG.scale = (min(1.15, 0.2 + u * 7),) * 3
        elif kind == 'faiscas' and u < 1.2:
            for j, a in enumerate(AMB[8:]):
                ang = j * 1.05; rr = 0.15 + u * 0.7; a['o'].hide_render = False
                a['o'].location = (x + math.cos(ang) * rr, y + math.sin(ang) * rr, z + 0.2); a['o'].scale = (max(0.005, 0.06 * (1 - u / 1.2)),) * 3
        elif kind == 'suor' and u < 1.4:
            for j, d in enumerate(SWEAT):
                sk_show(d, True); d.location = (x + (0.34 if j else -0.34), y + 0.12 - ((u * 1.6 + j * 0.4) % 1) * 0.35, z + 0.12)
