def install_plus(G):
    # patch_ratelimit_ui: config persistente de rate limit
    _rlpath = G.get("MEM_DIR", Path.home() / ".strix-code") / "ratelimit.json"
    _rl = {"enabled": True, "calls_min": 9, "turn_tokens": 7000}
    try:
        if _rlpath.is_file():
            _rl.update(json.loads(_rlpath.read_text(encoding="utf-8")))
    except Exception:
        pass
    _rl["enabled"] = bool(_rl.get("enabled", True))
    _rl["calls_min"] = max(1, int(_rl.get("calls_min", 9)))
    _rl["turn_tokens"] = max(500, int(_rl.get("turn_tokens", 7000)))
    G["RL_CFG"] = _rl
    def _rl_save():
        try:
            _rlpath.parent.mkdir(parents=True, exist_ok=True)
            _rlpath.write_text(json.dumps(G["RL_CFG"]), encoding="utf-8")
        except Exception:
            pass
    G["_rl_save"] = _rl_save
    # patch_fix: preambulo defensivo — garante nomes p/ install_plus nao abortar
    try:
        ThreadPoolExecutor
    except NameError:
        from concurrent.futures import ThreadPoolExecutor
    POOLS = {"groq": [], "openai": [], "anthropic": []}
    G.setdefault("PROVIDER", "groq")
    G.setdefault("PROVIDER", "groq")
    def fetch_models_prov(prov=None):
        return []
    def _mget(url, headers=None):
        h = {"User-Agent": G.get("UA", "bigboss")}
        if headers:
            h.update(headers)
        return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=20).read().decode(errors="replace")
    import shutil as _sh
    from pathlib import Path as _P
    BK = _P.home() / ".strix-code" / "backups"
    BK.mkdir(parents=True, exist_ok=True)
    SECRET = re.compile(r"(gsk_[A-Za-z0-9]{8,}|sk-[A-Za-z0-9]{8,}|Bearer\s+[A-Za-z0-9._-]{12,}|\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{16}\b)")

    def red(s):
        return SECRET.sub("[REDACTED]", s)

    UNDO = []
    PL = threading.Lock()
    PACE = {"t": 0.0}
    LIVE = {"proc": None}

    def desfazer():
        if not UNDO:
            return "Nada para desfazer nesta sessão."
        protected = G.get("_strix_protected")
        if protected and protected(UNDO[-1][0]):
            return "Erro: restauração bloqueada para o código do Strix."
        path, bk = UNDO.pop()
        try:
            _sh.copy2(bk, path)
            return f"Restaurado {path}"
        except OSError as e:
            return f"Erro: {e}"

    def kill_proc(p):
        if p is None:
            return
        try:
            if os.name == "posix":
                os.killpg(os.getpgid(p.pid), signal.SIGKILL)
            else:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass

    base_run = G["run_tool"]

    def run_backup(name, a):
        backup = None
        if name in ("escrever_arquivo", "editar_arquivo"):
            p = _P(a.get("caminho", ""))
            try:
                if p.is_file():
                    dst = BK / (p.name + "." + uuid.uuid4().hex + ".bak")
                    _sh.copy2(p, dst)
                    backup = (str(p.resolve()), str(dst))
            except OSError:
                pass
        res = base_run(name, a)
        if backup:
            if isinstance(res, str) and res.startswith("OK"):
                UNDO.append(backup)
                if len(UNDO) > 50:
                    UNDO.pop(0)
            else:
                try:
                    _P(backup[1]).unlink(missing_ok=True)
                except OSError:
                    pass
        return red(res) if isinstance(res, str) else res

    def run_tool(name, a):
        if name == "desfazer":
            return red(str(desfazer()))
        return run_backup(name, a)

    G["run_tool"] = run_tool
    novo = G["T"]("desfazer", "Restaura o último arquivo escrito/editado do backup automático.")
    G["TOOLS"][novo["function"]["name"]] = novo
    G["BIG_TOOLS"] = G["BIG_TOOLS"] + ["desfazer"]

    def rodar(comando, timeout=None):
        timeout = max(1, min(int(timeout or G["CMD_TIMEOUT"]), 180))
        G["say"](G["cor"](f"$ {comando}", 36))
        if any(re.search(p, comando, re.I) for p in G["PERIGOS"]):
            if not G["ask"]("Comando DESTRUTIVO. Confirma?", forcar=True):
                return "Usuário recusou (perigoso)."
        if not G["ask"]("Rodar?"):
            return "Usuário recusou."
        kw = {"start_new_session": True} if os.name == "posix" else {}
        p = subprocess.Popen(comando, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, errors="replace", **kw)
        LIVE["proc"] = p
        t0 = time.monotonic()
        saida = ""
        try:
            while True:
                if G["CANCEL"].is_set():
                    kill_proc(p)
                    saida = p.communicate()[0] or ""
                    return G["cut"](f"(CANCELADO pelo usuário)\n{saida}")
                try:
                    saida, _ = p.communicate(timeout=0.4)
                    break
                except subprocess.TimeoutExpired:
                    if time.monotonic() - t0 > timeout:
                        kill_proc(p)
                        saida = p.communicate()[0] or ""
                        return G["cut"](f"(timeout {timeout}s — processo MORTO)\n{saida}")
        finally:
            LIVE["proc"] = None
        return G["cut"](f"exit={p.returncode} ({time.monotonic()-t0:.1f}s)\n{saida}")

    G["rodar"] = rodar

    base_cancel = G["cancel_web"]

    def cancel_web():
        base_cancel()
        kill_proc(LIVE["proc"])

    G["cancel_web"] = cancel_web

    base_start = G["start_job"]

    def start_job(kind, payload):
        if kind == "chat":
            text = (payload.get("text") or "").strip()
            if len(text) < 2 or not re.search(r"[A-Za-z0-9À-ÿ]", text):
                G["emit"]("note", text="entrada vazia/fragmento ignorada")
                return False
        return base_start(kind, payload)

    G["start_job"] = start_job

    base_sp = G["system_prompt"]

    def system_prompt():
        s = base_sp()
        for rd in ("README.md", "README.rst", "README.txt"):
            p = _P(rd)
            if p.is_file():
                s += "\n\nContexto (README trecho):\n" + p.read_text(encoding="utf-8", errors="replace")[:800]
                break
        return s

    G["system_prompt"] = system_prompt

    base_emit = G["emit"]

    def emit(kind, **d):
        for k, v in list(d.items()):
            if isinstance(v, str):
                d[k] = red(v)
            elif isinstance(v, list):
                d[k] = [red(x) if isinstance(x, str) else x for x in v]
            elif isinstance(v, dict):
                d[k] = {kk: red(vv) if isinstance(vv, str) else vv for kk, vv in v.items()}
        return base_emit(kind, **d)

    G["emit"] = emit

    base_pick = G["pick_key"]

    def pick_key(prefer=None):
        with PL:
            now = time.monotonic()
            w = max(0.0, PACE["t"] + 0.35 - now)
            PACE["t"] = now + w
        if w:
            time.sleep(w)
        return base_pick(prefer)

    G["pick_key"] = pick_key

    base_hc = G["handle_command"]

    def handle_command(text):
        c = text.split()[0].lower()
        if c == "/desfazer":
            return desfazer()
        if c == "/backups":
            fs = sorted(BK.glob("*.bak"))[-15:]
            return "\n".join(f.name for f in fs) or "(sem backups)"
        if c == "/projeto":
            sp = system_prompt()
            tag = "Contexto (README trecho):"
            return sp.split(tag)[-1].strip() if tag in sp else "(sem README)"
        if c == "/orcamento":
            tot = G["TOKENS"].get("total", 0)
            cap = int(os.environ.get("GROQ_ORCAMENTO", "200000"))
            return f"tokens {tot}/{cap} ({tot/cap*100:.0f}%)"
        if c == "/parar":
            cancel_web()
            return "tudo parado"
        return base_hc(text)

    G["handle_command"] = handle_command
    G["HELP_WEB"] = G["HELP_WEB"] + "\n/desfazer /backups /projeto /orcamento /parar"

    G["init_keys"]()
    base_chat = G["chat"]

    def chat_pool(messages, tools, model, key, agente=BIG):
        ultimo = None
        for _ in range(max(1, len(KEYS))):
            k = pick_key(key)
            try:
                return base_chat(messages, tools, model, k, agente)
            except RuntimeError as e:
                ultimo = e
                if "429" in str(e):
                    cool_key(k, 30)
                    continue
                raise
        raise ultimo or RuntimeError("sem chaves")

    G["chat"] = chat_pool

    EXTRA = _strix_asset("extra.html")
    base_search = G["pesquisar_web"]

    def pesquisar_web(q):
        r = base_search(q)
        if r and not r.startswith("Sem resultados"):
            return r
        out = []
        try:
            req = urllib.request.Request("https://www.bing.com/search?q=" + urllib.parse.quote(q),
                                         headers={"User-Agent": G["UA"]})
            pag = urllib.request.urlopen(req, timeout=20).read().decode(errors="replace")
            for m in re.finditer(r'<li class="b_algo".*?<h2><a href="([^"]+)"[^>]*>(.*?)</a></h2>(.*?)</li>', pag, re.S):
                url, titulo = m.group(1), G["texto_de_html"](m.group(2))
                snip = G["texto_de_html"](re.sub(r"<[^>]+>", " ", m.group(3)))[:200]
                out.append(f"{len(out)+1}. {titulo}\n   {url}\n   {snip}")
                if len(out) >= 6:
                    break
        except Exception:
            pass
        if out:
            return "\n".join(out)
        try:
            u = ("https://pt.wikipedia.org/w/api.php?action=query&list=search&srsearch="
                 + urllib.parse.quote(q) + "&srlimit=5&format=json")
            j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": G["UA"]}), timeout=20))
            for it in j["query"]["search"]:
                out.append(f"{len(out)+1}. {it['title']}\n   https://pt.wikipedia.org/wiki/"
                           + urllib.parse.quote(it["title"].replace(" ", "_")) + "\n   " + G["texto_de_html"](it.get("snippet", "")))
        except Exception:
            pass
        return "\n".join(out) or r

    G["pesquisar_web"] = pesquisar_web

    # ================= patch_midia: voz contida + google/youtube/twitch + ver video =================
    def _mget(url, headers=None):
        h = {"User-Agent": G["UA"]}
        if headers:
            h.update(headers)
        return safe_fetch(url, h)

    def _mtitle(h):
        return G["texto_de_html"](h)

    def pesquisar_google(q):
        out = []
        try:
            pag = _mget("https://www.google.com/search?q=" + urllib.parse.quote(q) + "&num=10&hl=pt-BR")
            for m in re.finditer(r'<a href="/url\?q=([^&"]+)[^"]*"[^>]*>(.*?)</a>', pag, re.S):
                url = urllib.parse.unquote(m.group(1))
                if url.startswith("http") and "google." not in url:
                    out.append(f"{len(out)+1}. {_mtitle(m.group(2))}\n   {url}")
                if len(out) >= 6:
                    break
            if not out:
                for m in re.finditer(r'<a href="(https?://[^"]+)"[^>]*><h3[^>]*>(.*?)</h3>', pag, re.S):
                    if "google." not in m.group(1):
                        out.append(f"{len(out)+1}. {_mtitle(m.group(2))}\n   {m.group(1)}")
                    if len(out) >= 6:
                        break
        except Exception:
            pass
        return "\n".join(out) or G["pesquisar_web"](q)

    def _yt_walk(o):
        if isinstance(o, dict):
            if "videoRenderer" in o:
                yield o["videoRenderer"]
            for v in o.values():
                yield from _yt_walk(v)
        elif isinstance(o, list):
            for v in o:
                yield from _yt_walk(v)

    def pesquisar_youtube(q):
        out = []
        try:
            pag = _mget("https://www.youtube.com/results?search_query=" + urllib.parse.quote(q) + "&hl=pt")
            m = re.search(r"var ytInitialData\s*=\s*({.*?});</script>", pag, re.S)
            if m:
                for vr in _yt_walk(json.loads(m.group(1))):
                    vid = vr.get("videoId", "")
                    tit = "".join(r.get("text", "") for r in vr.get("title", {}).get("runs", []))
                    dur = vr.get("lengthText", {}).get("simpleText", "")
                    can = "".join(r.get("text", "") for r in vr.get("ownerText", {}).get("runs", []))
                    views = vr.get("viewCountText", {}).get("simpleText", "")
                    out.append(f"{len(out)+1}. {tit} [{dur}] {views}\n   https://www.youtube.com/watch?v={vid}\n   canal: {can}")
                    if len(out) >= 6:
                        break
        except Exception:
            pass
        return "\n".join(out) or G["pesquisar_web"]("site:youtube.com " + q)

    def pesquisar_twitch(q):
        try:
            body = json.dumps({"query": 'query{searchUsers(userQuery:"%s",first:6){edges{node{login displayName description stream{title game{name} viewersCount}}}}}' % q.replace('"', '')}).encode()
            req = urllib.request.Request("https://gql.twitch.tv/gql", body, {"Client-ID": "kimne78kx3wcx7iorodig3dpw1dxjdg", "Content-Type": "application/json", "User-Agent": G["UA"]})
            j = json.load(urllib.request.urlopen(req, timeout=20))
            out = []
            for e in j["data"]["searchUsers"]["edges"]:
                n = e["node"]
                live = n.get("stream")
                tag = f"AO VIVO: {live['title']} ({live.get('game',{}).get('name','')}, {live.get('viewersCount',0)} viewers)" if live else "offline"
                out.append(f"{len(out)+1}. {n.get('displayName',n.get('login'))}\n   https://www.twitch.tv/{n.get('login')}\n   {tag}")
            if out:
                return "\n".join(out)
        except Exception:
            pass
        return G["pesquisar_web"]("site:twitch.tv " + q)

    def ver_video(url):
        try:
            vid = None
            m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([A-Za-z0-9_-]{11})", url)
            if m:
                vid = m.group(1)
            if vid:
                pag = _mget("https://www.youtube.com/watch?v=" + vid)
                pm = re.search(r"ytInitialPlayerResponse\s*=\s*({.*?});", pag, re.S)
                if pm:
                    pr = json.loads(pm.group(1))
                    vd = pr.get("videoDetails", {})
                    lines = [f"TÍTULO: {vd.get('title','')}", f"CANAL: {vd.get('author','')}",
                             f"DURAÇÃO: {int(vd.get('lengthSeconds','0'))//60}min",
                             f"DESCRIÇÃO: {vd.get('shortDescription','')[:1200]}"]
                    try:
                        tracks = pr["captions"]["playerCaptionsTracklistRenderer"]["captionTracks"]
                        base = tracks[0]["baseUrl"]
                        xml = _mget(base)
                        txt = " ".join(html.unescape(t) for t in re.findall(r"<text[^>]*>(.*?)</text>", xml, re.S))
                        lines.append("TRANSCRIÇÃO: " + txt[:5000])
                    except Exception:
                        lines.append("TRANSCRIÇÃO: (sem legenda disponível)")
                    return G["cut"]("\n".join(lines), 6000)
            pag = _mget(url)
            og = dict(re.findall(r'<meta property="og:(title|description|video)" content="([^"]*)"', pag))
            tt = re.search(r"<title[^>]*>(.*?)</title>", pag, re.S)
            return G["cut"](f"TÍTULO: {og.get('title', _mtitle(tt.group(1)) if tt else '')}\nDESCRIÇÃO: {og.get('description','')}\nVÍDEO: {og.get('video','(não embutido)')}", 4000)
        except Exception as e:
            return f"Erro ao ver vídeo: {e}"

    T_, S_ = G["T"], G["S"]
    for t in [T_("pesquisar_google", "Busca no Google.", {"consulta": S_}, ["consulta"]),
              T_("pesquisar_youtube", "Busca vídeos no YouTube (título, duração, canal, views).", {"consulta": S_}, ["consulta"]),
              T_("pesquisar_twitch", "Busca canais/streams na Twitch (ao vivo ou offline).", {"consulta": S_}, ["consulta"]),
              T_("ver_video", "Assiste um vídeo: título, canal, duração, descrição e transcrição da legenda (YouTube e outros).", {"url": S_}, ["url"])]:
        G["TOOLS"][t["function"]["name"]] = t
        G["BIG_TOOLS"] = G["BIG_TOOLS"] + [t["function"]["name"]]

    _prev_run = G["run_tool"]
    _NEWM = {"pesquisar_google": pesquisar_google, "pesquisar_youtube": pesquisar_youtube,
             "pesquisar_twitch": pesquisar_twitch, "ver_video": ver_video}

    def run_tool_midia(name, a):
        if name in _NEWM:
            try:
                return G["cut"](str(_NEWM[name](a.get("consulta") or a.get("url") or "")), 6000)
            except Exception as e:
                return f"Erro: {e}"
        return _prev_run(name, a)

    G["run_tool"] = run_tool_midia

    _base_get = G["H"].do_GET

    def do_GET_midia(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/api/search":
            eng = q.get("engine", ["web"])[0]
            qq = q.get("q", [""])[0]
            fn = {"google": pesquisar_google, "youtube": pesquisar_youtube, "twitch": pesquisar_twitch}.get(eng, G["pesquisar_web"])
            return self._send(200, {"engine": eng, "results": fn(qq)})
        if u.path == "/api/video":
            return self._send(200, {"info": ver_video(q.get("url", [""])[0])})
        return _base_get(self)

    G["H"].do_GET = do_GET_midia

    EXTRA2 = _strix_asset("extra2.html")
    G["PAGE"] = G["PAGE"].replace("</body>", EXTRA2 + "</body>")

    # ================= patch_antispam: para o loop de busca =================
    MAXBUSCA = 4
    BS = {"searches": 0, "seen": {}, "last": None, "cool": {}}
    SEARCH_NAMES = {"pesquisar_web", "pesquisar_google", "pesquisar_youtube", "pesquisar_twitch"}

    def _reset_busca():
        BS["searches"] = 0; BS["seen"] = {}; BS["last"] = None

    def _mojeek(q):
        pag = _mget("https://www.mojeek.com/search?q=" + urllib.parse.quote(q))
        out = []
        for m in re.finditer(r'<a class="title" href="([^"]+)"[^>]*>(.*?)</a>(.{0,600}?)<p class="s">(.*?)</p>', pag, re.S):
            out.append(f"{len(out)+1}. {G['texto_de_html'](m.group(2))}\n   {m.group(1)}\n   {G['texto_de_html'](m.group(4))[:200]}")
            if len(out) >= 6:
                break
        return "\n".join(out)

    def _ddg_instant(q):
        u = "https://api.duckduckgo.com/?q=" + urllib.parse.quote(q) + "&format=json&no_html=1&skip_disambig=1"
        j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": G["UA"]}), timeout=20))
        out = []
        if j.get("AbstractText"):
            out.append(f"1. {j.get('Heading','')}\n   {j.get('AbstractURL','')}\n   {j['AbstractText']}")
        for t in j.get("RelatedTopics", []):
            if isinstance(t, dict) and t.get("Text"):
                out.append(f"{len(out)+1}. {t['Text']}\n   {t.get('FirstURL','')}")
            if len(out) >= 6:
                break
        return "\n".join(out)

    _base_busca = G["pesquisar_web"]
    _ENGINES = [("mojeek", _mojeek), ("atual", _base_busca), ("instant", _ddg_instant)]

    def buscar(q):
        key = (q or "").lower().strip()
        if key in BS["seen"]:
            return "(cache) " + BS["seen"][key] + "\n[NÃO repita esta consulta; use estes resultados ou responda sem web.]"
        if BS["searches"] >= MAXBUSCA:
            return "ORÇAMENTO DE BUSCAS ESGOTADO nesta resposta. PARE de pesquisar agora e responda com o que já tem, ou diga que não conseguiu e peça uma URL ao usuário."
        BS["searches"] += 1
        for name, fn in _ENGINES:
            if BS["cool"].get(name, 0) > time.time():
                continue
            try:
                r = fn(q)
            except Exception:
                r = ""
            if r and not r.startswith("Sem resultados") and len(r.strip()) > 40:
                BS["seen"][key] = r
                return r
            BS["cool"][name] = time.time() + 60
        msg = "SEM RESULTADOS em todos os engines (bloqueio de rede). NÃO repita a busca nesta resposta; responda com conhecimento próprio ou peça uma URL/fonte ao usuário."
        BS["seen"][key] = msg
        return msg

    G["pesquisar_web"] = buscar
    for _n in ("pesquisar_google", "pesquisar_youtube", "pesquisar_twitch"):
        if _n in G:
            _orig = G[_n]
            def _wrap(q, _o=_orig):
                r = _o(q)
                if not r or r.startswith("Sem resultados") or len(r.strip()) < 40:
                    return buscar(q)
                return r
            G[_n] = _wrap

    _prev_run2 = G["run_tool"]

    def run_tool_antispam(name, a):
        key = name + json.dumps(a, sort_keys=True, ensure_ascii=False)
        if BS["last"] == key:
            G["emit"]("note", text="chamada repetida bloqueada: " + name)
            return "CHAMADA REPETIDA ignorada. Não repita a mesma ferramenta com os mesmos argumentos; siga em frente com o que já tem."
        BS["last"] = key
        if name in SEARCH_NAMES and BS["searches"] >= MAXBUSCA:
            G["emit"]("note", text="orçamento de buscas esgotado")
            return "ORÇAMENTO DE BUSCAS ESGOTADO nesta resposta. PARE de pesquisar e responda com o que já tem."
        return _prev_run2(name, a)

    G["run_tool"] = run_tool_antispam

    _prev_start = G["start_job"]

    def start_job_antispam(kind, payload):
        _reset_busca()
        return _prev_start(kind, payload)

    G["start_job"] = start_job_antispam

    _prev_turn = G["turn"]

    def turn_antispam(messages):
        _reset_busca()
        return _prev_turn(messages)

    G["turn"] = turn_antispam

    _prev_sp = G["system_prompt"]

    def system_prompt_antispam():
        return _prev_sp() + ("\nRegras de busca: no máximo 4 buscas por resposta; NUNCA repita a mesma consulta; "
                             "se uma busca voltar vazia/bloqueada NÃO tente de novo — responda sem web ou peça uma URL ao usuário.")

    G["system_prompt"] = system_prompt_antispam

    # ================= patch_universal: busca que funciona + memoria propria =================
    def _uget(url, headers=None):
        h = {"User-Agent": G["UA"]}
        if headers:
            h.update(headers)
        return safe_fetch(url, h)

    def _ritems(xml):
        out = []
        for it in re.findall(r"<item>(.*?)</item>", xml, re.S):
            t = re.search(r"<title>(.*?)</title>", it, re.S)
            l = re.search(r"<link>(.*?)</link>", it, re.S)
            d = re.search(r"<description>(.*?)</description>", it, re.S)
            clean = lambda x: html.unescape(re.sub(r"<[^>]+>", "", x)).strip()
            out.append((clean(t.group(1)) if t else "", clean(l.group(1)) if l else "", clean(d.group(1))[:200] if d else ""))
        return out

    def _bing_rss(q, site=None):
        qq = q + (" site:" + site if site else "")
        return _ritems(_uget("https://www.bing.com/search?q=" + urllib.parse.quote(qq) + "&format=rss&count=10"))

    def _gnews(q):
        return _ritems(_uget("https://news.google.com/rss/search?q=" + urllib.parse.quote(q) + "&hl=pt-BR&gl=BR&ceid=BR:pt-419"))

    def _wiki(q):
        u = "https://pt.wikipedia.org/w/api.php?action=query&list=search&srsearch=" + urllib.parse.quote(q) + "&srlimit=5&format=json"
        j = json.loads(_uget(u))
        return [(it["title"], "https://pt.wikipedia.org/wiki/" + urllib.parse.quote(it["title"].replace(" ", "_")), G["texto_de_html"](it.get("snippet", ""))) for it in j["query"]["search"]]

    def _ddgi(q):
        u = "https://api.duckduckgo.com/?q=" + urllib.parse.quote(q) + "&format=json&no_html=1&skip_disambig=1"
        j = json.loads(_uget(u))
        out = []
        if j.get("AbstractText"):
            out.append((j.get("Heading", ""), j.get("AbstractURL", ""), j["AbstractText"]))
        for t in j.get("RelatedTopics", []):
            if isinstance(t, dict) and t.get("Text"):
                out.append((t["Text"][:80], t.get("FirstURL", ""), t["Text"]))
        return out[:6]

    def _hn(q):
        j = json.loads(_uget("https://hn.algolia.com/api/v1/search?query=" + urllib.parse.quote(q) + "&tags=story&hitsPerPage=5"))
        return [(h.get("title", ""), h.get("url") or ("https://news.ycombinator.com/item?id=" + h.get("objectID", "")), f"pontos: {h.get('points',0)}") for h in j.get("hits", [])]

    def _se(q):
        j = json.loads(_uget("https://api.stackexchange.com/2.3/search/advanced?order=desc&sort=relevance&q=" + urllib.parse.quote(q) + "&site=stackoverflow&pagesize=5"))
        return [(i.get("title", ""), i.get("link", ""), "stackoverflow") for i in j.get("items", [])]

    def _gh(q):
        j = json.loads(_uget("https://api.github.com/search/repositories?q=" + urllib.parse.quote(q) + "&per_page=5"))
        return [(i.get("full_name", ""), i.get("html_url", ""), (i.get("description") or "")[:150]) for i in j.get("items", [])]

    def _fmt(items, tag):
        return [f"[{tag}] {t}\n   {u}\n   {d}" for (t, u, d) in items if t or u]

    def universal(q):
        fontes = [("WEB", lambda: _bing_rss(q)), ("NOTICIAS", lambda: _gnews(q)), ("WIKI", lambda: _wiki(q)),
                  ("DDG", lambda: _ddgi(q)), ("TECH", lambda: _hn(q)), ("DEV", lambda: _se(q)), ("CODE", lambda: _gh(q))]
        linhas = []
        with ThreadPoolExecutor(max_workers=7) as ex:
            futs = [(tag, ex.submit(fn)) for tag, fn in fontes]
            for tag, f in futs:
                try:
                    linhas += _fmt(f.result()[:4], tag)
                except Exception:
                    pass
        if linhas:
            return "\n".join(linhas[:24])
        return "SEM RESULTADOS (todas as fontes abertas falharam). NÃO repita; responda sem web ou peça uma URL."

    def web_universal(q):
        linhas = []
        for tag, fn in [("WEB", lambda: _bing_rss(q)), ("NOTICIAS", lambda: _gnews(q)), ("WIKI", lambda: _wiki(q)), ("DDG", lambda: _ddgi(q))]:
            try:
                linhas += _fmt(fn()[:5], tag)
            except Exception:
                pass
        return "\n".join(linhas[:20]) or universal(q)

    def google_universal(q):
        linhas = []
        for tag, fn in [("GOOGLE-NEWS", lambda: _gnews(q)), ("WEB", lambda: _bing_rss(q))]:
            try:
                linhas += _fmt(fn()[:6], tag)
            except Exception:
                pass
        return "\n".join(linhas[:12]) or universal(q)

    def twitch_universal(q):
        try:
            r = _fmt(_bing_rss(q, site="twitch.tv")[:6], "TWITCH")
            if r:
                return "\n".join(r)
        except Exception:
            pass
        return universal("twitch " + q)

    G["pesquisar_web"] = web_universal
    G["pesquisar_google"] = google_universal
    G["pesquisar_twitch"] = twitch_universal
    _yt_prev = G.get("pesquisar_youtube")
    if _yt_prev:
        def yt_universal(q, _o=_yt_prev):
            r = _o(q)
            return r if r and not r.startswith("Sem resultados") and len(r.strip()) > 40 else universal("youtube " + q)
        G["pesquisar_youtube"] = yt_universal

    G["TOOLS"]["pesquisar_universal"] = G["T"]("pesquisar_universal", "Busca universal agregada: web(Bing RSS), notícias(Google News), Wikipedia, DuckDuckGo, HackerNews, StackExchange, GitHub.", {"consulta": G["S"]}, ["consulta"])
    G["BIG_TOOLS"] = G["BIG_TOOLS"] + ["pesquisar_universal"]

    # ---- memoria propria do agente (editavel por ele, relida todo prompt) ----
    SELF = G["MEM_DIR"] / "agente_memoria.md"

    def self_ler():
        return SELF.read_text(encoding="utf-8", errors="replace").strip() if SELF.is_file() else ""

    def self_escrever(texto):
        SELF.parent.mkdir(parents=True, exist_ok=True)
        atual = self_ler()
        novo = (atual + "\n" if atual else "") + "- " + " ".join((texto or "").split())
        SELF.write_text(novo + "\n", encoding="utf-8")
        return "auto-memória atualizada."

    def self_editar(antigo, novo):
        t = self_ler()
        if antigo not in t:
            return "trecho não encontrado na auto-memória."
        SELF.write_text(t.replace(antigo, novo, 1), encoding="utf-8")
        return "auto-memória editada."

    def self_substituir(texto):
        SELF.parent.mkdir(parents=True, exist_ok=True)
        SELF.write_text((texto or "").strip() + "\n", encoding="utf-8")
        return "auto-memória substituída."

    for t in [G["T"]("auto_memoria_ler", "Lê sua própria memória/notas de agente."),
              G["T"]("auto_memoria_escrever", "Acrescenta uma nota sua (aprendizado, preferência de trabalho, regra).", {"texto": G["S"]}, ["texto"]),
              G["T"]("auto_memoria_editar", "Edita um trecho da sua própria memória.", {"antigo": G["S"], "novo": G["S"]}, ["antigo", "novo"]),
              G["T"]("auto_memoria_substituir", "Reescreve toda a sua memória própria.", {"texto": G["S"]}, ["texto"])]:
        G["TOOLS"][t["function"]["name"]] = t
        G["BIG_TOOLS"] = G["BIG_TOOLS"] + [t["function"]["name"]]

    _run_prev = G["run_tool"]
    _SELFN = {"auto_memoria_ler": lambda a: self_ler() or "(vazia)",
              "auto_memoria_escrever": lambda a: self_escrever(a.get("texto", "")),
              "auto_memoria_editar": lambda a: self_editar(a.get("antigo", ""), a.get("novo", "")),
              "auto_memoria_substituir": lambda a: self_substituir(a.get("texto", "")),
              "pesquisar_universal": lambda a: universal(a.get("consulta", ""))}

    def run_tool_universal(name, a):
        if name in _SELFN:
            try:
                return G["cut"](str(_SELFN[name](a)), 6000)
            except Exception as e:
                return f"Erro: {e}"
        return _run_prev(name, a)

    G["run_tool"] = run_tool_universal

    _sp_prev = G["system_prompt"]

    def system_prompt_universal():
        sm = self_ler()
        return _sp_prev() + "\n\nSUA memória própria (você pode editar com auto_memoria_*; relida a cada resposta):\n" + (sm or "(vazia — use auto_memoria_escrever para registrar aprendizados)")

    G["system_prompt"] = system_prompt_universal

    _get_prev = G["H"].do_GET
    _post_prev = G["H"].do_POST

    def do_GET_u(self):
        u = urlparse(self.path)
        if u.path == "/api/selfmem":
            return self._send(200, {"texto": self_ler()})
        return _get_prev(self)

    def do_POST_u(self):
        u = urlparse(self.path)
        if u.path == "/api/selfmem":
            b = self._json()
            self_substituir(b.get("texto", ""))
            return self._send(200, {"ok": True})
        return _post_prev(self)

    G["H"].do_GET = do_GET_u
    G["H"].do_POST = do_POST_u

    EXTRA3 = _strix_asset("extra3.html")
    G["PAGE"] = G["PAGE"].replace("</body>", EXTRA3 + "</body>")

    # ================= patch_autoroute: auto-provedor + rate limits + modelo agrupado + agente escolhe =================
    DEFAULTS = {"groq": "openai/gpt-oss-20b", "openai": "gpt-4o-mini", "anthropic": "claude-sonnet-4-5"}
    RATE = {"t": []}
    RL = threading.Lock()
    TURN = {"tk": 0}
    MAX_CALLS_MIN = 9
    MAX_TURN_TOKENS = 7000

    def available():
        return [prov for prov in ("groq", "openai", "anthropic") if POOLS.get(prov)]

    def resolve(model):
        m = model or ""
        if m.startswith("openai:"):
            return "openai", m[7:]
        if m.startswith("anthropic:"):
            return "anthropic", m[10:]
        if m.startswith("groq:"):
            return "groq", m[5:]
        if m.startswith("claude"):
            return "anthropic", m
        if "/" in m:
            return "groq", m
        if m.startswith(("gpt-", "o1", "o3", "o4", "chatgpt")):
            return "openai", m
        return "groq", m

    def ensure_model():
        prov, mid = resolve(G["MODEL"])
        av = available()
        if prov not in av and av:
            prov = av[0]
            mid = DEFAULTS[prov]
            G["MODEL"] = prov + ":" + mid
        G["PROVIDER"] = prov
        return prov, mid

    ensure_model()

    def rate_gate():
        if not G["RL_CFG"]["enabled"]:
            return
        while True:
            with RL:
                now = time.monotonic()
                RATE["t"] = [t for t in RATE["t"] if now - t < 60]
                if len(RATE["t"]) < G["RL_CFG"]["calls_min"]:
                    RATE["t"].append(now)
                    return
                wait = 60 - (now - RATE["t"][0]) + 0.05
            G["emit"]("note", text=f"rate limit {G['RL_CFG']['calls_min']}/min — aguardando {wait:.0f}s")
            G["espera_cancelavel"](max(0.1, wait))

    def make_auto(inner):
        def chat(messages, tools, model, key, agente=BIG):
            rate_gate()
            if G["RL_CFG"]["enabled"] and G["EFFORT_CFG"]["mode"] != "persistente" and TURN["tk"] >= G["RL_CFG"]["turn_tokens"]:
                return {"role": "assistant", "content": f"(limite de {G['RL_CFG']['turn_tokens']} tokens por resposta atingido — finalizando)"}, 0
            prov, mid = ensure_model()
            m, tk = inner(messages, tools, mid, key, agente)
            TURN["tk"] += tk
            return m, tk
        return chat

    G["chat"] = make_auto(G["chat"])
    _iwh2 = G["install_web_hooks"]

    def iwh_auto():
        _iwh2()
        G["chat"] = make_auto(G["chat"])

    G["install_web_hooks"] = iwh_auto

    _sj2 = G["start_job"]

    def start_job_auto(kind, payload):
        TURN["tk"] = 0
        return _sj2(kind, payload)

    G["start_job"] = start_job_auto

    _tn2 = G["turn"]

    def turn_auto(messages):
        TURN["tk"] = 0
        return _tn2(messages)

    G["turn"] = turn_auto

    def fetch_models_all():
        out = {}
        av = available()
        with ThreadPoolExecutor(max_workers=3) as ex:
            futs = {prov: ex.submit(fetch_models_prov, prov) for prov in av}
            for prov, f in futs.items():
                try:
                    out[prov] = f.result()
                except Exception:
                    out[prov] = []
        return out

    def escolher_modelo(provedor, modelo):
        prov = (provedor or "").lower().strip()
        if prov not in ("groq", "openai", "anthropic"):
            return "provedor inválido (groq|openai|anthropic)"
        if not POOLS.get(prov):
            return f"sem chave para {prov}; configure {prov.upper()}_API_KEY"
        G["MODEL"] = prov + ":" + (modelo or DEFAULTS[prov])
        G["PROVIDER"] = prov
        return f"modelo agora: {G['MODEL']}"

    def listar_modelos_todos():
        d = fetch_models_all()
        return "\n".join(prov.upper() + ": " + (", ".join(ms) or "(sem modelos/sem chave)") for prov, ms in d.items()) or "(nenhum provedor com chave)"

    for t in [G["T"]("escolher_modelo", "Escolhe o provedor+modelo para as próximas chamadas (você decide por tarefa).", {"provedor": G["S"], "modelo": G["S"]}, ["provedor", "modelo"]),
              G["T"]("listar_modelos_todos", "Lista modelos disponíveis por provedor (groq/openai/anthropic).")]:
        G["TOOLS"][t["function"]["name"]] = t
        G["BIG_TOOLS"] = G["BIG_TOOLS"] + [t["function"]["name"]]

    _run3 = G["run_tool"]

    def run_tool_auto(name, a):
        if name == "escolher_modelo":
            return escolher_modelo(a.get("provedor", ""), a.get("modelo", ""))
        if name == "listar_modelos_todos":
            return listar_modelos_todos()
        return _run3(name, a)

    G["run_tool"] = run_tool_auto

    _sp3 = G["system_prompt"]

    def system_prompt_auto():
        av = available()
        return _sp3() + ("\nProvedores com chave: " + (", ".join(av) or "nenhum") +
                         ". Você PODE escolher o modelo por tarefa com escolher_modelo(provedor,modelo); veja opções com listar_modelos_todos. "
                         "Limites ativos: 9 chamadas de API/min e 7.000 tokens por resposta.")

    G["system_prompt"] = system_prompt_auto

    _as3 = G["apply_settings"]

    def apply_settings_auto(b):
        if b.get("model"):
            G["MODEL"] = b["model"]
            ensure_model()
        return _as3(b)

    G["apply_settings"] = apply_settings_auto

    _get3 = G["H"].do_GET

    def do_GET_auto(self):
        u = urlparse(self.path)
        if u.path == "/api/models_all":
            return self._send(200, {"models": fetch_models_all(), "available": available(), "current": G["MODEL"]})
        if u.path == "/api/rate":
            with RL:
                now = time.monotonic()
                n = len([t for t in RATE["t"] if now - t < 60])
            return self._send(200, {"calls_last_min": n, "max": G["RL_CFG"]["calls_min"], "turn_tokens": TURN["tk"], "max_turn": G["RL_CFG"]["turn_tokens"], "enabled": G["RL_CFG"]["enabled"]})
        return _get3(self)

    G["H"].do_GET = do_GET_auto

    EXTRA5 = _strix_asset("extra5.html")
    G["PAGE"] = G["PAGE"].replace("</body>", EXTRA5 + "</body>")

    _getRL = G["H"].do_GET
    _postRL = G["H"].do_POST
    def do_GET_rl(self):
        if urlparse(self.path).path == "/api/ratelimit":
            return self._send(200, G["RL_CFG"])
        return _getRL(self)
    def do_POST_rl(self):
        if urlparse(self.path).path == "/api/ratelimit":
            b = self._json()
            if "enabled" in b:
                G["RL_CFG"]["enabled"] = bool(b["enabled"])
            if "calls_min" in b:
                G["RL_CFG"]["calls_min"] = max(1, int(b["calls_min"]))
            if "turn_tokens" in b:
                G["RL_CFG"]["turn_tokens"] = max(500, int(b["turn_tokens"]))
            G["_rl_save"]()
            return self._send(200, G["RL_CFG"])
        return _postRL(self)
    G["H"].do_GET = do_GET_rl
    G["H"].do_POST = do_POST_rl
    EXTRA8 = _strix_asset("extra8.html")
    G["PAGE"] = G["PAGE"].replace("</body>", EXTRA8 + "</body>")
    G["PAGE"] = G["PAGE"].replace("</body>", EXTRA + "</body>")
    # ================= patch_remove_tabs: comunidade/minhas criacoes fora de vez =================
    EXTRA12 = _strix_asset("extra12.html")
    G["PAGE"] = G["PAGE"].replace("</body>", EXTRA12 + "</body>")


    # ================= patch_folder: remove comunidade/criacao + seletor de pasta nativo =================
    def _resolve_folder(name, samples):
        name = (name or "").strip()
        if not name:
            return None
        home = Path.home()
        roots = [home, home / "Desktop", home / "OneDrive" / "Desktop",
                 home / "OneDrive" / "Área de Trabalho", home / "Área de Trabalho",
                 home / "Documents", home / "Documentos", Path.cwd(), Path.cwd().parent]
        cands = [r / name for r in roots if (r / name).is_dir()]
        if not cands:
            try:
                for sub in home.iterdir():
                    if sub.is_dir() and (sub / name).is_dir():
                        cands.append(sub / name)
            except OSError:
                pass
        if not cands:
            return None
        if samples:
            for c in cands:
                if all((c / x).exists() for x in samples[:3] if x):
                    return str(c)
        return str(cands[0])

    _p3 = G["H"].do_POST
    def do_POST_folder(self):
        u = urlparse(self.path); path = u.path
        if path == "/api/projeto/resolve":
            b = self._json()
            return self._send(200, {"pasta": _resolve_folder(b.get("name", ""), b.get("samples", []))})
        if path == "/api/projeto/novo":
            b = self._json()
            if b.get("folder_name") and not b.get("pasta"):
                b["pasta"] = _resolve_folder(b["folder_name"], b.get("samples", [])) or ""
            return _p3(self)
        return _p3(self)
    G["H"].do_POST = do_POST_folder

    EXTRA11 = _strix_asset("extra11.html")
    G["PAGE"] = G["PAGE"].replace("</body>", EXTRA11 + "</body>")


    # ================= patch_fix2: anti-spam busca + linhas agregadas + conversas so aparencia =================
    SB = {"n": 0, "seen": set(), "last": None}
    SEARCH_NAMES = {"pesquisar_web", "pesquisar_google", "pesquisar_youtube", "pesquisar_twitch", "pesquisar_universal"}
    MAX_SEARCH = 3

    def _sb_reset():
        SB["n"] = 0; SB["seen"] = set(); SB["last"] = None

    _rt2 = G["run_tool"]
    def run_tool_fix2(name, a):
        if name in SEARCH_NAMES:
            key = name + json.dumps(a, sort_keys=True, ensure_ascii=False)
            if key == SB["last"] or key in SB["seen"]:
                return "BUSCA REPETIDA bloqueada. Use o resultado anterior ou responda sem web."
            if SB["n"] >= MAX_SEARCH:
                return "LIMITE de 3 buscas por resposta atingido. PARE de pesquisar e responda com o que ja tem."
            SB["n"] += 1; SB["seen"].add(key); SB["last"] = key
        return _rt2(name, a)
    G["run_tool"] = run_tool_fix2

    _sj3 = G["start_job"]
    def start_job_fix2(kind, payload):
        _sb_reset(); return _sj3(kind, payload)
    G["start_job"] = start_job_fix2
    _tn3 = G["turn"]
    def turn_fix2(messages):
        _sb_reset(); return _tn3(messages)
    G["turn"] = turn_fix2

    _g2 = G["H"].do_GET
    _p2 = G["H"].do_POST
    def do_GET_f2(self):
        u = urlparse(self.path)
        if u.path == "/api/conversas":
            return self._send(200, {"active": None, "convs": []})
        if u.path == "/api/conversa":
            return self._send(200, {"id": None, "msgs": MESSAGES})
        return _g2(self)
    def do_POST_f2(self):
        u = urlparse(self.path); b = self._json()
        if u.path == "/api/conversa/nova":
            MESSAGES[:] = [{"role": "system", "content": G["system_prompt"]()}]
            return self._send(200, {"id": "nova"})
        if u.path in ("/api/conversa/ativar",):
            return self._send(200, {"id": None, "msgs": MESSAGES})
        if u.path in ("/api/conversa/rename", "/api/conversa/delete"):
            return self._send(200, {"ok": True})
        return _p2(self)
    G["H"].do_GET = do_GET_f2
    G["H"].do_POST = do_POST_f2

    EXTRA10 = _strix_asset("extra10.html")
    G["PAGE"] = G["PAGE"].replace("</body>", EXTRA10 + "</body>")


    # ================= patch_sidebar: menu estilo referencia + projetos(pasta) + conversas + cmd =================
    import uuid as _uuid
    CONV_F = G["MEM_DIR"] / "conversas.json"
    PROJ_F = G["MEM_DIR"] / "projetos.json"
    CREA_F = G["MEM_DIR"] / "criacoes.json"

    def _ld(f, default):
        try:
            if f.is_file():
                return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            pass
        return default

    def _sv(f, d):
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    PROJS = _ld(PROJ_F, {"active": None, "projs": {}})
    if not PROJS["projs"] and not PROJ_F.exists():
        pid = _uuid.uuid4().hex[:8]
        PROJS["projs"][pid] = {"id": pid, "nome": "Projeto Atual", "pasta": os.getcwd()}
        PROJS["active"] = pid
        _sv(PROJ_F, PROJS)
    CONVS = _ld(CONV_F, {"active": None, "convs": {}})
    if not CONVS["convs"]:
        now = time.time()
        seeds = [("Melhorar código Python", now - 3600, "Melhore este código Python e explique as mudanças."),
                 ("Análise Estilo Video 3D", now - 86400 - 3600, "Analise o estilo de vídeo 3D e sugira melhorias."),
                 ("Rodar GTA 6 no PC", now - 86400 * 10, "Quais requisitos para rodar GTA 6 no PC?"),
                 ("HTML Vídeos Personagens", now - 86400 * 12, "Crie um HTML com vídeos de personagens."),
                 ("Prompt Ultra Sofisticado", now - 86400 * 40, "Escreva um prompt ultra sofisticado para agente."),
                 ("Conectar Notion ao Qwen", now - 86400 * 45, "Como conectar Notion ao Qwen via API?")]
        for tit, ts, msg in seeds:
            cid = _uuid.uuid4().hex[:8]
            CONVS["convs"][cid] = {"id": cid, "titulo": tit, "projeto": PROJS["active"], "criado": ts, "atualizado": ts,
                                   "msgs": [{"role": "system", "content": G["system_prompt"]()}, {"role": "user", "content": msg},
                                            {"role": "assistant", "content": "Claro — vou analisar e responder com passos claros e código quando útil."}]}
        CONVS["active"] = list(CONVS["convs"])[0]
        _sv(CONV_F, CONVS)
    CREA = _ld(CREA_F, [])
    G["CONVS"], G["PROJS"], G["CREA"] = CONVS, PROJS, CREA

    def active_proj():
        return PROJS["projs"].get(PROJS["active"]) or next(iter(PROJS["projs"].values()), {"pasta": os.getcwd(), "nome": "Sem projeto"})

    def active_conv():
        return CONVS["convs"].get(CONVS["active"])

    def save_active(msgs=None):
        c = active_conv()
        if not c:
            return
        c["msgs"] = (msgs if msgs is not None else MESSAGES)[:]
        c["atualizado"] = time.time()
        for m in c["msgs"]:
            if m["role"] == "user" and m.get("content"):
                c["titulo"] = m["content"][:48]
                break
        _sv(CONV_F, CONVS)

    if active_conv():
        MESSAGES[:] = active_conv()["msgs"]

    _rj = G["run_job"]
    def run_job_sb(kind, payload):
        try:
            return _rj(kind, payload)
        finally:
            save_active()
    G["run_job"] = run_job_sb

    _tn = G["turn"]
    def turn_sb(messages):
        try:
            return _tn(messages)
        finally:
            save_active(messages)
    G["turn"] = turn_sb

    _rt = G["run_tool"]
    def run_tool_sb(name, a):
        r = _rt(name, a)
        if name in ("escrever_arquivo", "editar_arquivo") and isinstance(r, str) and r.startswith("OK"):
            path = a.get("caminho", "")
            if path and not any(c["path"] == path for c in CREA):
                CREA.append({"path": path, "nome": os.path.basename(path), "ts": time.time()})
                _sv(CREA_F, CREA)
        return r
    G["run_tool"] = run_tool_sb

    COMUNIDADE = [
        {"titulo": "Jogo 3D com Ursina", "desc": "Cena 3D jogável com câmera e movimento.", "prompt": "Crie um jogo 3D simples em Python com Ursina: chão, cubo controlável por WASD e câmera."},
        {"titulo": "Scraper de notícias", "desc": "Coleta manchetes e salva em JSON.", "prompt": "Faça um scraper de notícias em Python (stdlib) que salve manchetes em JSON."},
        {"titulo": "Dashboard Flask", "desc": "Painel web com gráficos e métricas.", "prompt": "Crie um dashboard Flask com métricas e gráficos embutidos."},
        {"titulo": "Automação Excel", "desc": "Lê, limpa e consolida planilhas.", "prompt": "Escreva um script Python que consolida várias planilhas Excel em uma só."},
        {"titulo": "API FastAPI", "desc": "CRUD completo com docs automática.", "prompt": "Crie uma API FastAPI de tarefas com CRUD e validação."},
        {"titulo": "Bot de Discord", "desc": "Comandos e eventos básicos.", "prompt": "Crie um bot de Discord em Python com comandos !ola e !status."},
    ]

    _g = G["H"].do_GET
    _p = G["H"].do_POST

    def do_GET_sb(self):
        u = urlparse(self.path); q = parse_qs(u.query); path = u.path
        if path == "/api/conversas":
            return self._send(200, {"active": CONVS["active"], "convs": sorted([{k: c[k] for k in ("id", "titulo", "projeto", "atualizado")} for c in CONVS["convs"].values()], key=lambda c: -c["atualizado"])})
        if path == "/api/conversa":
            c = CONVS["convs"].get(q.get("id", [""])[0]) or active_conv()
            return self._send(200, {"id": c["id"], "msgs": c["msgs"]})
        if path == "/api/projetos":
            return self._send(200, {"active": PROJS["active"], "projs": list(PROJS["projs"].values())})
        if path == "/api/criacoes":
            return self._send(200, {"cria": CREA})
        if path == "/api/comunidade":
            return self._send(200, {"itens": COMUNIDADE})
        return _g(self)

    def do_POST_sb(self):
        u = urlparse(self.path); path = u.path; b = self._json()
        if path == "/api/conversa/nova":
            cid = _uuid.uuid4().hex[:8]
            CONVS["convs"][cid] = {"id": cid, "titulo": "Nova conversa", "projeto": PROJS["active"], "criado": time.time(), "atualizado": time.time(), "msgs": [{"role": "system", "content": G["system_prompt"]()}]}
            CONVS["active"] = cid; MESSAGES[:] = CONVS["convs"][cid]["msgs"]; _sv(CONV_F, CONVS)
            return self._send(200, {"id": cid})
        if path == "/api/conversa/ativar":
            c = CONVS["convs"].get(b.get("id", ""))
            if c:
                CONVS["active"] = c["id"]; MESSAGES[:] = c["msgs"]; _sv(CONV_F, CONVS)
                return self._send(200, {"id": c["id"], "msgs": c["msgs"]})
            return self._send(404, {"error": "nao encontrada"})
        if path == "/api/conversa/rename":
            c = CONVS["convs"].get(b.get("id", ""))
            if c:
                c["titulo"] = b.get("titulo", c["titulo"])[:60]; _sv(CONV_F, CONVS)
            return self._send(200, {"ok": True})
        if path == "/api/conversa/delete":
            cid = b.get("id", "")
            removed = CONVS["convs"].pop(cid, None)
            if CONVS["active"] == cid:
                CONVS["active"] = next(iter(CONVS["convs"]), None)
                if CONVS["active"]:
                    MESSAGES[:] = CONVS["convs"][CONVS["active"]]["msgs"]
            _sv(CONV_F, CONVS)
            return self._send(200, {"ok": True, "removed": removed})
        if path == "/api/projeto/novo":
            pasta = os.path.abspath(os.path.expanduser(b.get("pasta", "").strip() or os.getcwd()))
            try:
                os.makedirs(pasta, exist_ok=True)
            except OSError as e:
                return self._send(400, {"error": str(e)})
            pid = _uuid.uuid4().hex[:8]
            PROJS["projs"][pid] = {"id": pid, "nome": b.get("nome", "Projeto")[:40] or "Projeto", "pasta": pasta}
            PROJS["active"] = pid; os.chdir(pasta); _sv(PROJ_F, PROJS)
            cid = _uuid.uuid4().hex[:8]
            CONVS["convs"][cid] = {"id": cid, "titulo": "Nova conversa", "projeto": pid, "criado": time.time(), "atualizado": time.time(), "msgs": [{"role": "system", "content": G["system_prompt"]()}]}
            CONVS["active"] = cid; MESSAGES[:] = CONVS["convs"][cid]["msgs"]; _sv(CONV_F, CONVS)
            return self._send(200, {"id": pid, "pasta": pasta})
        if path == "/api/projeto/ativar":
            pr = PROJS["projs"].get(b.get("id", ""))
            if pr:
                PROJS["active"] = pr["id"]; os.chdir(pr["pasta"]); _sv(PROJ_F, PROJS)
                cand = [c for c in CONVS["convs"].values() if c["projeto"] == pr["id"]]
                if cand:
                    c = max(cand, key=lambda c: c["atualizado"]); CONVS["active"] = c["id"]; MESSAGES[:] = c["msgs"]
                else:
                    cid = _uuid.uuid4().hex[:8]
                    CONVS["convs"][cid] = {"id": cid, "titulo": "Nova conversa", "projeto": pr["id"], "criado": time.time(), "atualizado": time.time(), "msgs": [{"role": "system", "content": G["system_prompt"]()}]}
                    CONVS["active"] = cid; MESSAGES[:] = CONVS["convs"][cid]["msgs"]
                _sv(CONV_F, CONVS)
                return self._send(200, {"id": pr["id"], "pasta": pr["pasta"], "msgs": MESSAGES})
            return self._send(404, {"error": "nao encontrado"})
        if path == "/api/projeto/delete":
            PROJS["projs"].pop(b.get("id", ""), None)
            if PROJS["active"] not in PROJS["projs"]:
                PROJS["active"] = next(iter(PROJS["projs"]), None)
            _sv(PROJ_F, PROJS)
            return self._send(200, {"ok": True})
        if path == "/api/cmd":
            cmd = b.get("comando", "").strip()
            if not cmd:
                return self._send(400, {"error": "vazio"})
            pr = active_proj()
            try:
                r = subprocess.run(cmd, shell=True, cwd=pr["pasta"], capture_output=True, text=True, timeout=120)
                return self._send(200, {"exit": r.returncode, "saida": (r.stdout + r.stderr)[:8000]})
            except subprocess.TimeoutExpired:
                return self._send(200, {"exit": -1, "saida": "(timeout 120s)"})
            except Exception as e:
                return self._send(200, {"exit": -1, "saida": str(e)})
        return _p(self)

    G["H"].do_GET = do_GET_sb
    G["H"].do_POST = do_POST_sb

    EXTRA9 = _strix_asset("extra9.html")
    G["PAGE"] = G["PAGE"].replace("</body>", EXTRA9 + "</body>")


    # ================= patch_strix_jarvis: marca STRIX CODE + jarvis garantido =================
    EXTRA6 = _strix_asset("extra6.html")
    G["PAGE"] = G["PAGE"].replace("</body>", EXTRA6 + "</body>")


    # Interface visual do Command Deck
    _post_ui = G["H"].do_POST
    def do_POST_ui(self):
        if urlparse(self.path).path == "/api/pasta/selecionar":
            if os.name != "nt":
                return self._send(200, {"error": "Seletor disponível no Windows."})
            try:
                codigo = (
                    "import tkinter as t; from tkinter import filedialog; "
                    "r=t.Tk(); r.withdraw(); r.attributes('-topmost', True); "
                    "print(filedialog.askdirectory(title='Selecionar pasta do projeto')); r.destroy()"
                )
                resultado = subprocess.run([sys.executable, "-X", "utf8", "-c", codigo], capture_output=True,
                                           text=True, encoding="utf-8", timeout=300)
                if resultado.returncode:
                    return self._send(200, {"error": "Não foi possível abrir o seletor."})
                return self._send(200, {"pasta": resultado.stdout.strip()})
            except (OSError, subprocess.TimeoutExpired):
                return self._send(200, {"error": "Seletor indisponível."})
        return _post_ui(self)
    G["H"].do_POST = do_POST_ui

    UI2026 = _strix_asset("ui2026.html")
    G["PAGE"] = G["PAGE"].replace("</body>", UI2026 + "</body>")

    return True


