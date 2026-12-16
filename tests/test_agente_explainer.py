import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import agente_explainer as ag

ROT = {"cenas": [{"narracao": "Primeira ideia."}, {"narracao": "Segunda ideia."}, {"narracao": "Fechamento."}]}
DUR = [4.0, 5.0, 3.0]
CANAL = {"nome": "Minuto Ciencia"}


def html_ok(extra=""):
    return ('<!doctype html><html><head><script type="importmap">{"imports":{}}</script></head><body>'
            '<script type="module">import { ExplainerStage } from "/core/runtime/stage.js";\n'
            'const stage = new ExplainerStage({});\n' + extra + 'stage.start((t, st) => {});\n</script></body></html>')


class Extracao(unittest.TestCase):
    def test_bloco_cercado(self):
        self.assertTrue(ag.extrair_html("blah\n```html\n" + html_ok() + "\n```\nfim").startswith("<!doctype"))

    def test_bloco_sem_fechar(self):
        h = ag.extrair_html("```html\n<!doctype html><html><body><script>let a=1;")
        self.assertIn("let a=1", h)
        self.assertFalse(ag.esta_completo(h))

    def test_sem_html(self):
        self.assertIsNone(ag.extrair_html("desculpe, nao consigo"))

    def test_completo(self):
        self.assertTrue(ag.esta_completo(html_ok()))

    def test_continuacao_nao_duplica_linhas(self):
        base = "a\nb\nc\nd\ne\nf"
        self.assertEqual(ag._unir_continuacao(base, "e\nf\ng\nh"), base + "\ng\nh")


class Estatica(unittest.TestCase):
    def test_html_bom_passa(self):
        self.assertEqual(ag.checagem_estatica(html_ok()), [])

    def test_proibicoes(self):
        ruim = html_ok("const r = Math.random(); const n = Date.now(); fetch('x'); setTimeout(()=>1,5);\n")
        msgs = " ".join(ag.checagem_estatica(ruim))
        for chave in ("Math.random", "Date.now", "Rede", "setTimeout"):
            self.assertIn(chave, msgs)

    def test_comentario_nao_conta(self):
        self.assertEqual(ag.checagem_estatica(html_ok("// nao use Math.random() aqui\n")), [])

    def test_transformacao_de_centro_incorreta(self):
        ruim = html_ok("c.translate(bx, by); c.scale(scale, scale); c.translate(-500, -420);\\n")
        problemas = " ".join(ag.checagem_estatica(ruim))
        self.assertIn("translate(-500, -420)", problemas)

    def test_transformacao_correta_passa(self):
        bom = html_ok("c.translate(bx, by); c.scale(scale, scale); scene.draw(t);\\n")
        self.assertEqual(ag.checagem_estatica(bom), [])

    def test_transformacao_de_centro_incorreta(self):
        ruim = html_ok("c.translate(bx, by); c.scale(scale, scale); c.translate(-500, -420);\\n")
        problemas = " ".join(ag.checagem_estatica(ruim))
        self.assertIn("translate(-500, -420)", problemas)

    def test_transformacao_correta_passa(self):
        bom = html_ok("c.translate(bx, by); c.scale(scale, scale); scene.draw(t);\\n")
        self.assertEqual(ag.checagem_estatica(bom), [])

    def test_estilo_sem_three_nao_exige_importmap(self):
        html = ('<!doctype html><html><body><script type="module">import { ExplainerStage } '
                'from "/core/runtime/stage.js"; const st = new ExplainerStage({}); '
                'st.start((t, state) => {});</script></body></html>')
        self.assertEqual(ag.checagem_estatica(html), [])

    def test_three_exige_importmap(self):
        html = ('<!doctype html><html><body><script type="module">import * as THREE from "three"; '
                'import { ExplainerStage } from "/core/runtime/stage.js"; '
                'const st = new ExplainerStage({}); st.start((t, state) => {});'
                '</script></body></html>')
        problemas = " ".join(ag.checagem_estatica(html))
        self.assertIn("importmap", problemas)

    def test_trechos_omitidos(self):
        self.assertTrue(any("omitidos" in m for m in ag.checagem_estatica(html_ok("  // ...\n"))))

    def test_incompleto(self):
        self.assertTrue(any("INCOMPLETO" in m for m in ag.checagem_estatica("<html><script>x")))


class Pedido(unittest.TestCase):
    def test_pedido_tem_tudo(self):
        est = ag.carregar_estilo("mindset-minimal-ink")
        p = ag.montar_pedido(est, ROT, DUR, CANAL, "Foco", "pt-BR")
        for trecho in ("ARQUIVOS DE REFERENCIA ANEXADOS", "skill.md", "STYLE.md", "demo.html",
                       "contrato.md", "api_cheatsheet.md", "CENA 2  [4.00s -> 9.00s]",
                       "coordenadas locais", "16:9 e 9:16",
                       "Duracao total: 12.00 segundos", "Segunda ideia."):
            self.assertIn(trecho, p)
        self.assertEqual(len(est["reference_files"]), 6)


class Laco(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.est = ag.carregar_estilo("mindset-minimal-ink")
        self.chamadas = []

    def llm(self, respostas):
        it = iter(respostas)
        def f(prompt, json_mode=False):
            self.chamadas.append(prompt)
            return next(it)
        return f

    def roda(self, llm, qa, rodadas=3):
        return ag.gerar_cena_agente(llm, self.est, ROT, DUR, CANAL, "Foco", "teste_job", self.tmp, "node", {},
                                    log=lambda m: None, max_rodadas=rodadas, qa=qa)

    def test_aprova_na_segunda_rodada(self):
        ruim = "```html\n" + html_ok("const r = Math.random();\n") + "\n```"
        bom = "```html\n" + html_ok() + "\n```"
        qa = lambda rel, dur, node, env, saida_json=None: {"passou": True, "problemas": []}  # noqa: E731
        destino = self.roda(self.llm([ruim, bom]), qa)
        self.assertTrue(destino.exists())
        self.assertEqual(len(self.chamadas), 2)
        self.assertIn("Math.random", self.chamadas[1])          # o reparo cita o problema
        self.assertTrue((self.tmp / "cena_aprovada.html").exists())

    def test_continua_resposta_cortada(self):
        completo = html_ok("const x = 1;\nconst y = 2;\n")
        corte = completo.index("const y")
        r1 = "```html\n" + completo[:corte]
        r2 = "```html\n" + completo[corte:] + "\n```"
        qa = lambda rel, dur, node, env, saida_json=None: {"passou": True, "problemas": []}  # noqa: E731
        destino = self.roda(self.llm([r1, r2]), qa)
        self.assertIn("const y = 2;", destino.read_text(encoding="utf-8"))
        self.assertIn("cortada", self.chamadas[1])

    def test_reprova_depois_das_rodadas(self):
        bom = "```html\n" + html_ok() + "\n```"
        qa = lambda rel, dur, node, env, saida_json=None: {"passou": False, "problemas": ["quadro vazio"]}  # noqa: E731
        with self.assertRaises(ag.AgenteReprovado) as cm:
            self.roda(self.llm([bom, bom]), qa, rodadas=2)
        self.assertEqual(cm.exception.problemas, ["quadro vazio"])
        self.assertTrue((self.tmp / "cena_reprovada.html").exists())

    def test_resposta_sem_html_pede_de_novo(self):
        bom = "```html\n" + html_ok() + "\n```"
        qa = lambda rel, dur, node, env, saida_json=None: {"passou": True, "problemas": []}  # noqa: E731
        self.roda(self.llm(["nao sei fazer isso", bom]), qa)
        self.assertIn("nenhum bloco", self.chamadas[1])


if __name__ == "__main__":
    unittest.main()
