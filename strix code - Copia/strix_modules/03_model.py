def _retry_after(e):
    try:
        return min(90.0, max(0.5, float(e.headers.get("retry-after"))))
    except (TypeError, ValueError):
        pass
    m = re.search(r"([\d.]+)s", e.headers.get("x-ratelimit-reset-tokens") or "")
    return min(90.0, float(m.group(1)) + 0.5) if m else 10.0


def _extrai_json(s, ini):
    depth = 0
    aspas = esc = False
    fim = None
    for i in range(ini, len(s)):
        c = s[i]
        if aspas:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                aspas = False
        elif c == '"':
            aspas = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                fim = i + 1
                break
    if fim is None:
        return None
    try:
        return json.loads(s[ini:fim]), fim
    except json.JSONDecodeError:
        return None


def recuperar_tool_calls(falha, nomes):
    if not isinstance(falha, str) or not falha:
        return None
    def nome_valido(nome):
        if nome in nomes:
            return nome
        if nome == "lista_dir" and "listar_dir" in nomes:
            return "listar_dir"
        return None
    try:
        obj = json.loads(falha)
        nome = nome_valido(obj.get("name")) if isinstance(obj, dict) else None
        if nome and isinstance(obj.get("arguments"), dict):
            return {"role": "assistant", "content": None, "tool_calls": [{
                "id": "rec_" + uuid.uuid4().hex[:10], "type": "function",
                "function": {"name": nome, "arguments": json.dumps(obj["arguments"], ensure_ascii=False)}
            }]}
    except (ValueError, TypeError):
        pass
    calls, pos = [], 0
    marcador = "<" + "function="
    while True:
        i = falha.find(marcador, pos)
        if i < 0:
            break
        m = re.match(r"([A-Za-z0-9_-]+)>?", falha[i+len(marcador):])
        if not m:
            pos = i + 1
            continue
        nome = nome_valido(m.group(1))
        resto = falha[i+len(marcador)+m.end():]
        b = resto.find("{")
        achado = _extrai_json(resto, b) if 0 <= b <= 40 else None
        pos = i + len(marcador) + m.end() + (achado[1] if achado else 1)
        if not achado or nome not in nomes or not isinstance(achado[0], dict):
            continue
        calls.append({"id": "rec_" + uuid.uuid4().hex[:10], "type": "function", "function": {"name": nome, "arguments": json.dumps(achado[0], ensure_ascii=False)}})
    return {"role": "assistant", "content": None, "tool_calls": calls} if calls else None


def chat(messages, tools, model, key, agente=BIG):
    temp = 0.2
    for tentativa in range(6):
        if CANCEL.is_set():
            raise Cancelado()
        payload = {"model": model, "messages": messages, "temperature": temp}
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        req = urllib.request.Request(API_URL, json.dumps(payload).encode(), {"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": f"bigboss/{VERSAO}"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                j = json.load(r)
            return j["choices"][0]["message"], (j.get("usage") or {}).get("total_tokens", 0)
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors="replace")
            if e.code == 429 and tentativa < 5:
                espera_cancelavel(_retry_after(e) + random.uniform(0, 1))
                continue
            if e.code in (500, 502, 503, 504) and tentativa < 5:
                espera_cancelavel(min(30, 2 ** tentativa))
                continue
            if e.code == 400:
                try:
                    err = (json.loads(txt) or {}).get("error", {}) or {}
                except json.JSONDecodeError:
                    err = {}
                fg = err.get("failed_generation")
                rec = recuperar_tool_calls(fg, [t["function"]["name"] for t in tools]) if fg else None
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
            if tentativa < 5:
                espera_cancelavel(min(20, 2 ** tentativa))
                continue
            raise RuntimeError(f"Falha de rede: {e}")
        except (ValueError, KeyError, IndexError):
            if tentativa < 2:
                continue
            raise RuntimeError("Resposta inesperada.")
    raise RuntimeError("Falhou após tentativas.")


def _tamanho(msgs):
    t = 0
    for m in msgs:
        t += len(m.get("content") or "")
        for c in m.get("tool_calls") or []:
            t += len((c.get("function") or {}).get("arguments") or "") + 40
    return t


def podar(messages):
    if _tamanho(messages) <= LIMITE_CTX:
        return
    unidades, atual = [], []
    for m in messages:
        if m["role"] == "system":
            unidades.append([m]); continue
        if m["role"] == "user" and atual:
            unidades.append(atual); atual = []
        atual.append(m)
    if atual:
        unidades.append(atual)
    tamanho = sum(_tamanho(u) for u in unidades)
    while len(unidades) > 3 and tamanho > LIMITE_CTX:
        tamanho -= _tamanho(unidades.pop(1))
    msgs = [m for u in unidades for m in u]
    if _tamanho(msgs) > LIMITE_CTX:
        idx = [i for i, m in enumerate(msgs) if m["role"] == "tool"]
        for i in idx[:-3]:
            c = msgs[i].get("content") or ""
            if len(c) > 400:
                msgs[i]["content"] = c[:400] + "\n…[resumida]"
    messages[:] = msgs


def reparar(messages):
    respondidos = {m.get("tool_call_id") for m in messages if m["role"] == "tool"}
    for m in list(messages):
        if m["role"] == "assistant":
            for c in m.get("tool_calls") or []:
                if c["id"] not in respondidos:
                    messages.append({"role": "tool", "tool_call_id": c["id"], "content": "(interrompido)"})
                    respondidos.add(c["id"])


def loop(messages, nomes_tools, model, key, max_steps, agente):
    anterior = getattr(TL, "agente", BIG)
    TL.agente = agente
    tools = [TOOLS[n] for n in nomes_tools if n in TOOLS]
    sub = agente != BIG
    ultimo = ""
    try:
        effort = EFFORT_CFG["mode"]
        limit = {"baixo": 8, "medio": 16, "alto": 25, "extra_alto": 60}.get(effort, max_steps)
        if sub:
            limit = min(limit, max_steps)
        import itertools
        steps = itertools.count(1) if effort == "persistente" and not sub else range(1, limit + 1)
        for passo in steps:
            if CANCEL.is_set():
                raise Cancelado()
            podar(messages)
            if sub:
                estado_set(agente, passo=passo, acao="pensando")
            else:
                say(cor("…pensando", 90))
            m, tk = chat(messages, tools, model, key, agente)
            contar(tk, agente)
            limpo = {k: v for k, v in m.items() if k in ("role", "content", "tool_calls") and v is not None}
            if limpo.get("content") or limpo.get("tool_calls"):
                messages.append(limpo)
            if m.get("content"):
                ultimo = m["content"]
                if not sub:
                    say("\n" + ultimo + "\n")
            calls = m.get("tool_calls")
            if not calls and effort == "persistente" and not sub and ultimo:
                say("(Revisando a qualidade do resultado...)")
                review_messages = messages + [{"role": "user", "content":
                    "Revise o resultado candidato em relação ao pedido original. Verifique correção, "
                    "qualidade e evidências de testes disponíveis. Para alterações de código, "
                    "solicite nova rodada se faltarem testes viáveis ou explicação concreta de impedimento. "
                    "Responda somente JSON com "
                    "complete (booleano) e feedback (texto). Se houver problemas, complete=false."}]
                review, used = chat(review_messages, [], model, key, agente)
                contar(used, agente)
                try:
                    raw_review = (review.get("content") or "").strip()
                    verdict = json.loads(raw_review[raw_review.index("{"):raw_review.rindex("}") + 1])
                    if not isinstance(verdict, dict):
                        verdict = {}
                except (ValueError, TypeError):
                    verdict = {}
                if verdict.get("complete") is not True:
                    feedback = verdict.get("feedback") or "A revisão não confirmou a qualidade. Confira o resultado e valide novamente."
                    say("(Revisão solicitou nova rodada.)")
                    messages.append({"role": "user", "content": "Revisão de qualidade: " + str(feedback)})
                    continue
            if not calls:
                return ultimo or "(sem resposta)", False
            for c in calls:
                if CANCEL.is_set():
                    raise Cancelado()
                fn = c["function"]["name"]
                try:
                    args = json.loads(c["function"]["arguments"] or "{}")
                except json.JSONDecodeError:
                    args = {}
                if not isinstance(args, dict):
                    args = {}
                if fn == "editar_arquivo" and (not isinstance(args.get("antigo"), str) or not args["antigo"]):
                    messages.append({"role": "tool", "tool_call_id": c["id"],
                                     "content": "Erro: antigo deve conter um trecho existente e único. Leia o arquivo antes de editar."})
                    continue
                if fn not in nomes_tools:
                    res = "Ferramenta não permitida."
                else:
                    if sub:
                        estado_set(agente, acao=fn)
                        say(cor(f"  [{agente}] {passo}/{max_steps} → {fn}", 33))
                    else:
                        say(cor(f"→ {fn} {json.dumps(args, ensure_ascii=False)[:100]}", 90))
                    res = run_tool(fn, args)
                messages.append({"role": "tool", "tool_call_id": c["id"], "content": res})
        return ultimo, True
    finally:
        TL.agente = anterior
        if sub:
            scratch_path(agente).unlink(missing_ok=True)


def system_prompt():
    m = mem_ler()
    return prompt_base() + "\n\nEquipe:\n" + equipe_texto() + "\n\nMemória do usuário:\n" + (m or "(vazia)")


def turn(messages):
    CANCEL.clear()
    try:
        _, esgotou = loop(messages, BIG_TOOLS, MODEL, KEY, MAX_STEPS, BIG)
        if esgotou:
            say("(limite de passos)")
    finally:
        reparar(messages)
        scratch_path(BIG).unlink(missing_ok=True)
        barra_status()


CMDS = ["/agentes","/contratar","/demitir","/memoria","/esquecer","/modelos","/modelo","/limpar","/sair","/ajuda","/auto","/cwd","/tokens","/salvar","/web","/chaves","/desfazer","/backups","/projeto","/orcamento"]


def setup_readline():
    if not readline:
        return
    MEM_DIR.mkdir(parents=True, exist_ok=True)
    try:
        readline.read_history_file(str(HIST))
    except OSError:
        pass
    readline.set_history_length(500)

    def completar(txt, state):
        op = [c for c in CMDS if c.startswith(txt)]
        return op[state] if state < len(op) else None

    readline.set_completer(completar)
    readline.parse_and_bind("tab: complete")
    atexit.register(lambda: (lambda: None)() or _save_hist())


def _save_hist():
    try:
        readline.write_history_file(str(HIST))
    except Exception:
        pass


def ajuda():
    return "Comandos: /agentes /contratar /demitir /memoria /esquecer /modelos /modelo /auto /cwd /tokens /chaves /salvar /limpar /web /ajuda /sair\nPlus: /desfazer /backups /projeto /orcamento"


# ============================ WEB ============================
KLOCK = threading.Lock()
KIDX = {"i": 0}
KEYS = []
WLOCK = threading.RLock()
SEQ = {"n": 0}
EVENTS = []
APPROVALS = {}
MESSAGES = []
RUNNING = {"on": False, "job": ""}
SESS = MEM_DIR / "web-sessao.json"
TLCTX = threading.local()
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def init_keys():
    found = []
    if KEY:
        found.append(KEY)
    for name, v in sorted(os.environ.items()):
        if re.fullmatch(r"GROQ_API_KEY_?[0-9]+", name) and v and v not in found:
            found.append(v)
    KEYS[:] = [{"key": k, "cool": 0.0, "uses": 0, "n429": 0} for k in found]


def pick_key(prefer=None):
    with KLOCK:
        if not KEYS:
            return prefer or KEY
        now = time.time()
        if prefer and prefer != KEY:
            for e in KEYS:
                if e["key"] == prefer and e["cool"] <= now:
                    e["uses"] += 1
                    return e["key"]
        avail = [e for e in KEYS if e["cool"] <= now]
        if avail:
            e = avail[KIDX["i"] % len(avail)]
            KIDX["i"] += 1
            e["uses"] += 1
            return e["key"]
        e = min(KEYS, key=lambda x: x["cool"])
        e["uses"] += 1
        return e["key"]


def cool_key(key, seg):
    with KLOCK:
        for e in KEYS:
            if e["key"] == key:
                e["cool"] = time.time() + seg
                e["n429"] += 1


def key_label(key):
    with KLOCK:
        for i, e in enumerate(KEYS):
            if e["key"] == key:
                return f"#{i+1}"
    return "#?"


def key_free_other(key):
    with KLOCK:
        now = time.time()
        return any(e["key"] != key and e["cool"] <= now for e in KEYS)


def key_status():
    with KLOCK:
        now = time.time()
        return [{"id": i+1, "uses": e["uses"], "n429": e["n429"], "cool": max(0.0, round(e["cool"]-now, 1))} for i, e in enumerate(KEYS)]


def wait(seg):
    end = time.monotonic() + seg
    while time.monotonic() < end:
        if CANCEL.is_set():
            raise Cancelado()
        time.sleep(min(0.4, max(0.05, end - time.monotonic())))


def emit(kind, **data):
    with WLOCK:
        SEQ["n"] += 1
        EVENTS.append({"i": SEQ["n"], "t": time.time(), "kind": kind, **data})
        if len(EVENTS) > 5000:
            del EVENTS[:2000]


def ctx_push(line):
    lines = getattr(TLCTX, "lines", None)
    if lines is None:
        lines = TLCTX.lines = []
    lines.append(line)
    if len(lines) > 18:
        del lines[:len(lines)-18]


