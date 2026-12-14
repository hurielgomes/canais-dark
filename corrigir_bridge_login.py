"""Corrige o falso "O MyHub solicita login" no MyHub Bridge (detecção de login por texto solto -> por sinais estruturais).

Uso (CMD):   python corrigir_bridge_login.py C:\\myhub-bridge
Sem argumento usa ..\\myhub-bridge (o padrão da Fábrica). Altera SOMENTE a função ensure_login do browser.py,
guarda cópia em browser.py.bak_login e confere a sintaxe; se algo falhar, restaura a cópia. Pode rodar mais de uma vez.
Depois: execute parar_bridge.bat (o processo antigo mantém o código velho na memória) e rode o projeto de novo."""
import py_compile, re, shutil, sys
from pathlib import Path

NOVO = '    def _login_screen_detected(self) -> bool:\n        """Detecta login por sinais estruturais, não por palavras soltas da conversa.\n\n        O seletor genérico `text=Entrar` pode coincidir com conteúdo de mensagens\n        antigas e provocar falso positivo apenas em determinados chats.\n        """\n        if not self.page:\n            return True\n        try:\n            from urllib.parse import urlparse\n            path = urlparse(self.page.url).path.lower().rstrip("/")\n            if path in {"/login", "/signin", "/sign-in", "/auth", "/entrar"}:\n                return True\n        except Exception:\n            pass\n        structural = [\n            "input[type=\'password\']",\n            "input[autocomplete=\'current-password\']",\n            "form[action*=\'login\' i] input",\n        ]\n        return self.visible(structural) is not None\n\n    def ensure_login(self, *, interactive: bool = True) -> None:\n        if self._login_screen_detected():\n            if not interactive:\n                raise RuntimeError(\n                    f"O MyHub abriu uma tela de autenticação ({self.page.url}). "\n                    "Execute login.bat, autentique-se e tente novamente."\n                )\n            input("O MyHub parece solicitar login. Entre na conta na janela e pressione ENTER aqui...")\n        if self._login_screen_detected():\n            raise RuntimeError("A página ainda parece estar na tela de login.")\n'

pasta = Path(sys.argv[1] if len(sys.argv) > 1 else "../myhub-bridge").resolve()
alvo = pasta / "browser.py"
if not alvo.is_file():
    sys.exit(f"browser.py não encontrado em {pasta}. Passe a pasta do Bridge: python corrigir_bridge_login.py C:\\caminho")
bruto = alvo.read_bytes().decode("utf-8")
crlf = "\r\n" in bruto
txt = bruto.replace("\r\n", "\n")
if "_login_screen_detected" in txt:
    sys.exit(f"{alvo} já está corrigido. Se o erro continua, execute parar_bridge.bat para reiniciar o Bridge.")
padrao = re.compile(r"    def ensure_login\(self.*?(?=\n    def |\Z)", re.S)
if not padrao.search(txt) or "login_indicators" not in padrao.search(txt).group(0):
    sys.exit("Não reconheci o ensure_login deste browser.py. Nada foi alterado. Me envie o trecho.")
bak = alvo.with_name("browser.py.bak_login")
shutil.copy(alvo, bak)
novo = padrao.sub(lambda m: NOVO.rstrip("\n"), txt, count=1)
alvo.write_bytes((novo.replace("\n", "\r\n") if crlf else novo).encode("utf-8"))
try:
    py_compile.compile(str(alvo), doraise=True)
except Exception as exc:
    shutil.copy(bak, alvo)
    sys.exit(f"Erro de sintaxe após a correção ({exc}). Arquivo original restaurado.")
print(f"OK: {alvo} corrigido. Cópia do original: {bak}")
print("Agora: 1) parar_bridge.bat   2) rode o projeto de novo (o Bridge reinicia sozinho).")
