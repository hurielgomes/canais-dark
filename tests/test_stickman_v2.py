import json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from motores.adapters.stickman_ricks import StickmanRicksEngine
from motores.stickman_ricks.motor import direcao as D, plano as P, temas as TM, viral as VI, voz as VZ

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


if __name__ == "__main__":
    unittest.main()
