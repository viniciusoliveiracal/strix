def install_web_hooks():
    g = globals()
    g["_orig_say"], g["_orig_run_tool"], g["_orig_chat"], g["_orig_ask"] = say, run_tool, chat, ask

    def w_say(*a):
        txt = ANSI.sub("", " ".join(str(x) for x in a))
        for line in txt.splitlines():
            line = line.rstrip()
            if not line:
                continue
            ctx_push(line)
            if line.startswith("▶"):
                emit("agent_start", text=line)
            elif line.startswith("◀"):
                emit("agent_end", text=line)
            elif line.startswith("🧠"):
                emit("memory", text=line[1:].strip())
            elif line.startswith("$ "):
                emit("command", text=line[2:])
            elif line.startswith("("):
                emit("note", text=line)

    def w_run_tool(name, a):
        ag = getattr(TL, "agente", BIG)
        tid = uuid.uuid4().hex[:8]
        emit("tool_start", tid=tid, name=name, args=a, agent=ag)
        try:
            res = g["_orig_run_tool"](name, a)
        except Exception as e:
            emit("tool_end", tid=tid, name=name, agent=ag, ok=False, result=f"{type(e).__name__}: {e}")
            raise
        ok = not str(res).startswith(("Erro", "Usuário recusou", "Recusado"))
        emit("tool_end", tid=tid, name=name, agent=ag, ok=ok, result=str(res)[:3500])
        return res

    def w_chat(messages, tools, model, key, agente=BIG):
        agente = agente or BIG
        emit("thinking", agent=agente)
        temp = 0.2
        nomes = [t["function"]["name"] for t in tools]
        for tentativa in range(8):
            if CANCEL.is_set():
                raise Cancelado()
            k = pick_key(key)
            payload = {"model": model, "messages": messages, "temperature": temp}
            if tools:
                payload["tools"] = tools
                payload["tool_choice"] = "auto"
            req = urllib.request.Request(API_URL, json.dumps(payload).encode(), {"Authorization": f"Bearer {k}", "Content-Type": "application/json", "User-Agent": "bigboss-web/3.1"})
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    j = json.load(r)
                m = j["choices"][0]["message"]
                tk = (j.get("usage") or {}).get("total_tokens", 0)
                emit("tokens", n=tk, agent=agente, total=TOKENS.get("total", 0) + tk)
                return m, tk
            except urllib.error.HTTPError as e:
                txt = e.read().decode(errors="replace")
                if e.code == 429 and tentativa < 7:
                    seg = _retry_after(e)
                    cool_key(k, seg)
                    if key_free_other(k):
                        emit("note", text=f"chave {key_label(k)} cooldown {seg:.0f}s — trocando")
                        continue
                    wait(seg + 0.5)
                    continue
                if e.code in (500, 502, 503, 504) and tentativa < 7:
                    wait(min(30, 2 ** tentativa))
                    continue
                if e.code == 400:
                    try:
                        err = (json.loads(txt) or {}).get("error", {}) or {}
                    except json.JSONDecodeError:
                        err = {}
                    fg = err.get("failed_generation")
                    rec = recuperar_tool_calls(fg, nomes) if fg else None
                    if rec:
                        return rec, 0
                    if ("tool" in txt.lower() or fg) and tentativa < 2:
                        temp = 0.0
                        messages = messages + [{"role": "user", "content":
                            "A chamada anterior tinha JSON inválido. Use argumentos JSON completos e curtos. "
                            "Divida alterações grandes em pequenos trechos únicos; nunca use antigo vazio."}]
                        continue
                raise RuntimeError(f"HTTP {e.code}: {txt[:300]}")
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if tentativa < 7:
                    wait(min(20, 2 ** tentativa))
                    continue
                raise RuntimeError(f"Falha de rede: {e}")
            except (ValueError, KeyError, IndexError):
                if tentativa < 2:
                    continue
                raise RuntimeError("Resposta inesperada.")
        raise RuntimeError("Falhou após tentativas.")

    def w_ask(msg, forcar=False):
        if AUTO and not forcar:
            emit("note", text=f"auto-aprovado: {msg}")
            return True
        aid = uuid.uuid4().hex[:10]
        ev = threading.Event()
        ag = getattr(TL, "agente", BIG)
        ctx = list(getattr(TLCTX, "lines", []))
        with WLOCK:
            APPROVALS[aid] = {"id": aid, "msg": msg, "agent": ag, "ctx": ctx, "danger": bool(forcar), "ok": False, "done": False, "ev": ev}
        emit("approval", id=aid, msg=msg, agent=ag, ctx=ctx, danger=bool(forcar))
        while not ev.wait(0.25):
            if CANCEL.is_set():
                resolve(aid, False)
                return False
        with WLOCK:
            return APPROVALS[aid]["ok"]

    g["say"], g["run_tool"], g["chat"], g["ask"] = w_say, w_run_tool, w_chat, w_ask


def resolve(aid, ok):
    with WLOCK:
        a = APPROVALS.get(aid)
        if not a or a["done"]:
            return False
        a["ok"], a["done"] = bool(ok), True
    a["ev"].set()
    emit("approval_done", id=aid, ok=bool(ok))
    return True


def cancel_web():
    CANCEL.set()
    with WLOCK:
        ids = [a["id"] for a in APPROVALS.values() if not a["done"]]
    for i in ids:
        resolve(i, False)
    emit("note", text="cancelamento solicitado…")


def save_sess():
    try:
        SESS.parent.mkdir(parents=True, exist_ok=True)
        SESS.write_text(json.dumps(MESSAGES, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def load_sess():
    try:
        if SESS.is_file():
            d = json.loads(SESS.read_text(encoding="utf-8"))
            if isinstance(d, list):
                MESSAGES.extend(d)
    except (OSError, json.JSONDecodeError):
        pass


def team_list():
    out = []
    for n, a in ag_carregar().items():
        st = ESTADO.get(n, {})
        out.append({"nome": n, "funcao": a.get("funcao", ""), "ferramentas": a.get("ferramentas", []), "modelo": a.get("modelo", ""), "tarefas": a.get("tarefas", 0), "tokens": a.get("tokens", 0), "status": st.get("status", "livre"), "passo": st.get("passo", 0), "max": st.get("max", MAX_STEPS_SUB), "acao": st.get("acao", "")})
    return out


def mem_list():
    return [l[2:] if l.startswith("- ") else l for l in mem_ler().splitlines() if l.strip()]


def web_state():
    return {"brand": BIG, "model": MODEL, "auto": AUTO, "paralelo": PARALELO, "ctx": LIMITE_CTX, "maxout": MAX_OUT, "cmdtimeout": CMD_TIMEOUT, "tokens": TOKENS.get("total", 0), "running": RUNNING["on"], "team": team_list(), "memory": mem_list(), "history": MESSAGES, "cwd": os.getcwd(), "key": bool(KEY), "keys": key_status()}


def fetch_models():
    try:
        req = urllib.request.Request("https://api.groq.com/openai/v1/models", headers={"Authorization": f"Bearer {pick_key()}"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return sorted(m["id"] for m in json.load(r)["data"])
    except Exception:
        return []


def apply_settings(b):
    global MODEL, AUTO, PARALELO, LIMITE_CTX, MAX_OUT, CMD_TIMEOUT
    if b.get("model"):
        MODEL = str(b["model"])
    if "auto" in b:
        AUTO = bool(b["auto"])
    for k, attr in (("paralelo", "PARALELO"), ("ctx", "LIMITE_CTX"), ("maxout", "MAX_OUT"), ("cmdtimeout", "CMD_TIMEOUT")):
        if k in b:
            try:
                globals()[attr] = max(1, int(b[k]))
            except (TypeError, ValueError):
                pass
    emit("note", text=f"ajustes: modelo={MODEL} auto={AUTO}")


def web_files(path, q):
    p = Path(path).expanduser()
    if not p.is_absolute():
        p = Path(os.getcwd()) / p
    if not p.is_dir():
        return {"path": str(p), "parent": str(p.parent), "items": [], "error": "não é diretório"}
    items = []
    try:
        for x in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
            if q and q.lower() not in x.name.lower():
                continue
            try:
                size = x.stat().st_size if x.is_file() else 0
            except OSError:
                size = 0
            items.append({"name": x.name, "dir": x.is_dir(), "size": size, "path": str(x)})
            if len(items) >= 300:
                break
    except OSError as e:
        return {"path": str(p), "parent": str(p.parent), "items": [], "error": str(e)}
    return {"path": str(p), "parent": str(p.parent), "items": items}


def web_readfile(path):
    try:
        t = Path(path).expanduser().read_text(encoding="utf-8", errors="replace")
        return {"path": str(path), "content": t[:20000], "truncated": len(t) > 20000}
    except OSError as e:
        return {"path": str(path), "content": "", "error": str(e)}


HELP_WEB = "Comandos: /ajuda /agentes /memoria /esquecer /modelos /modelo /auto /cwd /tokens /chaves /salvar /limpar"


def handle_command(text):
    parts = text.split(maxsplit=1)
    cmd = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""
    busy = RUNNING["on"]
    if cmd == "/ajuda":
        return HELP_WEB
    if cmd == "/agentes":
        return painel_texto_simples()
    if cmd == "/memoria":
        return mem_ler() or "(vazia)"
    if cmd == "/esquecer":
        return mem_esquecer(arg) if arg else "Uso: /esquecer <trecho>"
    if cmd == "/tokens":
        return "\n".join([f"Sessão: {TOKENS.get('total',0)} tokens"] + [f"  {a['nome']}: {a['tokens']} tk" for a in team_list()])
    if cmd == "/chaves":
        ks = key_status()
        return "\n".join(f"#{k['id']}: {k['uses']} usos, {k['n429']}×429, cool {k['cool']}s" for k in ks) or "(nenhuma)"
    if cmd == "/modelos":
        ms = fetch_models()
        return "\n".join(ms) if ms else "(não listou; verifique chaves)"
    if cmd == "/modelo":
        if busy:
            return "aguarde terminar"
        if not arg:
            return f"Modelo: {MODEL}"
        globals()["MODEL"] = arg
        return f"Modelo: {arg}"
    if cmd == "/auto":
        if busy:
            return "aguarde terminar"
        globals()["AUTO"] = not AUTO
        return f"auto: {AUTO}"
    if cmd == "/cwd":
        if busy:
            return "aguarde terminar"
        if not arg:
            return os.getcwd()
        try:
            os.chdir(Path(arg).expanduser())
            return f"Dir: {os.getcwd()}"
        except OSError as e:
            return f"Erro: {e}"
    if cmd == "/salvar":
        p = MEM_DIR / f"conversa-{time.strftime('%Y%m%d-%H%M%S')}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("\n\n".join(f"## {m['role']}\n{m.get('content') or '(ferramenta)'}" for m in MESSAGES if m["role"] != "system"), encoding="utf-8")
        return f"Salvo em {p}"
    if cmd == "/limpar":
        if busy:
            return "aguarde terminar"
        MESSAGES[:] = [{"role": "system", "content": system_prompt()}]
        try:
            SESS.unlink(missing_ok=True)
        except OSError:
            pass
        emit("cleared")
        return None
    return f"Desconhecido: {cmd}\n/ajuda"


def run_command(text):
    try:
        res = handle_command(text)
    except Exception as e:
        res = f"Erro: {e}"
    if res is not None:
        emit("boss", text=res)
    emit("refresh")


def start_job(kind, payload):
    with WLOCK:
        if RUNNING["on"]:
            return False
        RUNNING["on"], RUNNING["job"] = True, kind
    CANCEL.clear()
    threading.Thread(target=run_job, args=(kind, payload), daemon=True).start()
    return True


def run_job(kind, payload):
    try:
        if kind == "chat":
            text = (payload.get("text") or "").strip()
            if not text:
                return
            if not MESSAGES:
                MESSAGES.append({"role": "system", "content": system_prompt()})
            MESSAGES[0]["content"] = system_prompt()
            MESSAGES.append({"role": "user", "content": text})
            emit("user", text=text)
            texto, esgotou = loop(MESSAGES, BIG_TOOLS, MODEL, KEY, MAX_STEPS, BIG)
            emit("boss", text=texto or "(sem resposta)")
            if esgotou:
                emit("note", text="(limite de passos)")
        elif kind == "delegate":
            emit("user", text=f"delegar → {payload.get('agente')}: {payload.get('tarefa')}")
            emit("boss", text=agente_delegar(payload.get("agente", ""), payload.get("tarefa", "")))
        elif kind == "team_create":
            emit("boss", text=agente_criar(payload.get("nome"), payload.get("funcao"), payload.get("ferramentas"), payload.get("modelo", ""), payload.get("chave_env", "")))
        elif kind == "team_delete":
            emit("boss", text=agente_demitir(payload.get("nome")))
        save_sess()
    except Exception as e:
        if type(e).__name__ in ("Cancelado", "KeyboardInterrupt"):
            emit("note", text="(interrompido)")
        else:
            emit("error", text=f"{type(e).__name__}: {e}")
    finally:
        try:
            reparar(MESSAGES)
        except Exception:
            pass
        try:
            scratch_path(BIG).unlink(missing_ok=True)
        except Exception:
            pass
        with WLOCK:
            RUNNING["on"], RUNNING["job"] = False, ""
        emit("done", tokens=TOKENS.get("total", 0))


