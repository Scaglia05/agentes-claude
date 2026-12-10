"""Painel local: serve o quadro e o log dos agentes em http://127.0.0.1:8765."""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PASTA = Path(__file__).resolve().parent
PLANOS = PASTA.parent / "docs" / "planos"


def _objeto(linha):
    """Uma linha do log como dicionário; linha incompleta ou que não é objeto (ex.: null) vira None."""
    try:
        valor = json.loads(linha)
    except ValueError:
        return None
    return valor if isinstance(valor, dict) else None


def _id(evento):
    """O id vira chave de dicionário: só texto serve, lista ou objeto derrubaria a leitura."""
    valor = evento.get("id")
    return valor if isinstance(valor, str) else None


def ler_dados(planos=PLANOS, limite=50):
    """Lê quadro e log; arquivo ausente ou linha incompleta não derruba o painel."""
    try:
        cartoes = json.loads((planos / "board.json").read_text(encoding="utf-8-sig"))["cartoes"]
    except (OSError, ValueError, KeyError, TypeError):
        cartoes = []
    # O navegador espera uma lista de objetos; qualquer outra coisa ("cartoes": null) vira lista vazia.
    cartoes = [c for c in cartoes if isinstance(c, dict)] if isinstance(cartoes, list) else []
    try:
        linhas = (planos / "log.jsonl").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        linhas = []
    eventos = [e for e in map(_objeto, linhas[-limite:]) if e is not None]
    # Inícios ainda abertos que saíram da janela: sem eles o agente "terminaria" sem SubagentStop
    # só porque o log cresceu. Só as linhas de início/fim são decodificadas, para o custo ficar baixo.
    fechados = {_id(e) for e in eventos if e.get("evento") == "SubagentStop"}
    abertos = {}
    for linha in linhas[:-limite]:
        if "Subagent" not in linha:
            continue
        evento = _objeto(linha)
        if evento is None or _id(evento) is None:
            continue
        if evento.get("evento") == "SubagentStart":
            abertos[_id(evento)] = evento
        elif evento.get("evento") == "SubagentStop":
            abertos.pop(_id(evento), None)
    # Limite também nos pendentes: inícios órfãos (sessão encerrada à força) não podem crescer sem fim.
    pendentes = [e for chave, e in abertos.items() if chave not in fechados][-limite:]
    return {"cartoes": cartoes, "eventos": pendentes + eventos}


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
