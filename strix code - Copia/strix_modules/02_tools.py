def texto_de_html(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg).*?</\1>", " ", h)
    h = re.sub(r"(?s)<[^>]+>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(h)).strip()


class Extrator(HTMLParser):
    BLOCO = {"p","div","br","li","ul","ol","tr","table","section","article","header","footer","h1","h2","h3","h4","h5","h6","pre","blockquote","hr"}
    PULA = {"script","style","noscript","svg","head","iframe","template"}

    def __init__(self, base=""):
        super().__init__(convert_charrefs=True)
        self.partes, self.links = [], []
        self.pula = 0
        self.base = base
        self._href, self._atxt = None, []

    def handle_starttag(self, tag, attrs):
        if tag in self.PULA:
            self.pula += 1
        if tag in self.BLOCO:
            self.partes.append("\n")
        if tag == "li":
            self.partes.append("- ")
        if tag == "a":
            href = dict(attrs).get("href") or ""
            if href and not href.startswith(("#", "javascript:")):
                self._href, self._atxt = href, []

    def handle_endtag(self, tag):
        if tag in self.PULA:
            self.pula = max(0, self.pula - 1)
        if tag in self.BLOCO:
            self.partes.append("\n")
        if tag == "a" and self._href:
            txt = re.sub(r"\s+", " ", "".join(self._atxt)).strip()
            url = urllib.parse.urljoin(self.base, self._href) if self.base else self._href
            if url.startswith(("http://", "https://")):
                self.links.append((url, txt))
            self._href = None

    def handle_data(self, d):
        if not self.pula:
            self.partes.append(d)
            if self._href is not None:
                self._atxt.append(d)

    def resultado(self):
        linhas = [re.sub(r"[ \t\r\f\v]+", " ", l).strip() for l in "".join(self.partes).split("\n")]
        texto, vaz = [], 0
        for l in linhas:
            if l:
                texto.append(l); vaz = 0
            else:
                vaz += 1
                if vaz == 1 and texto:
                    texto.append("")
        return "\n".join(texto).strip()


def _ddg_post(url, q):
    data = urllib.parse.urlencode({"q": q}).encode()
    req = urllib.request.Request(url, data, {"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read(1_000_000).decode(errors="replace")


def _url_ddg(url):
    url = html.unescape(url)
    u = re.search(r"uddg=([^&]+)", url)
    if u:
        url = urllib.parse.unquote(u.group(1))
    elif url.startswith("//"):
        url = "https:" + url
    return url


def _resultados(pag, classe, pad_sn):
    saida = []
    for m in re.finditer(r'<a\s([^>]*class="' + classe + r'"[^>]*)>(.*?)</a>', pag, re.S):
        href = re.search(r'href="([^"]+)"', m.group(1))
        if not href:
            continue
        sn = re.search(pad_sn, pag[m.end():m.end()+3000], re.S)
        saida.append((texto_de_html(m.group(2)), _url_ddg(href.group(1)), texto_de_html(sn.group(1)) if sn else ""))
        if len(saida) >= 6:
            break
    return saida


def pesquisar_web(q):
    for url, classe, sn in (("https://html.duckduckgo.com/html/", "result__a", r'class="result__snippet"[^>]*>(.*?)</a>'),
                            ("https://lite.duckduckgo.com/lite/", "result-link", r'class="result-snippet"[^>]*>(.*?)</td>')):
        try:
            rs = _resultados(_ddg_post(url, q), classe, sn)
        except Exception:
            continue
        if rs:
            return "\n".join(f"{i+1}. {t}\n   {u}\n   {s}" for i, (t, u, s) in enumerate(rs))
    return "Sem resultados (busca pode ter sido bloqueada)."


def abrir_pagina(url):
    if not url.startswith(("http://", "https://")):
        return "URL inválida."
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        ct = r.headers.get("Content-Type", "")
        if ct and not re.search(r"text/|json|xml|javascript", ct):
            return f"Conteúdo não textual ({ct})."
        raw = r.read(1_500_000).decode(errors="replace")
    ex = Extrator(base=url)
    ex.feed(raw)
    texto = ex.resultado() or texto_de_html(raw)
    vistos, links = set(), []
    for u, t in ex.links:
        if u not in vistos:
            vistos.add(u)
            links.append(f"[{len(links)+1}] {t[:80] or '(sem texto)'} — {u}")
        if len(links) >= 20:
            break
    if links:
        texto += "\n\nLinks:\n" + "\n".join(links)
    return cut(texto)


def _andar(caminho):
    for dirpath, dirs, arquivos in os.walk(Path(caminho or ".")):
        dirs[:] = sorted(d for d in dirs if d not in IGNORAR_DIRS)
        yield Path(dirpath), sorted(arquivos)


def buscar_texto(padrao, caminho=".", glob="*", max_resultados=40):
    try:
        rx = re.compile(padrao, re.I)
    except re.error:
        rx = re.compile(re.escape(padrao), re.I)
    max_resultados = max(1, min(int(max_resultados or 40), 200))
    achados = []
    for dirpath, arquivos in _andar(caminho):
        for nome in arquivos:
            if not fnmatch.fnmatch(nome, glob or "*"):
                continue
            p = dirpath / nome
            try:
                if p.stat().st_size > 1_000_000:
                    continue
                texto = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if "\0" in texto[:4000]:
                continue
            for i, linha in enumerate(texto.splitlines(), 1):
                if rx.search(linha):
                    achados.append(f"{p}:{i}: {linha.strip()[:200]}")
                    if len(achados) >= max_resultados:
                        return "\n".join(achados) + "\n(limite; refine)"
    return "\n".join(achados) or "(sem correspondências)"


def procurar_arquivos(padrao, caminho="."):
    achados = []
    for dirpath, arquivos in _andar(caminho):
        for nome in arquivos:
            if fnmatch.fnmatch(nome, padrao):
                achados.append(str(dirpath / nome))
                if len(achados) >= 200:
                    return "\n".join(achados) + "\n(limite 200)"
    return "\n".join(achados) or "(nenhum arquivo)"


PERIGOS = [r"\brm\s+(-\w+\s+)*-\w*[rf]\w*\s+(/|~|\$HOME)(\s|$)", r"\bmkfs\b", r"\bdd\s+if=", r":\(\)\s*\{", r">\s*/dev/sd", r"\bchmod\s+-R\s+777\s+/(\s|$)", r"\bformat\b\s+[a-z]:", r"\bdel\s+/[sfq]\s", r"\brmdir\s+/s"]


def rodar(comando, timeout=None):
    timeout = max(1, min(int(timeout or CMD_TIMEOUT), 600))
    say(cor(f"$ {comando}", 36))
    if any(re.search(p, comando, re.I) for p in PERIGOS):
        if not ask("Comando DESTRUTIVO. Confirma?", forcar=True):
            return "Usuário recusou (perigoso)."
    if not ask("Rodar?"):
        return "Usuário recusou."
    t0 = time.monotonic()
    kw = {"start_new_session": True} if os.name == "posix" else {}
    p = subprocess.Popen(comando, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", **kw)
    try:
        saida, _ = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(os.getpgid(p.pid), signal.SIGKILL)
        except (OSError, AttributeError):
            p.kill()
        saida, _ = p.communicate()
        return cut(f"(timeout {timeout}s — encerrado)\n{saida}")
    return cut(f"exit={p.returncode} ({time.monotonic()-t0:.1f}s)\n{saida}")


def run_tool(name, a):
    try:
        if name == "listar_dir":
            p = Path(a.get("caminho") or ".")
            itens = sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
            return "\n".join(x.name + ("/" if x.is_dir() else "") for x in itens[:300]) or "(vazio)"
        if name == "ler_arquivo":
            texto = Path(a["caminho"]).read_text(encoding="utf-8", errors="replace")
            ini, n = int(a.get("inicio") or 1), int(a.get("linhas") or 0)
            if ini > 1 or n > 0:
                ls = texto.splitlines()
                fim = ini - 1 + n if n > 0 else len(ls)
                return cut(f"[linhas {ini}-{min(fim,len(ls))} de {len(ls)}]\n" + "\n".join(ls[ini-1:fim]))
            return cut(texto)
        if name == "escrever_arquivo":
            say(cor(prever_diff(a["caminho"], a["conteudo"]), 90))
            if not ask(f"Escrever {a['caminho']}?"):
                return "Usuário recusou."
            escrita_atomica(Path(a["caminho"]), a["conteudo"])
            return "OK"
        if name == "editar_arquivo":
            p = Path(a["caminho"])
            t = p.read_text(encoding="utf-8", errors="replace")
            if t.count(a["antigo"]) != 1:
                return f"Erro: trecho {t.count(a['antigo'])}x (precisa 1)."
            novo = t.replace(a["antigo"], a["novo"], 1)
            say(cor(prever_diff(p, novo), 90))
            if not ask(f"Editar {a['caminho']}?"):
                return "Usuário recusou."
            escrita_atomica(p, novo)
            return "OK"
        if name == "buscar_texto":
            return buscar_texto(a["padrao"], a.get("caminho", "."), a.get("glob", "*"), a.get("max_resultados", 40))
        if name == "procurar_arquivos":
            return procurar_arquivos(a["padrao"], a.get("caminho", "."))
        if name == "rodar_comando":
            return rodar(a["comando"], a.get("timeout"))
        if name == "pesquisar_web":
            return pesquisar_web(a["consulta"])
        if name == "abrir_pagina":
            return abrir_pagina(a["url"])
        if name == "rascunho_anotar":
            with scratch_path().open("a", encoding="utf-8") as f:
                f.write(a["texto"].rstrip() + "\n")
            return "Anotado."
        if name == "rascunho_ler":
            p = scratch_path()
            return cut(p.read_text(encoding="utf-8")) if p.is_file() else "(vazio)"
        if name == "memoria_salvar":
            r = mem_salvar(a["fato"])
            say(cor(f"🧠 {a['fato']}", 35))
            return r
        if name == "memoria_esquecer":
            return mem_esquecer(a["trecho"])
        if name == "memoria_ler":
            return mem_ler() or "(vazia)"
        if name == "agente_listar":
            return painel_texto_simples()
        if name == "agente_criar":
            return agente_criar(a.get("nome"), a.get("funcao"), a.get("ferramentas"), a.get("modelo", ""), a.get("chave_env", ""))
        if name == "agente_demitir":
            return agente_demitir(a.get("nome"))
        if name == "agente_delegar":
            return agente_delegar(a.get("agente"), a.get("tarefa", ""))
        if name == "agente_delegar_varios":
            return agente_delegar_varios(a.get("tarefas"))
        return f"Ferramenta desconhecida: {name}"
    except Cancelado:
        raise
    except Exception as e:
        return f"Erro: {type(e).__name__}: {e}"


def painel_texto_simples():
    d = ag_carregar()
    if not d:
        return "(nenhum agente)"
    return "\n".join(f"- {n}: {a['funcao']} | {a.get('tarefas',0)} tarefas | {ESTADO.get(n,{}).get('status','livre')}" for n, a in d.items())


