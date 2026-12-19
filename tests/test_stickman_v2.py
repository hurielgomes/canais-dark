import json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from motores.adapters.stickman_ricks import StickmanRicksEngine
from motores.stickman_ricks.motor import ancora as ANC, cartao as CT, montar as MT, direcao as D, plano as P, temas as TM, viral as VI, voz as VZ

EX = ROOT / "motores" / "stickman_ricks" / "exemplo"
T = lambda t, x, q=None, p="nenhuma": {"t": t, "quem": q, "texto": x, "pausa": p}


def roteiro_base(n=150):
    texto = " ".join(["palavra"] * max(1, n // 5))
    return {"titulo": "t", "narrador": {"pessoa": "primeira", "heroi": "heroi"},
            "personagens": [{"id": "heroi", "nome": "Eu", "genero": "homem", "idade": "adulto"}, {"id": "mae", "nome": "Mãe", "genero": "mulher", "idade": "adulto"}],
            "cenas": [{"trechos": [T("narracao", texto)]} for _ in range(5)] + [{"trechos": [T("fala", "Você mal rega você mesmo.", "mae"), T("pensamento", "Eu não estou cuidando nem de mim.", "heroi")]}]}


class StickmanV2(unittest.TestCase):
    def test_adapter(self):
        e = StickmanRicksEngine()
        e.validate_job({"canal": "c", "tema": "t", "formatos": "16x9,9x16"})
        with self.assertRaises(ValueError): e.validate_job({"canal": "c", "tema": "t", "formatos": "16x9"})
        cmd = e.build_command({"canal": "c", "tema": "t", "formatos": "9x16", "duracao": 40}, ROOT, "python")
        self.assertIn("criar_stickman.py", cmd[2]); self.assertIn("--duracao", cmd)

    def test_direcao_e_plano(self):
        rot = json.loads((EX / "roteiro.json").read_text(encoding="utf-8")); dr = json.loads((EX / "direcao.json").read_text(encoding="utf-8"))
        w = " ".join(t["texto"] for c in rot["cenas"] for t in c["trechos"]).split()
        pal = [{"p": x, "t0": i * .3, "t1": i * .3 + .25} for i, x in enumerate(w)]
        b = D.validar_biblia(dr["biblia"], rot["personagens"]); pl = D.validar_planos({"planos": dr["planos"]}, b, 0, len(w), [])
        plano = P.compilar({"biblia": b, "planos": pl}, pal, len(w) * .3)
        self.assertTrue(all(s["b"] - s["a"] < 76 for s in plano["shots"]))
        for s in plano["shots"]: self.assertIn(s["a"], plano["quadros"][s["id"]])
        self.assertEqual(plano["rotulos"][0]["texto"], "3H DA MANHÃ")

    def test_rejeita_plano_sem_ninguem(self):
        b = D.validar_biblia(json.loads((EX / "direcao.json").read_text(encoding="utf-8"))["biblia"])
        with self.assertRaises(ValueError): D.validar_planos({"planos": [{"palavra": 0, "cenario": "padaria"}]}, b, 0, 5, [])

    def test_boca_so_do_falante_e_ele_entra_em_cena(self):
        b = D.validar_biblia(json.loads((EX / "direcao.json").read_text(encoding="utf-8"))["biblia"])
        base = {"cenario": "padaria", "camera": "aberto", "foco": "ze", "atores": [{"id": "ze", "x": 0, "z": 0}]}
        pl = D.validar_planos({"planos": [dict(base, palavra=0), dict(base, palavra=10)]}, b, 0, 20, [])
        pal = [{"p": "x", "t0": i * .2, "t1": i * .2 + .15} for i in range(20)]
        tr = [{"tipo": "fala", "quem": "ladrao", "t0": 1.0, "t1": 2.0, "i0": 5, "i1": 9, "f0": 30, "env": [3] * 30, "texto": "oi"}]
        plano = P.compilar({"biblia": b, "planos": pl}, pal, 4.0, "suave", tr)
        com_boca = {a["who"] for q in plano["quadros"].values() for fr in q.values() for a in fr["actors"] if "talk" in a["op"]}
        self.assertEqual(com_boca, {"ladrao"})                                   # só quem fala mexe a boca
        self.assertTrue(any(s["a"] <= 32 for s in plano["shots"]) and len(plano["shots"]) >= 2)   # corte no início da fala

    def test_vozes(self):
        r = roteiro_base()
        r["personagens"] += [{"id": "tia", "nome": "Tia", "genero": "mulher", "idade": "adulto"}, {"id": "vovo", "nome": "Vovô", "genero": "homem", "idade": "idoso"},
                             {"id": "t1", "nome": "A", "genero": "homem", "idade": "adulto"}, {"id": "t2", "nome": "B", "genero": "homem", "idade": "adulto"}]
        r["cenas"].append({"trechos": [T("fala", "a", "tia"), T("fala", "b", "vovo"), T("fala", "c", "t1"), T("fala", "d", "t2")]})
        s = VZ.atribuir(r)
        self.assertEqual((s["heroi"], s["mae"], s["tia"], s["vovo"]), ("narrador", "mulher", "mulher", "homem_velho"))   # 1ª pessoa = voz do narrador; mulheres repetem Nicoly
        self.assertEqual((s["t1"], s["t2"]), ("homem", "homem_2"))
        r["narrador"]["pessoa"] = "terceira"
        self.assertEqual(VZ.atribuir(r)["heroi"], "homem")                       # 3ª pessoa: o herói tem voz própria
        self.assertEqual(VZ.VOZES_PADRAO, {"narrador": "Randomizando", "mulher": "Nicoly", "homem": "Humor", "homem_2": "Rafael", "homem_velho": "Paulo"})

    def test_envelope_segue_o_volume(self):
        import numpy as np
        t = np.arange(24000 * 2) / 24000
        a = (np.sin(2 * np.pi * 220 * t) * np.where(t < 1, 0.0, 0.5 + 0.5 * np.sin(2 * np.pi * 4 * t))).astype("float32")
        env = VZ.envelope(a, 24000)
        self.assertEqual(max(env[:25]), 0); self.assertGreaterEqual(max(env[32:]), 2)    # silêncio = boca fechada; fala = abre

    def test_roteiro_viral_validacao(self):
        r = VI.normalizar(roteiro_base(), longo=False)
        self.assertEqual(r["cenas"][-1]["narracao"], "“Você mal rega você mesmo.” Eu não estou cuidando nem de mim.")
        bad = roteiro_base(); bad["cenas"][0]["trechos"] = [T("narracao", "Se inscreve no canal " + "palavra " * 30)]
        with self.assertRaises(ValueError): VI.normalizar(bad, longo=False)           # pedido de inscrição
        sem = roteiro_base(); sem["cenas"][-1] = {"trechos": [T("narracao", "só narração")]}
        with self.assertRaises(ValueError): VI.normalizar(sem, longo=False)           # precisa de falas
        with self.assertRaises(ValueError): VI.normalizar(roteiro_base(20), longo=False)   # curto demais
        aspas = roteiro_base(); aspas["cenas"][-1]["trechos"][0]["texto"] = '"Você mal rega"'
        self.assertNotIn('"', VI.normalizar(aspas, False)["cenas"][-1]["trechos"][0]["texto"])

    def test_prompts(self):
        p = VI.prompt_roteiro({"nome": "X", "tom": "humor"}, "tema", 60, False, "e_se", [], True)
        self.assertIn("narracao", p); self.assertIn("pensamento", p); self.assertIn("DNA", p)
        self.assertIn("UMA pergunta curta", p); self.assertNotIn("UMA pergunta curta", VI.prompt_roteiro({"nome": "X"}, "t", 60, False, None, [], False))
        self.assertIn("CAPÍTULOS", VI.prompt_roteiro({"nome": "X"}, "t", 600, True, None, [], True))

    def test_temas_variados(self):
        mk = lambda ts: {"temas": [{"titulo": t, "tipo": k, "gancho": "g", "nota": 7} for t, k in ts]}
        casa = mk([(f"Fui fazer algo {i} e deu errado", "situacao") for i in range(8)])
        with self.assertRaises(ValueError): TM.validar(casa, 8, None)                       # "Fui..." x8 e um só tipo
        so_tipo = mk([(f"Titulo {c}", "situacao") for c in "abcdefgh"])
        with self.assertRaises(ValueError): TM.validar(so_tipo, 8, None)                    # um tipo só
        bom = mk([("E se você não dormisse?", "e_se"), ("Um assassino bate de porta em porta", "terror"), ("Picada de cobra: NÃO faça isso", "mito"),
                  ("Quanto tempo leva até o Sol?", "lista"), ("O efeito do espeto", "explicativo"), ("Faltam 5 minutos", "situacao"), ("Imagina se a internet caísse", "e_se"), ("Por que o cinto engana", "explicativo")])
        self.assertEqual(len(TM.validar(bom, 8, None)), 8)
        varios = mk([(t, "situacao") for t in ("Faltam 5 minutos", "Imagina esperar 9 horas", "Quando o chefe liga às 3h", "Dois cafés e uma briga", "O elevador parou", "Sete dias sem celular", "Meu vizinho é um robô", "A fila que não anda")])
        self.assertEqual(len(TM.validar(varios, 8, "situacao")), 8)                          # tipo escolhido: não exige mistura de tipos

    def _cen(self, extra=()):
        pecas = [{"peca": "mesa", "x": -3.0, "z": -3.0, "escala": 1.0, "cor": None, "giro": 0.0}, {"peca": "porta", "x": -4.94, "z": -3.2, "escala": 1.0, "cor": None, "giro": 90.0}] + list(extra)
        return {"id": "c", "tipo": "interior", "pecas": pecas}, {"objetos": [{"id": "notebook", "partes": [{"pos": [0, .02, 0], "tam": [.45, .03, .3]}]}, {"id": "macaneta", "partes": [{"pos": [0, 0, 0], "tam": [.1, .1, .1]}]}]}

    def _plano(self, **k):
        base = {"palavra": 0, "cenario": "c", "camera": "macro", "foco": "notebook", "atores": [], "objetos": [], "efeitos": [], "mudancas": [], "rotulo": None}
        base.update(k); return base

    def test_nada_flutua(self):
        cen, bib = self._cen()
        o = {"id": "notebook", "x": 0.0, "y": 1.0, "z": 0.2, "escala": 2.0, "anim": "surgir", "na_palavra": 0, "para": None, "segurado_por": None}
        p = ANC.preparar(self._plano(objetos=[o]), cen, bib)
        nb = next(x for x in p["objetos"] if x["id"] == "notebook")
        self.assertAlmostEqual(nb["y"], .79); self.assertLessEqual(nb["escala"], 1.5)
        self.assertTrue(any(x["id"] == "mesinha_auto" for x in p["objetos"]))           # mesa longe: o motor traz uma mesinha
        o2 = dict(o, x=-2.8, z=-2.8)
        p2 = ANC.preparar(self._plano(objetos=[o2]), cen, bib)
        self.assertAlmostEqual(next(x for x in p2["objetos"] if x["id"] == "notebook")["y"], .78)   # mesa perto: apoia nela
        voa = dict(o, anim="flutuar")
        self.assertEqual(next(x for x in ANC.preparar(self._plano(objetos=[voa]), cen, bib)["objetos"] if x["id"] == "notebook")["y"], 1.0)   # flutuar é de propósito

    def test_maçaneta_vira_foco_na_porta_e_sentado_ganha_cadeira(self):
        cen, bib = self._cen()
        m = {"id": "macaneta", "x": 0, "y": 1.0, "z": 0, "escala": 2, "anim": "tremer", "na_palavra": 0, "para": None, "segurado_por": None}
        p = ANC.preparar(self._plano(foco="macaneta", objetos=[m]), cen, bib)
        self.assertFalse(any(x["id"] == "macaneta" for x in p["objetos"]))
        self.assertEqual(p["alvo_peca"]["nome"], "porta"); self.assertEqual(p["yaw_base"], 90.0)
        a = {"id": "heroi", "x": .2, "z": 0, "expr": "neutral", "esq": "hang", "dir": "hang", "na_mao": None, "anda_para": None, "perto": None, "entra": None, "sentado": True}
        q = ANC.preparar(self._plano(camera="medio", foco="heroi", atores=[a]), cen, bib)
        self.assertTrue(any(x["id"] == "cadeira_auto" for x in q["objetos"]))
        b = dict(a, perto="peca:porta", sentado=False)
        r = ANC.preparar(self._plano(camera="medio", foco="heroi", atores=[b]), cen, bib)
        self.assertLess(r["atores"][0]["x"], -3.0)                                       # apareceu ao lado da porta

    def test_parede_e_placa(self):
        bib = {"elenco": [{"id": "x", "roupa": "tee"}], "cenarios": [{"id": "c", "tipo": "interior", "ceu": "dia", "pecas": [
            {"peca": "porta", "x": -3.7, "z": -3.2, "giro": 90}, {"peca": "janela", "x": 2.8, "z": -4.7}, {"peca": "mesa", "x": 0, "z": -2}, {"peca": "mesa", "x": 1, "z": -2},
            {"peca": "mesa", "x": 2, "z": -2}], "placas": [{"texto": "AR-CONDICIONADO: PINGANDO DESDE MARÇO DE DOIS MIL E VINTE", "x": 0, "y": 3, "z": -4.5}]}], "objetos": []}
        b = D.validar_biblia(bib)
        c = b["cenarios"][0]
        porta = next(p for p in c["pecas"] if p["peca"] == "porta"); jan = next(p for p in c["pecas"] if p["peca"] == "janela")
        self.assertEqual((porta["x"], porta["giro"]), (-4.94, 90.0)); self.assertEqual(jan["z"], -4.94)    # coladas na parede
        self.assertTrue(c["placas"][0]["texto"].endswith(("DOIS", "MARÇO", "DE")) or c["placas"][0]["texto"].split()[-1].isalpha())
        self.assertLessEqual(len(c["placas"][0]["texto"]), 44)

    def _rot_completo(self):
        r = roteiro_base(150)
        r["cenas"][2]["trechos"][0]["texto"] += " Dia 5: dou um like nesse vídeo pelo celular."
        r["assinatura"] = {"pergunta": "Você prefere insônia ou soneca", "opcoes": ["Insônia", "Soneca"], "pergunta_card": "Qual é o seu time?"}
        return r

    def test_assinatura_like_e_frase_tese(self):
        r = VI.normalizar(self._rot_completo(), False, True, "Randomizando", True, True, True)
        a = r["assinatura"]
        self.assertEqual(a["hashtags"], ["#Insônia", "#Soneca"])
        self.assertIn("Comenta Insônia ou Soneca.", a["falado"]); self.assertTrue(a["falado"].endswith("seguir o Canal Randomizando."))
        self.assertEqual(r["cenas"][-1]["trechos"][0]["t"], "assinatura")
        self.assertTrue(any(t.get("engaja") == "like" for c in r["cenas"] for t in c["trechos"]))
        r2 = VI.normalizar(r, False, True, "Randomizando", True, True, True)              # refazer não duplica a assinatura
        self.assertEqual(sum(t["t"] == "assinatura" for c in r2["cenas"] for t in c["trechos"]), 1)

    def test_rejeita_sem_like_sem_tese_ou_assinatura_ruim(self):
        sem_like = self._rot_completo(); sem_like["cenas"][2]["trechos"][0]["texto"] = "palavra " * 30
        with self.assertRaises(ValueError): VI.normalizar(sem_like, False, True, "X", True, True, True)
        sem_tese = self._rot_completo(); sem_tese["cenas"][-1]["trechos"] = [T("narracao", "O narrador explica a lição.")]
        with self.assertRaises(ValueError): VI.normalizar(sem_tese, False, True, "X", True, True, True)
        ruim = self._rot_completo(); ruim["assinatura"] = {"pergunta": "oi", "opcoes": ["só uma"]}
        with self.assertRaises(ValueError): VI.normalizar(ruim, False, True, "X", True, True, True)
        direto = self._rot_completo(); direto["cenas"][0]["trechos"][0]["texto"] += " Deixa o like e se inscreve."
        with self.assertRaises(ValueError): VI.normalizar(direto, False, True, "X", True, True, True)

    def test_cartao_e_marca(self):
        import tempfile
        fonte = ROOT / "motores" / "stickman_ricks" / "original" / "tools" / "fonts" / "LilitaOne.ttf"
        with tempfile.TemporaryDirectory() as d:
            png = CT.gerar_cartao(Path(d) / "c.png", (432, 768), fonte, "Canal com um nome bem comprido mesmo", None, "Qual é o seu time?", ["#TeamA", "#TeamB"])
            from PIL import Image
            self.assertEqual(Image.open(png).size, (432, 768))
            self.assertEqual(Image.open(CT.gerar_marca(Path(d) / "m.png", (432, 768), None, 10, .22)).size, (432, 768))

    def test_assinatura_plano_aberto_e_baixo(self):
        b = D.validar_biblia(json.loads((EX / "direcao.json").read_text(encoding="utf-8"))["biblia"])
        base = {"cenario": "padaria", "camera": "close", "foco": "ze", "atores": [{"id": "ze", "x": 0, "z": 0}]}
        pl = D.validar_planos({"planos": [dict(base, palavra=0), dict(base, palavra=10)]}, b, 0, 20, [])
        pal = [{"p": "x", "t0": i * .2, "t1": i * .2 + .15} for i in range(20)]
        tr = [{"tipo": "assinatura", "quem": None, "t0": 2.0, "t1": 3.9, "i0": 10, "i1": 19, "texto": "x"}]
        plano = P.compilar({"biblia": b, "planos": pl}, pal, 4.0, "suave", tr)
        ultimo = plano["shots"][-1]["id"]; primeiro = plano["shots"][0]["id"]
        cam_u = plano["quadros"][ultimo][plano["shots"][-1]["b"]]["cam"]; cam_p = plano["quadros"][primeiro][plano["shots"][0]["a"] + 5]["cam"]
        self.assertGreater(cam_u["fov"], cam_p["fov"])                                # plano aberto no encerramento

    def test_regressao_objeto_tela_do_celular_nao_some_nem_quebra(self):
        # bug real: "tela_do_celular" era tratada como parte de um computador inexistente, o objeto sumia e a câmera quebrava (IndexError)
        dr = json.loads((EX / "direcao.json").read_text(encoding="utf-8"))
        dr["biblia"]["objetos"].append({"id": "tela_do_celular", "partes": [{"forma": "caixa", "tam": [.3, .5, .03], "pos": [0, .25, 0], "rot": [0, 0, 0], "cor": "#7fd6ff", "brilho": True}]})
        b = D.validar_biblia(dr["biblia"])
        plano_macro = {"palavra": 0, "cenario": "padaria", "camera": "macro", "foco": "tela_do_celular", "atores": [], "efeitos": [], "mudancas": [], "rotulo": None,
                       "objetos": [{"id": "tela_do_celular", "x": 0, "y": 1.0, "z": 0, "escala": 1, "anim": "surgir", "na_palavra": 0, "para": None, "segurado_por": None, "sobre": None}]}
        pal = [{"p": "x", "t0": i * .3, "t1": i * .3 + .25} for i in range(20)]
        plano = P.compilar({"biblia": b, "planos": [plano_macro, dict(plano_macro, palavra=10)]}, pal, 6.0, "suave", [])
        self.assertTrue(any(o["id"] == "tela_do_celular" for o in plano["objetos"][plano["shots"][0]["id"]]))
        self.assertEqual(ANC.PARTE_DE.get("tela"), None)                                  # só palavras inteiras e específicas
        vazio = dict(plano_macro, objetos=[], atores=[])                                  # plano sem nada: o herói assume
        cen = next(c for c in b["cenarios"] if c["id"] == "padaria")
        self.assertTrue(ANC.preparar(dict(vazio, yaw_base=0.0), cen, b)["atores"])

    def test_assinatura_livre_sem_team(self):
        r = self._rot_completo(); r["assinatura"] = {"pergunta": "Na sua família, quem inventa mais mito: o tio ou a vó?", "opcoes": ["Meu tio", "Minha vó"]}
        a = VI.normalizar(r, False, True, "Randomizando", True, True, True)["assinatura"]
        self.assertEqual(a["hashtags"], ["#MeuTio", "#MinhaVó"]); self.assertNotIn("Team", a["falado"])
        self.assertIn("Comenta Meu tio ou Minha vó.", a["falado"])
        r["assinatura"] = {"pergunta": "No pênalti, você prefere que o goleiro escolha um lado ou fique no meio?", "opcoes": ["Escolher um Lado", "Ficar no Meio"],
                           "chamada": "Comente se você prefere Escolher um Lado ou Ficar no Meio"}
        a = VI.normalizar(r, False, True, "Randomizando", True, True, True)["assinatura"]
        self.assertIn("Comente se você prefere Escolher um Lado ou Ficar no Meio.", a["falado"]); self.assertEqual(a["hashtags"], ["#EscolherUmLado", "#FicarNoMeio"])
        r["assinatura"]["chamada"] = "Comente aí embaixo"                                   # chamada sem as opções: volta ao padrão
        self.assertIn("Comenta Escolher um Lado ou Ficar no Meio.", VI.normalizar(r, False, True, "X", True, True, True)["assinatura"]["falado"])

    def test_prompt_exige_clareza_e_final_simples(self):
        p = VI.prompt_roteiro({"nome": "X"}, "t", 60, False, None, [], True, "", True, True, True)
        self.assertIn("CLAREZA", p); self.assertIn("FINAL SIMPLES", p); self.assertNotIn("Team", p.split("ASSINATURA")[1][:200])
        self.assertIn("MECÂNICA do vídeo", p); self.assertIn("12 anos", VI.prompt_refinar("{}", False))

    def _estadio(self):
        pc = lambda p, x, z: {"peca": p, "x": x, "z": z}
        b = {"elenco": [{"id": "goleiro", "roupa": "tee"}, {"id": "cobrador", "roupa": "tee"}],
             "cenarios": [{"id": "e", "tipo": "exterior", "ceu": "dia", "terreno": "campo", "pecas": [pc("predio", 3, -6), pc("arvore", -3, -4), pc("poste", 4, -3)], "placas": []}], "objetos": []}
        return D.validar_biblia(b)

    def test_estadio_tem_gol_torcida_e_sem_predio(self):
        c = self._estadio()["cenarios"][0]; nomes = [p["peca"] for p in c["pecas"]]
        self.assertIn("gol", nomes); self.assertIn("arquibancada", nomes); self.assertNotIn("predio", nomes); self.assertTrue(c["amplo"])

    def test_mergulho_gira_e_desloca_so_quem_age_e_plano_amplo(self):
        b = self._estadio()
        at = lambda i, x, z: {"id": i, "x": x, "z": z, "expr": "neutral"}
        base = {"cenario": "e", "foco": "goleiro", "efeitos": [], "rotulo": None, "objetos": []}
        planos = [dict(base, palavra=0, camera="close", atores=[at("goleiro", 0, -3), at("cobrador", .5, .9)], mudancas=[]),
                  dict(base, palavra=10, camera="medio", atores=[at("goleiro", 0, -3)], mudancas=[{"na_palavra": 12, "ator": "goleiro", "expr": None, "esq": None, "dir": None, "acao": "mergulho_esq"}])]
        pl = D.validar_planos({"planos": planos}, b, 0, 20, [])
        pal = [{"p": "x", "t0": i * .25, "t1": i * .25 + .2} for i in range(20)]
        plano = P.compilar({"biblia": b, "planos": pl}, pal, 5.2, "suave", [])
        self.assertEqual(plano["acoes"][0]["tipo"], "mergulho_esq")
        q = plano["quadros"][plano["shots"][-1]["id"]]; f_fim = max(int(f) for f in q)
        g = next(a for a in q[f_fim]["actors"] if a["who"] == "goleiro")
        self.assertLess(g["rot"], -60)                                                        # deitado para a esquerda
        self.assertTrue(all("rot" not in a for fr in q.values() for a in fr["actors"] if a["who"] == "cobrador"))
        cam_p = plano["quadros"][plano["shots"][0]["id"]][plano["shots"][0]["a"] + 10]["cam"]
        self.assertGreater(cam_p["fov"], 0)                                                   # compilou o close como plano mais aberto

    def test_macro_fecha_no_objeto_pequeno(self):
        dr = json.loads((EX / "direcao.json").read_text(encoding="utf-8")); dr["biblia"]["objetos"].append(
            {"id": "copo", "partes": [{"forma": "cilindro", "tam": [.08, .12, .08], "pos": [0, .06, 0], "rot": [0, 0, 0], "cor": "#ffffff", "brilho": False}]})
        b = D.validar_biblia(dr["biblia"]); pal = [{"p": "x", "t0": i * .3, "t1": i * .3 + .25} for i in range(20)]
        o = {"id": "copo", "x": 0, "y": .8, "z": 0, "escala": 1, "anim": "nenhum", "na_palavra": 0, "para": None, "segurado_por": None, "sobre": None}
        base = {"palavra": 0, "cenario": "padaria", "camera": "macro", "foco": "copo", "atores": [], "objetos": [o], "efeitos": [], "mudancas": [], "rotulo": None}
        plano = P.compilar({"biblia": b, "planos": [base, dict(base, palavra=10)]}, pal, 6.0, "suave", [])
        obj = plano["objetos"][plano["shots"][0]["id"]][0]
        self.assertGreaterEqual(obj["escala"], 2.0)                                           # objeto de 12 cm ganha tamanho legível
        c = plano["quadros"][plano["shots"][0]["id"]][plano["shots"][0]["a"] + 20]["cam"]
        import math; larg = math.dist(c["pos"], c["look"]) * math.tan(math.radians(c["fov"] / 2)) * .5625
        self.assertLess(larg, .8)                                                              # o quadro mostra menos de 1,6 m de largura: o copo enche a tela

    def test_sfx_escolhe_por_prefixo_e_cai_para_pop(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            for n in ("whoosh1.wav", "pop1.wav", "impacto1.wav"): (Path(d) / n).write_bytes(b"x")
            plano = {"shots": [{"a": 0}, {"a": 40}, {"a": 80}], "efeitos": {}, "rotulos": [{"texto": "LIKE", "t0": 2.0}, {"texto": "MITO 2", "t0": 5.0}],
                     "acoes": [{"t0": 3.0, "tipo": "mergulho_dir"}, {"t0": 4.0, "tipo": "cair"}]}
            cues = MT._sfx(plano, [d], {"cartao": {"t0": 9.0}})
            nomes = {round(t, 1): a.stem for t, a, _ in cues}
            self.assertEqual(nomes[2.0], "pop1")                                              # sem ding, LIKE usa pop
            self.assertEqual(nomes[3.0], "whoosh1"); self.assertEqual(nomes[4.0], "impacto1"); self.assertEqual(nomes[9.0], "whoosh1")
            self.assertEqual(MT._sfx(plano, [Path(d) / "vazio"], None), [])                    # sem pasta, sem efeito


if __name__ == "__main__":
    unittest.main()
