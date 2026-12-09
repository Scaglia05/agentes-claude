"""Painel local: serve o quadro e o log dos agentes em http://127.0.0.1:8765."""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PASTA = Path(__file__).resolve().parent
PLANOS = PASTA.parent / "docs" / "planos"


def ler_dados(planos=PLANOS, limite=50):
    """Lê quadro e log; arquivo ausente ou linha incompleta não derruba o painel."""
    try:
        cartoes = json.loads((planos / "board.json").read_text(encoding="utf-8-sig"))["cartoes"]
    except (OSError, ValueError, KeyError, TypeError):
        cartoes = []
    eventos = []
    try:
        linhas = (planos / "log.jsonl").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        linhas = []
    for linha in linhas[-limite:]:
        try:
            eventos.append(json.loads(linha))
        except ValueError:
            continue
    return {"cartoes": cartoes, "eventos": eventos}


class Painel(BaseHTTPRequestHandler):
    # Rotas fixas: nenhum caminho vindo do navegador é usado para abrir arquivo.
    def do_GET(self):
        if self.path == "/":
            self._responder("text/html", (PASTA / "index.html").read_bytes())
        elif self.path == "/editor":
            self._responder("text/html", (PASTA / "editor.html").read_bytes())
        elif self.path == "/dados":
            self._responder("application/json", json.dumps(ler_dados()).encode("utf-8"))
        else:
            self.send_error(404)

    def _responder(self, tipo, corpo):
        self.send_response(200)
        self.send_header("Content-Type", f"{tipo}; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"Painel em http://127.0.0.1:{porta} (Ctrl+C para sair)")
    ThreadingHTTPServer(("127.0.0.1", porta), Painel).serve_forever()
