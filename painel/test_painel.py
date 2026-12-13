import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import ThreadingHTTPServer
from pathlib import Path

from servidor import Painel, ler_dados

GANCHO = Path(__file__).resolve().parent.parent / ".claude" / "hooks" / "registrar.py"


def acionar(raiz, entrada):
    return subprocess.run([sys.executable, str(GANCHO)], input=entrada.encode("utf-8"),
                          env={**os.environ, "CLAUDE_PROJECT_DIR": raiz}, capture_output=True)


class TestePainel(unittest.TestCase):
    def test_gancho_grava_sem_o_prompt(self):
        with tempfile.TemporaryDirectory() as raiz:
            acionar(raiz, json.dumps({"hook_event_name": "PreToolUse", "tool_input": {
                "subagent_type": "revisor", "description": "Revisão", "prompt": "segredo"}}))
            eventos = ler_dados(Path(raiz) / "docs" / "planos")["eventos"]
            self.assertEqual(eventos[0]["agente"], "revisor")
            self.assertEqual(eventos[0]["descricao"], "Revisão")
            self.assertNotIn("segredo", json.dumps(eventos))

    def test_gancho_ignora_agente_sem_tipo(self):
        with tempfile.TemporaryDirectory() as raiz:
            acionar(raiz, json.dumps({"hook_event_name": "SubagentStop", "agent_id": "x"}))
            acionar(raiz, json.dumps({"hook_event_name": "SubagentStop", "agent_type": "revisor", "agent_id": "y"}))
            eventos = ler_dados(Path(raiz) / "docs" / "planos")["eventos"]
            self.assertEqual([e["id"] for e in eventos], ["y"])

    def test_gancho_move_o_cartao_aberto_mais_recente(self):
        with tempfile.TemporaryDirectory() as raiz:
            pasta = Path(raiz)
            (pasta / "ferramentas").mkdir()
            origem = Path(__file__).resolve().parent.parent / "ferramentas" / "quadro.py"
            (pasta / "ferramentas" / "quadro.py").write_bytes(origem.read_bytes())
            quadro = pasta / "docs" / "planos" / "board.json"
            quadro.parent.mkdir(parents=True)
            cartao = {"id": "2026-01-01-ideia", "titulo": "Ideia", "etapa": "aprovacao"}
            antigo = {"id": "2025-01-01-velha", "titulo": "Velha", "etapa": "concluido"}
            quadro.write_text(json.dumps({"cartoes": [antigo, cartao]}), encoding="utf-8")
            acionar(raiz, json.dumps({"hook_event_name": "SubagentStart", "agent_type": "implementador", "agent_id": "a"}))
            etapas = [c["etapa"] for c in json.loads(quadro.read_text(encoding="utf-8"))["cartoes"]]
            self.assertEqual(etapas, ["concluido", "implementacao"])
            acionar(raiz, json.dumps({"hook_event_name": "SubagentStart", "agent_type": "revisor", "agent_id": "b"}))
            etapas = [c["etapa"] for c in json.loads(quadro.read_text(encoding="utf-8"))["cartoes"]]
            self.assertEqual(etapas, ["concluido", "revisao"])

    def test_todo_agente_que_altera_etapa_esta_mapeado(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("registrar", GANCHO)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        self.assertEqual(modulo.ETAPA_DO_AGENTE["front"], "implementacao")
        self.assertEqual(modulo.ETAPA_DO_AGENTE["seguranca"], "revisao")

    def test_gancho_nao_falha_com_entrada_invalida(self):
        with tempfile.TemporaryDirectory() as raiz:
            self.assertEqual(acionar(raiz, "isto não é json").returncode, 0)

    def test_sem_arquivos_ou_com_linha_incompleta(self):
        with tempfile.TemporaryDirectory() as raiz:
            planos = Path(raiz)
            self.assertEqual(ler_dados(planos), {"cartoes": [], "eventos": []})
            (planos / "log.jsonl").write_text('{"evento":"SubagentStart"}\n{"eve', encoding="utf-8")
            self.assertEqual(len(ler_dados(planos)["eventos"]), 1)

    def test_linha_null_e_cartoes_null_sao_descartados(self):
        with tempfile.TemporaryDirectory() as raiz:
            planos = Path(raiz)
            (planos / "log.jsonl").write_text('null\n[1]\n{"evento":"SubagentStop","id":"a"}\n', encoding="utf-8")
            (planos / "board.json").write_text('{"cartoes": null}', encoding="utf-8")
            self.assertEqual(ler_dados(planos), {"cartoes": [], "eventos": [{"evento": "SubagentStop", "id": "a"}]})

    def test_id_que_nao_e_texto_nao_derruba_a_leitura(self):
        with tempfile.TemporaryDirectory() as raiz:
            planos = Path(raiz)
            linhas = ['{"evento":"SubagentStart","id":{"a":1}}', '{"evento":"SubagentStop","id":[1]}']
            linhas += ['{"evento":"PreToolUse"}'] * 5 + ['{"evento":"SubagentStop","id":[1]}']
            (planos / "log.jsonl").write_text("\n".join(linhas), encoding="utf-8")
            self.assertEqual(len(ler_dados(planos, limite=3)["eventos"]), 3)

    def test_inicio_aberto_fora_da_janela_continua(self):
        with tempfile.TemporaryDirectory() as raiz:
            planos = Path(raiz)
            linhas = [{"evento": "SubagentStart", "agente": "arquiteto", "id": "aberto"},
                      {"evento": "SubagentStart", "agente": "revisor", "id": "fechado"},
                      {"evento": "SubagentStop", "agente": "revisor", "id": "fechado"},
                      {"evento": "SubagentStart", "agente": "implementador", "id": "fecha-depois"}]
            linhas += [{"evento": "PreToolUse", "agente": "x"}] * 10
            linhas.append({"evento": "SubagentStop", "agente": "implementador", "id": "fecha-depois"})
            (planos / "log.jsonl").write_text("".join(json.dumps(l) + "\n" for l in linhas), encoding="utf-8")
            eventos = ler_dados(planos, limite=5)["eventos"]
            # Só o início sem fim sobrevive; o encerrado dentro da janela não é reinserido.
            self.assertEqual(eventos[0]["id"], "aberto")
            self.assertEqual(len(eventos), 6)
            self.assertEqual([e.get("id") for e in eventos if e["evento"] == "SubagentStart"], ["aberto"])


class TesteRotas(unittest.TestCase):
    def setUp(self):
        # Porta 0: o sistema escolhe uma livre, sem conflitar com um painel aberto.
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), Painel)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        self.base = f"http://127.0.0.1:{servidor.server_address[1]}"
        # Sem proxy: variáveis de ambiente não podem desviar o acesso local.
        self.abrir = urllib.request.build_opener(urllib.request.ProxyHandler({})).open

    def test_painel_responde_com_cena_faixa_e_demonstracao(self):
        with self.abrir(self.base + "/", timeout=5) as resposta:
            self.assertEqual(resposta.headers.get_content_type(), "text/html")
            pagina = resposta.read().decode("utf-8")
        for marca in ('id="cena"', 'id="faixa"', 'id="botao-demo"', 'id="selo-demo" hidden', 'id="marca-demo" hidden'):
            with self.subTest(marca=marca):
                self.assertIn(marca, pagina)

    def test_editor_responde_html(self):
        with self.abrir(self.base + "/editor", timeout=5) as resposta:
            self.assertEqual(resposta.status, 200)
            self.assertEqual(resposta.headers.get_content_type(), "text/html")
            self.assertIn('id="formulario"', resposta.read().decode("utf-8"))

    def test_rota_desconhecida(self):
        for caminho in ("/nada", "/editor.html", "/../CLAUDE.md"):
            with self.subTest(caminho=caminho):
                with self.assertRaises(urllib.error.HTTPError) as contexto:
                    self.abrir(self.base + caminho, timeout=5)
                self.assertEqual(contexto.exception.code, 404)
                contexto.exception.close()


PAGINA = (Path(__file__).resolve().parent / "index.html").read_text(encoding="utf-8")
AGORA = 1_800_000_000_000  # instante fixo, em milissegundos, para o resultado não depender do relógio
TIME = ["arquiteto", "front", "implementador", "orquestrador", "revisor", "seguranca"]
AGENTES = Path(__file__).resolve().parent.parent / ".claude" / "agents"


class TesteTime(unittest.TestCase):
    """A página tem os nomes fixos: um agente sem boneco sumiria do painel sem erro nenhum."""

    def test_painel_conhece_todos_os_agentes_definidos(self):
        nomes = json.loads(re.search(r"const NOMES = (\[[^\]]*\]);", PAGINA).group(1))
        self.assertEqual(sorted(nomes), TIME)
        # Em projeto instalado pode haver agentes do usuário; aqui, a base tem de bater com a pasta.
        self.assertEqual(sorted(a.stem for a in AGENTES.glob("*.md")), TIME)

    def test_cada_agente_tem_nome_do_arquivo_e_cor_propria(self):
        cores = []
        for arquivo in AGENTES.glob("*.md"):
            cabecalho = arquivo.read_text(encoding="utf-8").split("---")[1]
            self.assertIn(f"\nname: {arquivo.stem}\n", cabecalho)
            cores.append(re.search(r"^color: (\w+)$", cabecalho, re.MULTILINE).group(1))
        self.assertEqual(len(set(cores)), len(cores), cores)


class TestePagina(unittest.TestCase):
    def test_sem_recurso_de_rede(self):
        # O instalador copia só este arquivo: ele precisa funcionar sozinho e sem internet.
        self.assertIsNone(re.search(r"""(src|href)=["'](https?:)?//|@import|url\(\s*["']?https?:""", PAGINA))

    def test_dados_nunca_viram_html(self):
        for proibido in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
            with self.subTest(proibido=proibido):
                self.assertNotIn(proibido, PAGINA)

    def test_pagina_so_le_dados(self):
        # A demonstração não pode gravar nada: o único acesso ao servidor é a leitura de /dados.
        self.assertEqual(re.findall(r"fetch\(([^)]*)\)", PAGINA), ['"/dados"'])
        self.assertNotRegex(PAGINA, r"XMLHttpRequest|sendBeacon|localStorage|WebSocket")


@unittest.skipUnless(shutil.which("node"), "node não instalado")
class TesteLogicaDaPagina(unittest.TestCase):
    def rodar(self, expressao):
        """Executa no node apenas o trecho da página que não depende do navegador."""
        trecho = PAGINA.split("// --- logica: inicio")[1].split("// --- logica: fim")[0]
        codigo = f"{trecho}\nconst AGORA = {AGORA};\nprocess.stdout.write(JSON.stringify({expressao}));"
        saida = subprocess.run(["node", "-"], input=codigo.encode("utf-8"), capture_output=True, timeout=30)
        self.assertEqual(saida.returncode, 0, saida.stderr.decode("utf-8", "replace"))
        return json.loads(saida.stdout.decode("utf-8"))

    def equipe(self, cartoes, eventos):
        return self.rodar(f"estadoDaEquipe({json.dumps(cartoes)}, {json.dumps(eventos)}, AGORA)")

    @staticmethod
    def inicio(agente, minutos_atras=1, descricao=None, ident=None):
        quando = datetime.fromtimestamp(AGORA / 1000 - minutos_atras * 60, timezone.utc).isoformat()
        eventos = [{"quando": quando, "evento": "SubagentStart", "agente": agente, "id": ident or agente}]
        if descricao:
            eventos.insert(0, {"quando": quando, "evento": "PreToolUse", "agente": agente, "descricao": descricao})
        return eventos

    def test_sem_dados_todos_livres(self):
        equipe = self.equipe([], [])
        self.assertEqual(sorted(equipe), TIME)
        self.assertEqual({a["estado"] for a in equipe.values()}, {"livre"})

    def test_front_e_seguranca_abertos_ao_mesmo_tempo(self):
        equipe = self.equipe([], self.inicio("front", descricao="Montar a tela") + self.inicio("seguranca"))
        self.assertEqual((equipe["front"]["estado"], equipe["front"]["tarefa"]), ("trabalhando", "Montar a tela"))
        self.assertEqual(equipe["seguranca"]["estado"], "trabalhando")
        # O nome na tela leva acento; o id do agente, não.
        self.assertEqual(equipe["orquestrador"]["tarefa"], "Acompanhando Pixel e Ômega")

    def test_tarefa_do_agente_ativo_e_do_orquestrador(self):
        equipe = self.equipe([], self.inicio("revisor", descricao="Revisar a trava"))
        self.assertEqual(equipe["revisor"]["estado"], "trabalhando")
        self.assertEqual(equipe["revisor"]["tarefa"], "Revisar a trava")
        self.assertEqual(equipe["orquestrador"]["tarefa"], "Acompanhando Lupa")

    def test_inicio_antigo_ou_encerrado_nao_conta(self):
        eventos = self.inicio("arquiteto", minutos_atras=45) + self.inicio("revisor")
        eventos.append({"evento": "SubagentStop", "agente": "revisor", "id": "revisor"})
        self.assertEqual({a["estado"] for a in self.equipe([], eventos).values()}, {"livre"})

    def test_ficha_em_preparo_e_aguardando_aprovacao(self):
        ficha = self.equipe([{"titulo": "Ideia", "etapa": "ficha"}], [])["orquestrador"]
        self.assertEqual((ficha["estado"], ficha["tarefa"]), ("trabalhando", "Preparando a ficha: Ideia"))
        aprovacao = self.equipe([{"titulo": "Ideia", "etapa": "aprovacao"}], [])["orquestrador"]
        self.assertEqual((aprovacao["estado"], aprovacao["tarefa"]), ("aguardando", "Aprovar a ficha: Ideia"))

    def test_registro_manual_aparece_e_encerra_no_painel(self):
        comando = Path(__file__).resolve().parent.parent / "ferramentas" / "registro.py"
        with tempfile.TemporaryDirectory() as raiz:
            planos = Path(raiz)

            def registrar(*argumentos):
                return subprocess.run(
                    [sys.executable, "-B", str(comando), *argumentos, "--arquivo", str(planos / "log.jsonl")],
                    capture_output=True, timeout=30).returncode

            def revisor():
                eventos = json.dumps(ler_dados(planos)["eventos"])
                # O registro usa a hora real, então aqui o "agora" também precisa ser o real.
                return self.rodar(f"estadoDaEquipe([], {eventos}, Date.now()).revisor")

            # Duas voltas: o mesmo id precisa abrir de novo depois de fechado.
            for tarefa in ("Primeira", "Segunda"):
                with self.subTest(tarefa=tarefa):
                    self.assertEqual(registrar("inicio", "revisor", "--descricao", tarefa), 0)
                    self.assertEqual((revisor()["estado"], revisor()["tarefa"]), ("trabalhando", tarefa))
                    self.assertEqual(registrar("fim", "revisor"), 0)
                    self.assertEqual(revisor()["estado"], "livre")

            antes = (planos / "log.jsonl").read_bytes()
            # Caso de borda: apelido ou nome errado não pode sujar o log.
            self.assertEqual(registrar("inicio", "Lupa"), 2)
            self.assertEqual((planos / "log.jsonl").read_bytes(), antes)

    def test_registro_manual_conhece_o_mesmo_time(self):
        texto = (Path(__file__).resolve().parent.parent / "ferramentas" / "registro.py").read_text(encoding="utf-8")
        nomes = re.search(r"^AGENTES = \(([^)]*)\)", texto, re.MULTILINE).group(1)
        self.assertEqual(sorted(re.findall(r'"(\w+)"', nomes)), TIME)

    def test_descricao_longa_e_cortada_no_balao_e_inteira_na_faixa(self):
        longa = "x" * 500
        self.assertEqual(self.equipe([], self.inicio("revisor", descricao=longa))["revisor"]["tarefa"], longa)
        self.assertEqual(self.rodar(f"encurtar({json.dumps(longa)}, 72)"), "x" * 71 + "…")
        self.assertEqual(self.rodar('encurtar("curta", 72)'), "curta")

    def test_demonstracao_passa_por_todos_os_agentes_e_termina_livre(self):
        passos = self.rodar("roteiroDemo(AGORA).map(p => estadoDaEquipe(p.cartoes, p.eventos, AGORA))")
        ativos = [{nome for nome, a in p.items() if a["estado"] == "trabalhando"} for p in passos]
        self.assertEqual(set().union(*ativos), set(TIME))
        for dupla in ({"implementador", "front"}, {"revisor", "seguranca"}):
            with self.subTest(dupla=dupla):
                self.assertTrue(any(dupla <= juntos for juntos in ativos))
        self.assertIn("aguardando", [p["orquestrador"]["estado"] for p in passos])
        self.assertEqual({a["estado"] for a in passos[-1].values()}, {"livre"})

    def test_aguardando_voce_tem_prioridade_sobre_acompanhar(self):
        orq = self.equipe([{"titulo": "Ideia", "etapa": "aprovacao"}], self.inicio("revisor"))["orquestrador"]
        self.assertEqual((orq["estado"], orq["tarefa"]), ("aguardando", "Aprovar a ficha: Ideia"))

    def test_so_termina_quem_tem_subagentstop_do_inicio_aberto(self):
        abertos = self.inicio("arquiteto", ident="a1") + self.inicio("revisor", ident="r1")
        parada = [{"evento": "SubagentStop", "agente": "revisor", "id": "r1"}]
        self.assertEqual(self.rodar(f"[...terminaram({json.dumps(abertos)}, {json.dumps(parada)})]"), ["revisor"])
        # Sumir do log (ou passar de 30 min) não é término.
        self.assertEqual(self.rodar(f"[...terminaram({json.dumps(abertos)}, [])]"), [])
        sem_id = [{"evento": "SubagentStop", "agente": "arquiteto"}]
        self.assertEqual(self.rodar(f"[...terminaram({json.dumps(abertos)}, {json.dumps(sem_id)})]"), [])

    def test_normalizar_descarta_o_que_nao_e_objeto(self):
        self.assertEqual(self.rodar('normalizarDados({cartoes: null, eventos: [null, 3, [], {evento: "x"}]})'),
                         {"cartoes": [], "eventos": [{"evento": "x"}]})
        self.assertEqual(self.rodar("normalizarDados(null)"), {"cartoes": [], "eventos": []})


# Navegador falso, só com o que a página usa: DOM mínimo, canvas que aceita qualquer chamada,
# relógio controlado e fetch configurável. Os nomes começam com "__" para não colidir com a página.
NAVEGADOR_FALSO = r"""
const __ids = {};
class __Elemento {
  constructor(tag) {
    this.tagName = tag; this.filhos = []; this._texto = ""; this.hidden = false; this.className = "";
    this.style = {setProperty() {}}; this.ouvintes = {}; this.width = 0; this.height = 0;
    this.offsetWidth = 120; this.offsetHeight = 30; this.clientWidth = 1200;
    const classes = new Set();
    this.classList = {toggle: (n, f) => ((f ?? !classes.has(n)) ? classes.add(n) : classes.delete(n)), contains: n => classes.has(n)};
  }
  get textContent() { return this._texto + this.filhos.map(f => f.textContent).join(""); }
  set textContent(v) { this._texto = String(v); this.filhos = []; }
  get firstChild() { return this.filhos[0] ?? null; }
  append(...n) { this.filhos.push(...n); }
  replaceChildren(...n) { this.filhos = n; }
  addEventListener(tipo, f) { this.ouvintes[tipo] = f; }
  getContext() {
    const guardado = {};
    return new Proxy(guardado, {
      get: (_, k) => (k in guardado ? guardado[k] : k === "createLinearGradient" ? () => ({addColorStop() {}}) : () => {}),
      set: (_, k, v) => { guardado[k] = v; return true; },
    });
  }
}
globalThis.document = {createElement: t => new __Elemento(t), getElementById: id => (__ids[id] ??= new __Elemento("div"))};
globalThis.window = {innerWidth: 1366, devicePixelRatio: 1};
globalThis.ResizeObserver = class { observe() {} };
let __quadro = null, __agora = 0, __proximo = 1;
const __tarefas = [];
globalThis.requestAnimationFrame = f => { __quadro = f; };
globalThis.setTimeout = (f, ms = 0, ...args) => { __tarefas.push({id: __proximo, quando: __agora + ms, f, args}); return __proximo++; };
globalThis.clearTimeout = id => { const i = __tarefas.findIndex(t => t.id === id); if (i >= 0) __tarefas.splice(i, 1); };
const __esperar = () => new Promise(r => setImmediate(r));
async function __avancar(ms) {
  const fim = __agora + ms;
  for (;;) {
    __tarefas.sort((a, b) => a.quando - b.quando);
    if (!__tarefas.length || __tarefas[0].quando > fim) break;
    const t = __tarefas.shift();
    __agora = t.quando;
    t.f(...t.args);
    await __esperar();
  }
  __agora = fim;
  await __esperar();
}
const __rede = {modo: "ok", dados: {cartoes: [], eventos: []}};
globalThis.fetch = async () => {
  if (__rede.modo === "caiu") throw new TypeError("Failed to fetch");
  return {ok: true, status: 200, json: async () => {
    if (__rede.modo === "ilegivel") throw new SyntaxError("Unexpected token");
    return JSON.parse(JSON.stringify(__rede.dados));
  }};
};
"""

ROTEIRO_DO_TESTE = r"""
(async () => {
  const r = {};
  const quando = new Date().toISOString();
  const real = {cartoes: [], eventos: [
    {quando, evento: "PreToolUse", agente: "revisor", descricao: "Revisar real"},
    {quando, evento: "SubagentStart", agente: "revisor", id: "real"}]};
  const estado = () => ({
    selo: porId("selo-demo").hidden, marca: porId("marca-demo").hidden, botao: porId("botao-demo").textContent,
    aviso: porId("aviso").hidden ? "" : porId("aviso").textContent, revisor: faixa.revisor.tarefa.textContent,
    velho: porId("cena").classList.contains("desatualizado") && porId("faixa").classList.contains("desatualizado")
      && !porId("marca-velho").hidden,
  });
  const quadros = n => { for (let i = 0; i < n; i++) __quadro(performance.now() + i * 16); };

  __rede.dados = real;
  await __avancar(0);
  quadros(3);                                            // o desenho da cena roda sem erro
  r.inicio = estado();

  porId("botao-demo").ouvintes.click();
  r.demo = estado();
  const vistos = new Set();
  for (let s = 0; s < 46; s++) {                         // o roteiro dura 45 s
    await __avancar(1000);
    quadros(1);
    for (const n of NOMES) if (cena.equipe && cena.equipe[n].estado === "trabalhando") vistos.add(n);
  }
  r.vistos = [...vistos].sort();
  r.fimDoRoteiro = estado();

  porId("botao-demo").ouvintes.click();
  await __avancar(4000);
  porId("botao-demo").ouvintes.click();                 // parar no meio
  r.parada = estado();
  await __avancar(60000);                                // o roteiro não pode continuar sozinho
  r.depoisDeParar = estado();

  __rede.modo = "caiu";
  await __avancar(3000);
  r.semRede = estado();
  const antes = NOMES.map(n => [cena.agentes[n].x, cena.agentes[n].y]);
  quadros(30);
  r.parados = JSON.stringify(antes) === JSON.stringify(NOMES.map(n => [cena.agentes[n].x, cena.agentes[n].y]));
  __rede.modo = "ok";
  await __avancar(3000);
  r.voltou = estado();

  __rede.dados = {cartoes: null, eventos: [null, ...real.eventos]};
  await __avancar(3000);
  r.malformado = estado();
  __rede.modo = "ilegivel";
  await __avancar(3000);
  r.ilegivel = estado();
  __rede.modo = "ok";

  // Comemoração: sumir do log não comemora; SubagentStop do início aberto comemora.
  const inicio = id => ({cartoes: [], eventos: [{quando, evento: "SubagentStart", agente: "implementador", id}]});
  __rede.dados = inicio("i1");
  await __avancar(3000);
  cena.confetes = [];
  __rede.dados = {cartoes: [], eventos: []};
  await __avancar(3000);
  r.sumiu = {confetes: cena.confetes.length, envelopes: cena.envelopes.filter(e => e.de === "implementador").length};
  __rede.dados = inicio("i2");
  await __avancar(3000);
  __rede.dados = {cartoes: [], eventos: [...inicio("i2").eventos, {quando, evento: "SubagentStop", agente: "implementador", id: "i2"}]};
  await __avancar(3000);
  r.terminou = {confetes: cena.confetes.length, envelopes: cena.envelopes.filter(e => e.de === "implementador").length};

  // Dois chamados na mesma leitura: o anúncio cita os dois.
  __rede.dados = {cartoes: [], eventos: ["front", "seguranca"].map(a => ({quando, evento: "SubagentStart", agente: a, id: a}))};
  await __avancar(3000);
  r.dupla = {anuncio: cena.agentes.orquestrador.anuncio.texto,
             estados: [cena.equipe.front.estado, cena.equipe.seguranca.estado]};

  // Todo agente tem desenho, lote e pose de trabalho (o boneco só chega ao posto depois de andar).
  r.semDesenho = NOMES.filter(n => ![VISUAL, COR, PLACAS, JANELAS, CONSTRUCOES, LARGA.lotes, ESTREITA.lotes].every(m => m[n]));
  for (const nome of NOMES) {
    for (const acao of ["trabalhando", "acenando", "festejando", "dormindo"]) {
      boneco(cena.ctx, nome, 0, 0, 1, {t: 1, passo: 0, andando: false, acao});
    }
    for (const t of [0, 0.3, 1.7, 5]) efeitos(cena.ctx, nome, t);
  }
  const grade = p => [0, 1].map(i => new Set(NOMES.map(n => p.lotes[n][i])).size).concat(new Set(NOMES.map(n => String(p.lotes[n]))).size);
  r.grade = {larga: grade(LARGA), estreita: grade(ESTREITA)};
  window.innerWidth = 400;                               // troca para o arranjo estreito
  porId("cena").clientWidth = 368;
  ajustar();
  quadros(2);
  r.dentro = NOMES.every(n => { const a = cena.agentes[n]; return cena.plano === ESTREITA && a.x < ESTREITA.w && a.y < ESTREITA.h; });

  process.stdout.write(JSON.stringify(r));
})();
"""


@unittest.skipUnless(shutil.which("node"), "node não instalado")
class TesteScriptInteiro(unittest.TestCase):
    """Roda o script completo da página: um erro fora do trecho de lógica também precisa reprovar."""

    @classmethod
    def setUpClass(cls):
        cls.script = PAGINA.split("<script>")[1].split("</script>")[0]

    def test_sintaxe_do_script_inteiro(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "pagina.js"
            arquivo.write_text(self.script, encoding="utf-8")
            saida = subprocess.run(["node", "--check", str(arquivo)], capture_output=True, timeout=30)
        self.assertEqual(saida.returncode, 0, saida.stderr.decode("utf-8", "replace"))

    def test_demonstracao_falhas_e_comemoracao_no_navegador_falso(self):
        # Estado inicial vindo do próprio HTML (hidden e texto), para o teste não divergir da página.
        iniciais = "".join(
            f"__ids[{json.dumps(ident)}] = Object.assign(new __Elemento({json.dumps(tag)}), "
            f"{{hidden: {json.dumps(' hidden' in resto)}, _texto: {json.dumps(texto)}}});\n"
            for tag, ident, resto, texto in re.findall(r'<(\w+)[^>]*?\bid="([^"]+)"([^>]*)>([^<]*)', PAGINA))
        codigo = NAVEGADOR_FALSO + iniciais + self.script + ROTEIRO_DO_TESTE
        saida = subprocess.run(["node", "-"], input=codigo.encode("utf-8"), capture_output=True, timeout=60)
        self.assertEqual(saida.returncode, 0, saida.stderr.decode("utf-8", "replace"))
        r = json.loads(saida.stdout.decode("utf-8"))
        real = {"selo": True, "marca": True, "botao": "Ver demonstração", "aviso": "", "revisor": "Revisar real",
                "velho": False}
        self.assertEqual(r["inicio"], real)
        self.assertEqual((r["demo"]["selo"], r["demo"]["marca"], r["demo"]["botao"]), (False, False, "Parar demonstração"))
        self.assertEqual(r["vistos"], TIME)
        # Fim do roteiro e parada manual voltam aos dados reais, sem selo.
        self.assertEqual(r["fimDoRoteiro"], real)
        self.assertEqual(r["parada"], real)
        self.assertEqual(r["depoisDeParar"], real)
        # Sem rede: aviso próprio, cena e faixa marcadas e bonecos parados; ao voltar, tudo some.
        self.assertEqual((r["semRede"]["aviso"], r["semRede"]["velho"]), ("Sem conexão com o painel", True))
        self.assertTrue(r["parados"])
        self.assertEqual(r["voltou"], real)
        # Dado malformado não é falta de conexão.
        self.assertEqual(r["malformado"], real)
        self.assertEqual(r["ilegivel"]["aviso"], "Dados do painel ilegíveis")
        self.assertEqual(r["sumiu"], {"confetes": 0, "envelopes": 0})
        self.assertGreater(r["terminou"]["confetes"], 0)
        self.assertEqual(r["terminou"]["envelopes"], 1)
        self.assertEqual(r["dupla"], {"anuncio": "Sua vez, Pixel e Ômega!", "estados": ["trabalhando"] * 2})
        self.assertEqual(r["semDesenho"], [])
        # [colunas, linhas, lotes distintos]: 3 x 2 na tela larga e 2 x 3 na estreita.
        self.assertEqual(r["grade"], {"larga": [3, 2, 6], "estreita": [2, 3, 6]})
        self.assertTrue(r["dentro"])


if __name__ == "__main__":
    unittest.main()
