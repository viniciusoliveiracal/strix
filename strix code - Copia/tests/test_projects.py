"""Verifica gravação, renomeação e proteção sem usar APIs externas."""
import os
from pathlib import Path
import runpy
import tempfile

root = Path(__file__).resolve().parents[1]
original_cwd = Path.cwd()
with tempfile.TemporaryDirectory() as temp:
    os.environ["USERPROFILE"] = temp
    os.environ["HOME"] = temp
    try:
        ns = runpy.run_path(str(root / "strix-code.py"), run_name="test")
        g = ns["main"].__globals__
        g["install_plus"](g)
        project = Path(temp) / "project"
        project.mkdir()
        pid = g["PROJS"]["active"]
        g["PROJS"]["projs"][pid]["pasta"] = str(project)
        g["install_projects"](g)
        g["install_security"](g)
        g["ask"] = lambda *a, **kw: True
        tool = g["run_tool"]
        assert tool("escrever_arquivo", {"caminho": "a.py", "conteudo": "print(1)"}).startswith("OK")
        assert tool("editar_arquivo", {"caminho": "a.py", "antigo": "1", "novo": "2"}).startswith("OK")
        assert (project / "a.py").read_text(encoding="utf-8") == "print(2)"
        assert tool("renomear_arquivo", {"caminho": "a.py", "novo_nome": "a.txt"}).startswith("OK")
        assert (project / "a.txt").is_file()
        assert tool("escrever_arquivo", {"caminho": str(root / "strix-code.py"), "conteudo": "x"}).startswith("Erro")
        print("OK: gravação, edição, extensão e proteção.")
    finally:
        os.chdir(original_cwd)
