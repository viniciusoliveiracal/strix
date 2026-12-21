"""Gestão de projetos e ferramentas de arquivo."""

def install_projects(g):
    root = g["_STRIX_ROOT"]
    protected_names = {
        "strix-code.py", "strix-code.py.bak", "strix_modules", "strix_assets",
        "strix-code.env", ".env", "venv", ".venv", "tests", "patch.py"
    }

    def protected(path):
        try:
            p = Path(path).resolve()
            rel = p.relative_to(root)
            return not rel.parts or rel.parts[0].lower() in protected_names
        except ValueError:
            return False
        except (OSError, RuntimeError):
            return True

    g["_strix_protected"] = protected
    projects = g.get("PROJS", {})
    active = projects.get("projs", {}).get(projects.get("active"))
    if active and Path(active["pasta"]).is_dir():
        os.chdir(active["pasta"])

    def project_root():
        projects = g.get("PROJS", {})
        current = projects.get("projs", {}).get(projects.get("active"))
        if not current:
            raise ValueError("Selecione um projeto antes de alterar arquivos.")
        return Path(current["pasta"] if current else os.getcwd()).resolve()

    def project_path(path):
        base = project_root()
        p = Path(path).expanduser()
        p = (p if p.is_absolute() else base / p).resolve()
        p.relative_to(base)
        if protected(p):
            raise ValueError("Código do próprio Strix protegido.")
        return p

    rename = g["T"]("renomear_arquivo",
        "Renomeia um arquivo do projeto, inclusive sua extensão. Confirme antes de executar.",
        {"caminho": g["S"], "novo_nome": g["S"]}, ["caminho", "novo_nome"])
    g["TOOLS"]["renomear_arquivo"] = rename
    g["BIG_TOOLS"].append("renomear_arquivo")
    g["G_ESCRITA"].append("renomear_arquivo")
    previous = g["run_tool"]

    def run_project_tool(name, args):
        try:
            if name == "renomear_arquivo":
                source = project_path(args["caminho"])
                new_name = args["novo_nome"].strip()
                if not new_name or Path(new_name).name != new_name or "/" in new_name or "\\" in new_name or new_name in (".", ".."):
                    return "Erro: informe apenas o novo nome do arquivo."
                target = project_path(source.with_name(new_name))
                if not source.is_file() or target.exists():
                    return "Erro: origem inexistente ou destino já existe."
                if not g["ask"](f"Renomear {source} para {target}?", forcar=True):
                    return "Usuário recusou."
                source.rename(target)
                return f"OK: renomeado para {target}"
            if name in ("escrever_arquivo", "editar_arquivo"):
                path = project_path(args["caminho"])
                args = dict(args, caminho=str(path))
                result = previous(name, args)
                if isinstance(result, str) and result.startswith("OK"):
                    if not path.is_file():
                        return "Erro: arquivo não encontrado após a gravação."
                    return f"OK: arquivo gravado em {path}"
                return result
            if name == "rodar_comando":
                base = project_root()
                if base == root or base in root.parents or root in base.parents:
                    return "Erro: comandos do agente bloqueados nesta pasta para proteger o Strix."
            return previous(name, args)
        except (OSError, ValueError, KeyError, RuntimeError) as e:
            return f"Erro: {e}"

    g["run_tool"] = run_project_tool
    old_prompt = g["system_prompt"]
    def project_prompt():
        return old_prompt() + (
            "\nQuando o usuário pedir alterações, use editar_arquivo ou escrever_arquivo e confira o resultado. "
            "Para mudar nome ou extensão use renomear_arquivo. Só informe que alterou após receber OK da ferramenta. "
            "O código do próprio Strix é protegido. Trabalhe na pasta do projeto selecionado."
        )
    g["system_prompt"] = project_prompt

    handler = g["H"]
    old_post = handler.do_POST
    def project_post(self):
        path = urlparse(self.path).path
        if path not in ("/api/projeto/editar", "/api/projeto/delete"):
            return old_post(self)
        b = self._json()
        projects = g["PROJS"]
        pid = b.get("id", "")
        if g["RUNNING"]["on"]:
            return self._send(409, {"error": "Aguarde a tarefa atual terminar."})
        project = projects["projs"].get(pid)
        if not project:
            return self._send(404, {"error": "Projeto não encontrado."})
        if path.endswith("/editar"):
            name = (b.get("nome") or "").strip()
            folder = Path(b.get("pasta") or project["pasta"]).expanduser().resolve()
            if not name or not folder.is_dir():
                return self._send(400, {"error": "Informe um nome e uma pasta existente."})
            project.update(nome=name[:60], pasta=str(folder))
        else:
            del projects["projs"][pid]
            if projects["active"] == pid:
                projects["active"] = next(iter(projects["projs"]), None)
        active = projects["projs"].get(projects["active"])
        if active:
            try:
                os.chdir(active["pasta"])
            except OSError as e:
                return self._send(400, {"error": str(e)})
        dest = g["MEM_DIR"] / "projetos.json"
        dest.parent.mkdir(parents=True, exist_ok=True)
        g["escrita_atomica"](dest, json.dumps(projects, ensure_ascii=False))
        if not active or (path.endswith("/delete") and g["CONVS"]["active"] and
                          g["CONVS"]["convs"].get(g["CONVS"]["active"], {}).get("projeto") == pid):
            candidates = [c for c in g["CONVS"]["convs"].values()
                          if active and c.get("projeto") == active["id"]]
            if candidates:
                c = max(candidates, key=lambda x: x["atualizado"])
                g["CONVS"]["active"] = c["id"]
                g["MESSAGES"][:] = c["msgs"]
            else:
                g["CONVS"]["active"] = None
                g["MESSAGES"][:] = [{"role": "system", "content": g["system_prompt"]()}]
        return self._send(200, {"ok": True})
    handler.do_POST = project_post
    g["PAGE"] = g["PAGE"].replace("</body>", g["_strix_asset"]("projects.html") + "</body>")
