import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from motores.adapters.zack_style import ZackStyleEngine
from motores.zack_style import compilar as CP, spec as S

EXEMPLO = Path(__file__).resolve().parents[1] / "motores" / "zack_style" / "exemplo" / "roteiro_zack.json"


def _exemplo():
    return json.loads(EXEMPLO.read_text(encoding="utf-8"))


class Spec(unittest.TestCase):
    def test_exemplo_valido(self):
        r = S.normalizar(_exemplo(), "tema")
        self.assertEqual(len(r["cenas"]), 19)
        self.assertEqual(r["cenas"][0]["batida"], "gancho")
        self.assertEqual(r["cenas"][-1]["batida"], "virada")
        self.assertTrue(any(c["corte"] for c in r["cenas"]))

    def test_ref_herda_cor_e_tipo(self):
        r = S.normalizar(_exemplo(), "tema")
        cx = [e for e in r["cenas"][0]["elementos"] if e["tipo"] == "container"][0]
        self.assertEqual(cx["cor"], "verde_escuro")
        self.assertTrue(cx["corte"])

    def test_repara_tipos_aliases_e_cenas_vazias(self):
        base = {"cenas": [{"narracao": f"frase {i}.", "elementos": [{"tipo": "foguete"}, {"tipo": "conteiner", "anim": "queda", "nivel": "subsolo"}]} for i in range(5)]}
        r = S.normalizar(base, "x")
        for c in r["cenas"]:
            self.assertEqual([e["tipo"] for e in c["elementos"]], ["container"])
            self.assertEqual(c["elementos"][0]["anim"], "cai")
            self.assertEqual(c["elementos"][0]["nivel"], "medio")
        sem = {"cenas": [{"narracao": f"f {i}"} for i in range(5)]}
        self.assertEqual(S.normalizar(sem, "x")["cenas"][0]["elementos"][0]["tipo"], "pessoa")

    def test_poucas_cenas_levanta(self):
        with self.assertRaises(ValueError):
            S.normalizar({"cenas": [{"narracao": "a"}, {"narracao": "b"}]}, "x")
        with self.assertRaises(ValueError):
            S.normalizar({"cenas": []}, "x")
        with self.assertRaises(ValueError):
            S.normalizar([], "x")

    def test_cores_e_escala_limitadas(self):
        r = S.normalizar({"cenas": [{"narracao": "a", "elementos": [{"tipo": "casa", "cor": "vermelho", "escala": 99}]}] * 5}, "x")
        e = r["cenas"][0]["elementos"][0]
        self.assertLessEqual(e["escala"], 3.0)
        self.assertEqual(S.cor_hex("vermelho"), "#d93a3a")
        self.assertEqual(S.cor_hex("#ABCDEF"), "#abcdef")
        self.assertIsNone(S.cor_hex("corzinha"))


class Reparos(unittest.TestCase):
    """erros reais vistos no video do poco artesiano: o MyHub improvisou com pecas erradas"""
    def _cenas(self, els):
        return {"cenas": [{"narracao": f"frase {i}.", "elementos": els} for i in range(5)]}

    def test_tubo_em_pe_vira_poco(self):
        e = S.normalizar(self._cenas([{"tipo": "tubo", "pos": "centro", "nivel": "fundo", "cor": "cinza"}]), "x")["cenas"][0]["elementos"][0]
        self.assertEqual(e["tipo"], "poco")
        self.assertEqual(e["nivel"], "solo")
        self.assertGreater(e["profundidade"], 5)

    def test_tubo_com_largura_continua_horizontal(self):
        e = S.normalizar(self._cenas([{"tipo": "tubo", "largura": 9}]), "x")["cenas"][0]["elementos"][0]
        self.assertEqual((e["tipo"], e["orient"]), ("tubo", "horizontal"))

    def test_orient_explicito_vence(self):
        e = S.normalizar(self._cenas([{"tipo": "tubo", "orient": "horizontal", "nivel": "medio"}]), "x")["cenas"][0]["elementos"][0]
        self.assertEqual(e["tipo"], "tubo")

    def test_agua_com_sobe_vira_enche_e_gera_aviso(self):
        r = S.normalizar(self._cenas([{"tipo": "agua", "anim": "sobe"}]), "x")
        self.assertEqual(r["cenas"][0]["elementos"][0]["anim"], "enche")
        self.assertTrue(r["avisos"])

    def test_objeto_herda_nivel_material_e_profundidade(self):
        base = self._cenas([{"ref": "aq"}])
        base["objetos"] = {"aq": {"tipo": "camada", "material": "aquifero", "nivel": "medio", "profundidade": 1.5}}
        e = S.normalizar(base, "x")["cenas"][0]["elementos"][0]
        self.assertEqual((e["tipo"], e["material"], e["nivel"], e["profundidade"]), ("camada", "aquifero", "medio", 1.5))

    def test_argila_como_tipo_vira_camada_com_material(self):
        e = S.normalizar(self._cenas([{"tipo": "argila", "nivel": "raso"}]), "x")["cenas"][0]["elementos"][0]
        self.assertEqual((e["tipo"], e["material"]), ("camada", "argila"))

    def test_poco_e_camada_ligam_o_corte(self):
        c = S.normalizar({"cenas": [{"narracao": f"f {i}", "corte": False, "elementos": [{"tipo": "poco"}]} for i in range(5)]}, "x")["cenas"][0]
        self.assertTrue(c["corte"])

    def test_aliases_de_perfuracao(self):
        for nome, tipo in (("perfuratriz", "sonda"), ("revestimento", "poco"), ("motobomba", "bomba"), ("jorro", "fonte")):
            self.assertEqual(S.normalizar(self._cenas([{"tipo": nome}]), "x")["cenas"][0]["elementos"][0]["tipo"], tipo)

    def test_poco_artesiano_do_myhub_nao_quebra(self):
        arq = Path(__file__).resolve().parents[1] / "motores" / "zack_style" / "exemplo" / "roteiro_poco_artesiano.json"
        r = S.normalizar(json.loads(arq.read_text(encoding="utf-8")), "x")
        self.assertEqual(len(r["cenas"]), 17)
        self.assertTrue(any(e["tipo"] == "sonda" for c in r["cenas"] for e in c["elementos"]))


class Compilar(unittest.TestCase):
    def setUp(self):
        self.r = S.normalizar(_exemplo(), "tema")
        self.dur = [max(2.0, len(c["narracao"].split()) / 3.2 + 0.2) for c in self.r["cenas"]]
        from humor import tempos
        self.pal = [tempos.palavras_cena(c["narracao"], d, 0.2) for c, d in zip(self.r["cenas"], self.dur)]

    def test_tempos_e_gatilhos(self):
        js, cues = CP.compilar(self.r, self.dur, self.pal, 1080, 1920)
        for a, b in zip(js["cenas"], js["cenas"][1:]):
            self.assertAlmostEqual(a["t1"], b["t0"], places=3)
        for c in js["cenas"]:
            for e in c["elementos"]:
                if e["t"] is not None:
                    self.assertGreaterEqual(e["t"], c["t0"] - 1e-6)
                    self.assertLessEqual(e["t"], c["t1"])
        self.assertEqual(sum(1 for q in cues if q["type"] == "whoosh"), len(js["cenas"]) - 1)

    def test_cores_viram_hex_para_o_runtime(self):
        js, _ = CP.compilar(self.r, self.dur, self.pal, 1080, 1920)
        p = [e for e in js["cenas"][0]["elementos"] if e["tipo"] == "pessoa"][0]
        self.assertTrue(p["look"]["camisa"].startswith("#"))

    def test_legendas_curtas_e_ordenadas(self):
        js, _ = CP.compilar(self.r, self.dur, self.pal, 1080, 1920)
        leg = js["legendas"]
        self.assertGreater(len(leg), 20)
        for l in leg:
            self.assertLessEqual(len(l["texto"]), 40)
        self.assertEqual([l["t0"] for l in leg], sorted(l["t0"] for l in leg))

    def test_legenda_nao_termina_em_palavra_fraca_quando_da(self):
        pal = [{"p": w, "t0": i * 0.3, "t1": i * 0.3 + 0.25} for i, w in enumerate("Mas depois da primeira chuva forte, o teto cede como papelão molhado.".split())]
        for b in CP.legendas(pal, 26):
            self.assertNotEqual(b["texto"].split()[-1].lower(), "o")

    def test_cta_so_quando_pedido(self):
        js, _ = CP.compilar(self.r, self.dur, self.pal, 1080, 1920)
        self.assertNotIn("cta", js)
        js, _ = CP.compilar(self.r, self.dur, self.pal, 1080, 1920, cta={"texto": "Bunkr: link na bio", "segundos": 3})
        self.assertAlmostEqual(js["duracao"] - js["cta"]["t0"], 3, places=1)


class Adapter(unittest.TestCase):
    def test_comando(self):
        cmd = ZackStyleEngine().build_command({"canal": "c", "tema": "t", "formatos": "9x16", "duracao": 45, "simular": True}, Path("/x"), "py")
        self.assertIn("criar_zack.py", cmd[2])
        self.assertIn("--simular", cmd)
        self.assertEqual(cmd[cmd.index("--duracao") + 1], "45")

    def test_valida(self):
        with self.assertRaises(ValueError):
            ZackStyleEngine().validate_job({"canal": "c", "tema": "", "formatos": "9x16"})
        with self.assertRaises(ValueError):
            ZackStyleEngine().validate_job({"canal": "c", "tema": "t", "formatos": "1x1"})

    def test_retomada_fora_de_projetos_recusada(self):
        with self.assertRaises(ValueError):
            ZackStyleEngine().build_command({"canal": "c", "tema": "t", "formatos": "9x16", "pasta": "../x"}, Path(__file__).resolve().parents[1], "py")

    def test_entrada_de_catalogo_valida(self):
        e = json.loads((Path(__file__).resolve().parents[1] / "motores" / "zack_style" / "catalogo_entry.json").read_text(encoding="utf-8"))
        self.assertEqual(e["id"], "zack_style")
        self.assertEqual(e["adapter"], "motores.adapters.zack_style:ZackStyleEngine")


if __name__ == "__main__":
    unittest.main()
