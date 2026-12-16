"""Testes do motor humor_cartoon. Rodar na raiz: python -m unittest tests.test_humor_integracao -v"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import engine_registry
from humor import compilar, diretor, props_lib, props_validador, tempos, vocab


class RegistroEAdapter(unittest.TestCase):
    def test_registrado_e_executavel(self):
        self.assertTrue(engine_registry.is_engine_executable("humor_cartoon"))
        self.assertEqual(engine_registry.get_adapter("humor_cartoon").engine_id, "humor_cartoon")

    def test_comando(self):
        a = engine_registry.get_adapter("humor_cartoon")
        cmd = a.build_command({"canal": "c", "tema": "t", "formatos": "9x16", "duracao": 30, "diretor": "local", "simular": True}, RAIZ, "python")
        self.assertIn("criar_humor.py", cmd[2]); self.assertIn("--simular", cmd); self.assertEqual(cmd[cmd.index("--categoria") + 1], "humor")

    def test_formato_invalido(self):
        a = engine_registry.get_adapter("humor_cartoon")
        with self.assertRaises(ValueError):
            a.build_command({"canal": "c", "tema": "t", "formatos": "1x1"}, RAIZ, "python")


class Vocabulario(unittest.TestCase):
    def test_mais_proximo(self):
        self.assertEqual(vocab.escolher("explodindo", vocab.ACOES, vocab.SIN_ACAO, "pulsar"), "estilhacar")
        self.assertEqual(vocab.escolher("voando", vocab.POSES, vocab.SIN_POSE, "parado"), "flutuando")
        self.assertEqual(vocab.escolher("felicidade", vocab.EXPRESSOES, vocab.SIN_EXPR, "neutro"), "feliz")
        lac = []; self.assertEqual(vocab.escolher("xyzabc", vocab.POSES, None, "parado", "t", lac), "parado"); self.assertEqual(len(lac), 1)

    def test_vocabulario_igual_ao_runtime(self):
        js = (RAIZ / "humor" / "runtime" / "personagens.js").read_text(encoding="utf-8")
        for e in vocab.EXPRESSOES: self.assertRegex(js, r"\b%s:\s*\{ olhos" % e, e)
        for p in vocab.POSES: self.assertRegex(js, r"\b%s:\s*\{" % p, p)


class Compilador(unittest.TestCase):
    def test_tempos_e_legenda(self):
        pal = tempos.por_peso("E se a gravidade sumisse por cinco segundos?", 4.0, 0.35)
        self.assertAlmostEqual(compilar.resolver("gravidade", pal, 4.0), pal[3]["t0"] - 0.03, places=2)
        self.assertEqual(compilar.resolver("2.5s", pal, 4.0), 2.5)
        ch = compilar.montar_legenda(pal, ["gravidade"], 3)
        self.assertTrue(any(w["d"] for c in ch for w in c["palavras"] if w["p"] == "gravidade"))

    def test_plano_completo(self):
        pal = tempos.por_peso("O copo explode de susto!", 3.0, 0.35)
        cena = {"cenario": "cidade", "personagens": [{"quem": "A", "pose": "voando"}], "props": [{"ref": "copo_agua", "acoes": [{"tipo": "explodir", "em": "explode"}]}],
                "gags": [{"tipo": "texto", "em": "explode", "texto": "BOOM!"}]}
        lac = []
        pl = compilar.compilar_cena(cena, pal, 3.0, 1080, 1920, {"copo_agua": props_lib.svg("copo_agua")}, "", {}, lac, 1)
        self.assertEqual(pl["cenario"]["id"], "rua"); self.assertEqual(pl["personagens"][0]["pose"], "flutuando")
        tipos = {g["tipo"] for g in pl["gags"]}; self.assertTrue({"explosao", "shake", "texto"} <= tipos)
        self.assertTrue(lac)

    def test_diretor_local_cobre_todas_as_cenas(self):
        r = {"titulo": "t", "cenas": [{"narracao": "E se a gravidade sumisse?"}, {"narracao": "O carro voa 100 metros!"}, {"narracao": "Qual seria a sua reacao?"}]}
        d = diretor.dirigir_local(r, {}); self.assertEqual(len(d), 3); self.assertEqual(d[-1]["gags"][-1]["tipo"], "comentario")


class Props(unittest.TestCase):
    def test_validador(self):
        ruim = "<svg viewBox='0 0 24 24'><script>x()</script><path d='M2 2 L20 2 L11 20 Z' fill='red'/></svg>"
        r = props_validador.validar(ruim, "x")
        self.assertEqual(r["status"], "corrigido"); self.assertNotIn("script", r["svg"]); self.assertIn("stroke", r["svg"])
        self.assertEqual(props_validador.validar("<svg><path d='M0 0 L1 1'", "y")["status"], "reprovado")

    def test_biblioteca(self):
        self.assertEqual(props_lib.achar("copo"), "copo_agua"); self.assertEqual(props_lib.achar("dinheiro"), "moeda")
        for n in props_lib.listar():
            self.assertEqual(props_validador.validar(props_lib.svg(n), n)["status"], "ok", n)


class CorrecoesDeCena(unittest.TestCase):
    def _plano(self, cena, narr, props, canal=None):
        pal = tempos.por_peso(narr, 6.0, 0.3)
        canal = canal or {"_palavras_video": {vocab.slug(w) for w in narr.replace("?", "").replace(".", "").split()}, "_cta": "MENSAGEM"}
        return compilar.compilar_cena(cena, pal, 6.0, 1080, 1920, {n: props_lib.svg(n) for n in props}, "", canal, [], 1)

    def test_alvo_aproximado_e_explosao_destroi_o_objeto(self):
        pl = self._plano({"personagens": [{"quem": "A"}], "props": [{"ref": "bomba"}], "gags": [{"tipo": "explosao", "em": "explodiu", "alvo": "bomba_preta"}]},
                         "A bomba do segredo explodiu.", ["bomba"])
        ex = [g for g in pl["gags"] if g["tipo"] == "explosao"][0]
        self.assertEqual(ex["alvo"], "bomba")
        self.assertIn("estilhacar", [a["tipo"] for a in pl["props"][0]["acoes"]])

    def test_cta_so_com_palavra_do_video(self):
        pl = self._plano({"personagens": [{"quem": "A"}], "gags": [{"tipo": "comentario", "em": "inicio", "texto": "BOTAO"}]}, "A mensagem errada chegou.", [])
        self.assertEqual([g for g in pl["gags"] if g["tipo"] == "comentario"][0]["texto"], "MENSAGEM")
        pl = self._plano({"personagens": [{"quem": "A"}], "gags": [{"tipo": "comentario", "em": "inicio", "texto": "mensagem"}]}, "A mensagem errada chegou.", [])
        self.assertEqual([g for g in pl["gags"] if g["tipo"] == "comentario"][0]["texto"], "mensagem")

    def test_objeto_da_biblioteca_sem_relacao_e_omitido(self):
        pl = self._plano({"personagens": [{"quem": "A"}], "props": [{"ref": "moeda"}, {"ref": "foguete", "novo": "foguete"}]}, "A mensagem errada chegou na familia.", ["moeda", "foguete"])
        self.assertEqual([p["id"] for p in pl["props"]], ["foguete"])

    def test_junto_de_e_tamanho_limitado(self):
        pl = self._plano({"personagens": [{"quem": "A"}], "props": [{"ref": "celular", "tam": 0.9}, {"ref": "carro", "novo": "x", "junto_de": "celular", "lado": "dir"}]}, "O celular vibrou.", ["celular", "carro"])
        self.assertLessEqual(pl["props"][0]["tam"], 0.34)
        self.assertEqual(pl["props"][1]["junto_de"], "celular"); self.assertEqual(pl["props"][1]["lado"], "dir")


class ComposicaoELugar(unittest.TestCase):
    def test_cenario_estavel_no_assunto(self):
        r = {"titulo": "A visita chegou e a reforma parou", "cenas": [{"narracao": "A visita chegou cedo e tocou a campainha."}, {"narracao": "A reforma estava toda bagunçada."},
                                                                          {"narracao": "Na escola, a professora soube da história."}, {"narracao": "A tinta nem tinha secado ainda."}]}
        d = [{"cenario": "rua"}, {"cenario": "parque"}, {"cenario": "sala_aula"}, {"cenario": "abstrato"}]
        lac = []; out = compilar.estabilizar_cenarios(d, r, lac)
        self.assertEqual([x["cenario"] for x in out], ["parede", "parede", "sala_aula", "parede"])
        self.assertTrue(lac)
        d[3]["gags"] = [{"tipo": "contador"}]; self.assertEqual(compilar.estabilizar_cenarios(d, r)[3]["cenario"], "abstrato")

    def test_foco_limita_lotacao(self):
        pal = tempos.por_peso("O livro e o carro e a bomba.", 4.0, 0.3)
        cena = {"foco": "dialogo", "personagens": [{"quem": "A"}, {"quem": "B"}, {"quem": "C"}], "props": [{"ref": "livro"}, {"ref": "carro"}, {"ref": "bomba"}]}
        pl = compilar.compilar_cena(cena, pal, 4.0, 1080, 1920, {n: props_lib.svg(n) for n in ("livro", "carro", "bomba")}, "", {}, [], 1)
        self.assertEqual((len(pl["personagens"]), len(pl["props"])), (2, 1))

    def test_escala_real_e_local(self):
        pal = tempos.por_peso("A campainha da porta.", 3.0, 0.3)
        cena = {"foco": "objeto", "props": [{"ref": "porta", "slot": "centro", "destaque": True}, {"ref": "campainha", "local": "parede", "junto_de": "porta", "lado": "dir", "y_m": 1.3}]}
        pl = compilar.compilar_cena(cena, pal, 3.0, 1080, 1920, {n: props_lib.svg(n) for n in ("porta", "campainha")}, "", {}, [], 1)
        porta, camp = pl["props"]
        self.assertEqual(porta["m"], 2.1); self.assertEqual(camp["local"], "parede"); self.assertEqual(camp["z"], "fundo"); self.assertEqual(camp["y_m"], 1.3)


class VariacoesDoFormatoDaIA(unittest.TestCase):
    def test_ref_novo_com_descricao(self):
        d = [{"props": [{"ref": "novo", "descricao": "escada interna vista de frente, degraus cinza", "maior_dimensao_m": 3.2},
                        {"ref": "ondas_sonoras", "junto_de": "novo", "lado": "cima"}]},
             {"props": [{"ref": "novo", "descricao": "escada interna vista de frente, degraus cinza"}, {"ref": "novo", "junto_de": "novo"}]}]
        lac = []; n = compilar.normalizar_props(d, lac)
        self.assertEqual(n[0]["props"][0]["ref"], "escada_interna_degraus"); self.assertEqual(n[0]["props"][1]["junto_de"], "escada_interna_degraus")
        self.assertEqual(n[1]["props"][0]["ref"], n[0]["props"][0]["ref"])          # mesma descricao -> mesmo desenho
        self.assertEqual(len(n[1]["props"]), 1); self.assertTrue(lac)                  # 'novo' sem descricao e omitido e registrado
        self.assertTrue(n[0]["props"][0]["novo"].startswith("escada"))


class RitmoAutomatico(unittest.TestCase):
    def _pl(self, narr, dur=7.0, canal=None, cena=None):
        pal = tempos.por_peso(narr, dur, 0.3)
        cena = cena or {"foco": "personagem", "personagens": [{"quem": "A"}], "props": [{"ref": "porta"}]}
        return compilar.compilar_cena(cena, pal, dur, 1080, 1920, {"porta": props_lib.svg("porta")}, "", canal or {}, [], 1)

    def test_camera_cobre_a_cena_em_janelas(self):
        cam = self._pl("A visita chegou cedo e tocou a porta da casa velha.", 7.0)["camera"]
        self.assertGreaterEqual(len(cam), 2); self.assertEqual(cam[0]["modo"], "push")
        self.assertAlmostEqual(cam[0]["t0"], 0.0); self.assertAlmostEqual(cam[-1]["t1"], 7.0, places=2)
        for a, b in zip(cam, cam[1:]): self.assertAlmostEqual(a["t1"], b["t0"], places=2)
        self.assertEqual(self._pl("Oi.", 1.8)["camera"], [])

    def test_tres_batidas_viram_tres_toc(self):
        gs = self._pl("Três batidas secas apareciam no prédio.", 5.0)["gags"]
        toc = [g for g in gs if g["tipo"] == "texto" and g["texto"] == "TOC!"]
        self.assertEqual(len(toc), 3); self.assertAlmostEqual(toc[1]["t0"] - toc[0]["t0"], 0.5, places=2)
        self.assertTrue(any(g["tipo"] == "shake" for g in gs)); self.assertTrue(any(g["tipo"] == "anel_choque" for g in gs))

    def test_som_respeita_o_que_a_ia_ja_pediu_e_pode_ser_desligado(self):
        cena = {"foco": "personagem", "personagens": [{"quem": "A"}], "gags": [{"tipo": "texto", "em": "estrondo", "texto": "ESTRONDO!"}]}
        gs = self._pl("Houve um estrondo na rua.", 4.0, cena=cena)["gags"]
        self.assertEqual([g["texto"] for g in gs if g["tipo"] == "texto"], ["ESTRONDO!"])
        pl = self._pl("Três batidas e um estrondo.", 5.0, canal={"humor_som": False, "humor_ritmo": False})
        self.assertFalse(any(g.get("auto") for g in pl["gags"])); self.assertEqual(pl.get("camera", []), [])


class ElementosVisuais(unittest.TestCase):
    NARR = "E se chovesse cem dias direto? No dia trinta a rua vira rio e no dia cem a cidade fica debaixo d'agua."

    def _pl(self, cena, dur=9.0, narr=None):
        pal = tempos.por_peso(narr or self.NARR, dur, 0.3)
        return compilar.compilar_cena(cena, pal, dur, 1080, 1920, {}, "", {"humor_ritmo": False, "humor_som": False}, [], 1)

    def test_calendario_com_chaves_na_fala(self):
        pl = self._pl({"foco": "personagem", "personagens": [{"quem": "A"}], "elementos": [{"tipo": "calendario", "dias": 100, "em": "chovesse", "fim": "cem",
                      "chaves": [{"em": "trinta", "v": 30}, {"em": "cem", "v": 100}], "marcar": "icone", "icone": "gota", "lixo": "x"}]})
        g = [x for x in pl["gags"] if x["tipo"] == "calendario"][0]
        self.assertNotIn("lixo", g); self.assertEqual([c["v"] for c in g["chaves"]], [30, 100]); self.assertLess(g["chaves"][0]["t0"], g["chaves"][1]["t0"])
        self.assertGreater(g["t1"] - g["t0"], 1.5)       # 'cem' aparece duas vezes: usa a ocorrencia que da uma janela util
        self.assertEqual(pl["foco"], "personagem")

    def test_elemento_grande_vira_foco_elemento(self):
        pl = self._pl({"personagens": [{"quem": "A", "slot": "centro"}, {"quem": "B"}], "elementos": [{"tipo": "celular", "titulo": "Grupo", "mensagens": [{"de": "eu", "texto": "oi", "em": "chovesse"}]}]}, 5.0)
        self.assertEqual(pl["foco"], "elemento"); self.assertEqual(len(pl["personagens"]), 1)
        self.assertEqual((pl["personagens"][0]["slot"], pl["personagens"][0]["tam"]), ("esq", 0.68))
        g = pl["gags"][0]; self.assertEqual(g["tipo"], "tela_celular"); self.assertTrue(g["grande"]); self.assertEqual(g["pos"], [0.6, 0.38])

    def test_elemento_desconhecido_e_limite(self):
        pl = self._pl({"personagens": [{"quem": "A"}], "elementos": [{"tipo": "hologramazinho"}, {"tipo": "relogio", "de": [3, 0], "ate": [3, 5]}] + [{"tipo": "placar"}] * 5})
        self.assertLessEqual(len([g for g in pl["gags"] if g["tipo"] in vocab.ELEMENTOS]), 3)

    def test_faixa_superior_um_elemento_por_vez(self):
        pl = self._pl({"personagens": [{"quem": "A"}], "elementos": [{"tipo": "titulo", "texto": "OI", "em": "chovesse", "fim": "dias"}, {"tipo": "relogio", "em": "trinta", "fim": "cem"}]}, 9.0)
        a, b = sorted([g for g in pl["gags"] if g["tipo"] in ("titulo", "relogio")], key=lambda g: g["t0"])
        self.assertLessEqual(a["t1"] + a.get("fica", 4.0), b["t0"] - 0.05)

    def test_elementos_grandes_tambem_um_por_vez(self):
        pl = self._pl({"personagens": [{"quem": "A"}], "elementos": [{"tipo": "grade", "n": 6, "em": "chovesse", "fim": "dias"}, {"tipo": "placar", "esq": {"nome": "A"}, "dir": {"nome": "B"}, "em": "trinta", "fim": "cem"}]}, 9.0)
        a, b = sorted([g for g in pl["gags"] if g["tipo"] in ("grade", "placar")], key=lambda g: g["t0"])
        self.assertLessEqual(a["t1"] + a.get("fica", 4.0), b["t0"] - 0.05)

    def test_conceito_manda_no_cenario_base(self):
        r = {"titulo": "Chuva", "cenas": [{"narracao": "A chuva cai."}, {"narracao": "A chuva continua."}]}
        out = compilar.estabilizar_cenarios([{"cenario": "rua"}, {"cenario": "rua"}], r, None, {"cenario_base": "parque", "cor": "verde"})
        self.assertEqual([x["cenario"] for x in out], ["parque", "parque"])


class SemanticaDosObjetos(unittest.TestCase):
    def _pl(self, props, narr="A maquina chamou a senha sete e o painel acendeu.", elementos=None, canal=None):
        pal = tempos.por_peso(narr, 5.0, 0.3)
        cena = {"foco": "objeto", "personagens": [{"quem": "A"}], "props": props, "elementos": elementos or []}
        return compilar.compilar_cena(cena, pal, 5.0, 1080, 1920, {p["ref"]: props_lib.svg("porta") for p in props}, "", canal or {"humor_ritmo": False, "humor_som": False}, [], 1)

    def test_objeto_grande_nao_fica_na_parede_nem_no_ar(self):
        pl = self._pl([{"ref": "dispensador", "maior_dimensao_m": 1.1, "local": "parede", "y_m": 1.4}, {"ref": "maquina", "maior_dimensao_m": 1.6, "local": "ar"},
                       {"ref": "painel", "maior_dimensao_m": 0.5, "local": "parede", "y_m": 2.2}, {"ref": "balao_voador", "maior_dimensao_m": 1.2, "local": "ar", "acoes": [{"tipo": "flutuar", "em": "senha"}]}])
        loc = {p["id"]: p["local"] for p in pl["props"]}
        self.assertEqual((loc["dispensador"], loc["maquina"], loc["painel"], loc["balao_voador"]), ("chao", "chao", "parede", "ar"))

    def test_livro_de_objetos_mesmo_desenho_em_todas_as_cenas(self):
        conc = {"objetos": [{"ref": "maquina_senha", "descricao": "maquina cinza de senhas com tela vermelha", "maior_dimensao_m": 1.6, "local": "chao"}]}
        d = [{"props": [{"ref": "maquina_senha"}]}, {"props": [{"ref": "maquina_senha", "novo": "maquina diferente toda azul"}]}]
        n = compilar.normalizar_props(d, [], conc)
        self.assertEqual(n[0]["props"][0]["novo"], conc["objetos"][0]["descricao"]); self.assertEqual(n[1]["props"][0]["novo"], conc["objetos"][0]["descricao"])
        self.assertEqual((n[0]["props"][0]["maior_dimensao_m"], n[0]["props"][0]["local"]), (1.6, "chao"))

    def test_balao_de_objeto_resolve_alvo_aproximado(self):
        pl = self._pl([{"ref": "maquina_de_senha", "maior_dimensao_m": 1.6}], elementos=[{"tipo": "balao", "alvo": "maquina", "texto": "SENHA 7!", "em": "maquina"}])
        self.assertEqual([g for g in pl["gags"] if g["tipo"] == "balao"][0]["alvo"], "maquina_de_senha")

    def test_revisar_protege_objetos_da_instalacao(self):
        from humor import revisar_props
        revisar_props.apagar(["porta"]); self.assertTrue((props_lib.AQUI / "porta.svg").exists())


if __name__ == "__main__":
    unittest.main()
