#!/usr/bin/env python3
"""Big Boss v3.1 — terminal + web em um arquivo. Só biblioteca padrão. Windows/Termux/Linux.
Uso: python strix-code.py | --web | -y.  No terminal: /web abre a interface.
Chaves: GROQ_API_KEY, GROQ_API_KEY2, GROQ_API_KEY3 (rotação + failover no 429).
"""
import os, sys, re, json, time, html, uuid, random, atexit, difflib, fnmatch, signal
import tempfile, subprocess, threading, shutil
import urllib.request, urllib.error, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

try:
    import readline
except ImportError:
    readline = None


def load_env():
    for f in (Path(".env"), Path("strix-code.env"),
              Path.home() / ".strix-code.env", Path.home() / "strix-code.env"):
        if not f.is_file():
            continue
        for linha in f.read_text(encoding="utf-8", errors="replace").splitlines():
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            k, v = linha.split("=", 1)
            k = k.strip().removeprefix("export ").strip()
            os.environ.setdefault(k, v.strip().strip('"').strip("'"))


load_env()
BIG = "Big Boss"
VERSAO = "3.1"
API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b")
KEY = os.environ.get("GROQ_API_KEY", "")
AUTO = "-y" in sys.argv
MAX_OUT = int(os.environ.get("GROQ_MAX_OUT", "8000"))
MAX_STEPS = 25
MAX_STEPS_SUB = 12
PARALELO = max(1, int(os.environ.get("GROQ_PARALELO", "2")))
LIMITE_CTX = int(os.environ.get("GROQ_CONTEXTO_CHARS", "16000"))
CMD_TIMEOUT = int(os.environ.get("GROQ_CMD_TIMEOUT", "120"))
UA = "Mozilla/5.0 bigboss/3.1"
MEM_DIR = Path.home() / ".strix-code"
MEM = MEM_DIR / "memoria.md"
EQUIPE = MEM_DIR / "agentes.json"
HIST = MEM_DIR / "historico"
IO = threading.RLock()
DADOS = threading.RLock()
TL = threading.local()
ESTADO = {}
TOKENS = {"total": 0}
CANCEL = threading.Event()
IGNORAR_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".mypy_cache", ".cache", "dist", "build"}
COR_ATIVA = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


class Cancelado(RuntimeError):
    pass


def cor(s, c):
    return f"\033[{c}m{s}\033[0m" if COR_ATIVA else s


def scratch_path(agente=None):
    nome = re.sub(r"[^a-z0-9]+", "-", (agente or getattr(TL, "agente", BIG)).lower())
    return Path(tempfile.gettempdir()) / f"strix-code-rascunho-{os.getpid()}-{nome}.txt"


S = {"type": "string"}
I = {"type": "integer"}


def T(name, desc, props=None, req=()):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props or {}, "required": list(req)}}}


TOOLS = {t["function"]["name"]: t for t in [
    T("listar_dir", "Lista arquivos de um diretório.", {"caminho": S}),
    T("ler_arquivo", "Lê arquivo de texto; use inicio/linhas p/ trechos.", {"caminho": S, "inicio": I, "linhas": I}, ["caminho"]),
    T("escrever_arquivo", "Cria/sobrescreve arquivo com conteúdo completo.", {"caminho": S, "conteudo": S}, ["caminho", "conteudo"]),
    T("editar_arquivo", "Substitui trecho exato, único e não vazio. Leia antes e faça alterações pequenas em chamadas separadas.", {"caminho": S, "antigo": S, "novo": S}, ["caminho", "antigo", "novo"]),
    T("buscar_texto", "grep recursivo: retorna arquivo:linha:trecho.", {"padrao": S, "caminho": S, "glob": S, "max_resultados": I}, ["padrao"]),
    T("procurar_arquivos", "glob recursivo por nome.", {"padrao": S, "caminho": S}, ["padrao"]),
    T("rodar_comando", "Executa comando shell, retorna stdout+stderr.", {"comando": S, "timeout": I}, ["comando"]),
    T("pesquisar_web", "DuckDuckGo: títulos, URLs, trechos.", {"consulta": S}, ["consulta"]),
    T("abrir_pagina", "Baixa página, texto + links.", {"url": S}, ["url"]),
    T("rascunho_anotar", "Nota temporária (some após resposta).", {"texto": S}, ["texto"]),
    T("rascunho_ler", "Lê rascunho temporário."),
    T("memoria_salvar", "Fato duradouro sobre o usuário.", {"fato": S}, ["fato"]),
    T("memoria_esquecer", "Apaga linhas com o trecho.", {"trecho": S}, ["trecho"]),
    T("memoria_ler", "Lê memória permanente."),
    T("agente_listar", "Lista equipe."),
    T("agente_criar", "Contrata agente.", {"nome": S, "funcao": S, "ferramentas": {"type": "array", "items": S}, "modelo": S, "chave_env": S}, ["nome", "funcao"]),
    T("agente_demitir", "Demite agente.", {"nome": S}, ["nome"]),
    T("agente_delegar", "Tarefa a um agente (passe contexto).", {"agente": S, "tarefa": S}, ["agente", "tarefa"]),
    T("agente_delegar_varios", "Várias tarefas em paralelo.", {"tarefas": {"type": "array", "items": {"type": "object", "properties": {"agente": S, "tarefa": S}, "required": ["agente", "tarefa"]}}}, ["tarefas"]),
]}
G_BASE = ["listar_dir", "ler_arquivo", "buscar_texto", "procurar_arquivos", "pesquisar_web", "abrir_pagina", "rascunho_anotar", "rascunho_ler"]
G_ESCRITA = ["escrever_arquivo", "editar_arquivo", "rodar_comando"]
G_MEM = ["memoria_salvar", "memoria_esquecer", "memoria_ler"]
G_EQUIPE = ["agente_listar", "agente_criar", "agente_demitir", "agente_delegar", "agente_delegar_varios"]
BIG_TOOLS = G_BASE + G_ESCRITA + G_MEM + G_EQUIPE


def prompt_base():
    return f"""Você é o {BIG}, agente chefe de programação no terminal do usuário.
Diretório atual: {os.getcwd()}
Explore antes de editar; localize com buscar_texto/procurar_arquivos; mudanças pequenas; verifique rodando.
Responda em português, curto e direto. Cite URLs ao pesquisar. Não invente.
memoria_*: fatos duradouros; NUNCA salve senhas/chaves/documentos/dados bancários.
Equipe: delegue só quando valer a pena; agentes não veem esta conversa nem a memória; passe contexto completo."""


def say(*a):
    with IO:
        print(*a, flush=True)


def cut(s, limite=None):
    limite = limite or MAX_OUT
    return s if len(s) <= limite else s[:limite] + f"\n...[cortado, {len(s)} chars]"


def ask(msg, forcar=False):
    if AUTO and not forcar:
        return True
    if CANCEL.is_set():
        return False
    ag = getattr(TL, "agente", BIG)
    pref = f"[{ag}] " if ag != BIG else ""
    with IO:
        try:
            return input(cor(f"{pref}{msg} [s/N] ", 33)).strip().lower() in ("s", "sim", "y")
        except (EOFError, KeyboardInterrupt):
            return False


def fmt_tk(n):
    return f"{n/1000:.1f}k" if n >= 1000 else str(n)


def barra(i, n, w=10):
    k = round(w * i / n) if n else 0
    return "▓" * k + "░" * (w - k)


def espera_cancelavel(seg):
    fim = time.monotonic() + seg
    while time.monotonic() < fim:
        if CANCEL.is_set():
            raise Cancelado()
        time.sleep(min(0.5, max(0.05, fim - time.monotonic())))


def escrita_atomica(p, texto, modo=None):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(p.parent), prefix=p.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto)
        if modo is None and p.exists():
            modo = p.stat().st_mode & 0o777
        os.replace(tmp, p)
        if modo is not None:
            try:
                os.chmod(p, modo)
            except OSError:
                pass
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def prever_diff(caminho, novo):
    try:
        atual = Path(caminho).read_text(encoding="utf-8", errors="replace")
    except OSError:
        atual = ""
    d = list(difflib.unified_diff(atual.splitlines(), novo.splitlines(), fromfile=str(caminho), tofile=str(caminho) + " (novo)", lineterm=""))
    if not d:
        return "(sem mudanças)"
    corpo = "\n".join(d[:60])
    if len(d) > 60:
        corpo += f"\n… (+{len(d)-60} linhas de diff)"
    return corpo


SEGREDO = re.compile(r"(gsk_[A-Za-z0-9]{10,}|sk-[A-Za-z0-9]{10,}|Bearer\s+[A-Za-z0-9._-]{15,}|\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{16}\b)")


def mem_ler():
    with DADOS:
        return MEM.read_text(encoding="utf-8", errors="replace").strip() if MEM.is_file() else ""


def mem_salvar(fato):
    fato = " ".join((fato or "").split())
    if not fato:
        return "Fato vazio."
    if SEGREDO.search(fato):
        return "Recusado: parece conter segredo."
    with DADOS:
        atual = mem_ler()
        if fato.lower() in atual.lower():
            return "Já estava na memória."
        escrita_atomica(MEM, (atual + "\n" if atual else "") + f"- {fato}\n", modo=0o600)
    return "Salvo."


def mem_esquecer(trecho):
    with DADOS:
        linhas = mem_ler().splitlines()
        ficam = [l for l in linhas if trecho.lower() not in l.lower()]
        if len(ficam) == len(linhas):
            return "Nada encontrado."
        escrita_atomica(MEM, "\n".join(ficam) + ("\n" if ficam else ""), modo=0o600)
    return f"Removidas {len(linhas)-len(ficam)} linha(s)."


def ag_carregar():
    with DADOS:
        try:
            d = json.loads(EQUIPE.read_text(encoding="utf-8")) if EQUIPE.is_file() else {}
            return d if isinstance(d, dict) else {}
        except (json.JSONDecodeError, OSError):
            return {}


def ag_salvar(d):
    with DADOS:
        escrita_atomica(EQUIPE, json.dumps(d, ensure_ascii=False, indent=2), modo=0o600)


def estado_set(nome, **kw):
    with DADOS:
        ESTADO.setdefault(nome, {}).update(kw)


def equipe_texto():
    d = ag_carregar()
    if not d:
        return "(ninguém ainda)"
    return "\n".join(f"- {n}: {a['funcao']} [ferramentas: {', '.join(a['ferramentas'])}]" for n, a in d.items())


def agente_criar(nome, funcao, ferramentas=None, modelo="", chave_env=""):
    nome = (nome or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,29}", nome) or nome.replace("_", "-") in ("big-boss", "bigboss"):
        return "Nome inválido."
    if not (funcao or "").strip():
        return "Descreva a função."
    extras = list(ferramentas or [])
    ruins = [f for f in extras if f not in G_BASE + G_ESCRITA]
    if ruins:
        return f"Ferramentas inválidas: {ruins}."
    lista = G_BASE + [f for f in extras if f not in G_BASE]
    if chave_env and not re.fullmatch(r"[A-Z0-9_]{3,40}", chave_env):
        return "chave_env inválida."
    with DADOS:
        if nome in ag_carregar():
            return f"Já existe {nome}."
    if not ask(f"Contratar '{nome}'?"):
        return "Usuário recusou."
    with DADOS:
        d = ag_carregar()
        if nome in d:
            return f"Já existe {nome}."
        d[nome] = {"funcao": funcao.strip(), "ferramentas": lista, "modelo": modelo or "", "chave_env": chave_env or "", "tarefas": 0, "tokens": 0, "criado_em": time.strftime("%Y-%m-%d %H:%M")}
        ag_salvar(d)
    return f"Agente '{nome}' contratado."


def agente_demitir(nome):
    nome = (nome or "").strip().lower()
    with DADOS:
        if nome not in ag_carregar():
            return f"Não existe {nome}."
        if ESTADO.get(nome, {}).get("status") == "trabalhando":
            return f"'{nome}' trabalhando; espere."
    if not ask(f"Demitir '{nome}'?"):
        return "Usuário recusou."
    with DADOS:
        d = ag_carregar()
        d.pop(nome, None)
        ag_salvar(d)
        ESTADO.pop(nome, None)
    return f"Agente '{nome}' demitido."


def agente_delegar(nome, tarefa):
    nome = (nome or "").strip().lower()
    ag = ag_carregar().get(nome)
    if not ag:
        return f"Agente '{nome}' não existe.\n{equipe_texto()}"
    with DADOS:
        if ESTADO.get(nome, {}).get("status") == "trabalhando":
            return f"'{nome}' ocupado."
        ESTADO[nome] = {"status": "trabalhando", "passo": 0, "max": MAX_STEPS_SUB, "acao": "começando", "tarefa": (tarefa or "")[:50]}
    key = KEY
    if ag.get("chave_env"):
        key = os.environ.get(ag["chave_env"], "")
        if not key:
            estado_set(nome, status="erro", acao="")
            return f"Variável {ag['chave_env']} não definida."
    modelo = ag.get("modelo") or os.environ.get("GROQ_MODEL_AGENTES") or MODEL
    system = f"Você é '{nome}', agente do {BIG}. Função: {ag['funcao']}\nDiretório: {os.getcwd()}\nFaça só a tarefa; responda em português curto; cite URLs."
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": tarefa}]
    say(cor(f"▶ {BIG} → {nome}: {(tarefa or '')[:70]}", 34))
    ok = cancelado = False
    ok = True
    try:
        texto, esgotou = loop(msgs, ag["ferramentas"], modelo, key, MAX_STEPS_SUB, nome)
        res = texto + ("\n(limite de passos)" if esgotou else "")
    except Cancelado:
        ok, cancelado, res = False, True, "(cancelada)"
    except Exception as e:
        ok, res = False, f"Erro no agente {nome}: {e}"
    with DADOS:
        ESTADO[nome] = {"status": "livre" if ok or cancelado else "erro", "passo": 0, "max": MAX_STEPS_SUB, "acao": "", "tarefa": ""}
        d = ag_carregar()
        if nome in d:
            d[nome]["tarefas"] = d[nome].get("tarefas", 0) + 1
            ag_salvar(d)
    say(cor(f"◀ {nome} terminou", 34))
    return cut(res)


def agente_delegar_varios(tarefas):
    if not isinstance(tarefas, list) or not tarefas:
        return "Lista de tarefas inválida."
    grupos = {}
    for i, t in enumerate(tarefas):
        if isinstance(t, dict):
            grupos.setdefault((t.get("agente") or "").strip().lower(), []).append((i, t.get("tarefa", "")))
    resultados = {}

    def lote(nome, itens):
        for i, tarefa in itens:
            resultados[i] = agente_delegar(nome, tarefa)

    ex = ThreadPoolExecutor(max_workers=max(1, PARALELO))
    try:
        futs = [ex.submit(lote, n, its) for n, its in grupos.items()]
        for f in futs:
            f.result()
    except BaseException:
        CANCEL.set()
        ex.shutdown(wait=False, cancel_futures=True)
        raise
    ex.shutdown()
    return cut("\n\n".join(f"### {tarefas[i].get('agente')}\n{resultados.get(i,'(sem resultado)')}" for i in range(len(tarefas)) if isinstance(tarefas[i], dict)))


def painel():
    d = ag_carregar()
    out = [cor(f"┌ {BIG} · {MODEL} · {fmt_tk(TOKENS['total'])} tokens", 1)]
    for n, a in d.items():
        st = ESTADO.get(n, {})
        out.append(f"│ {n}: {st.get('status','livre')} · {a.get('tarefas',0)} tarefas · {fmt_tk(a.get('tokens',0))} tk")
    out.append("└")
    return "\n".join(out)


def barra_status():
    say(cor(f"━━ {BIG} · {MODEL} · {len(ag_carregar())} agente(s) · {fmt_tk(TOKENS['total'])} tokens ━━", 90))


def contar(tk, agente):
    with DADOS:
        TOKENS["total"] += tk
        if agente != BIG and tk:
            d = ag_carregar()
            if agente in d:
                d[agente]["tokens"] = d[agente].get("tokens", 0) + tk
                ag_salvar(d)


