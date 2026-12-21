"""Testa limites e revisão persistente sem chamar uma API."""
import runpy
from pathlib import Path

root = Path(__file__).resolve().parents[1]
ns = runpy.run_path(str(root / "strix-code.py"), run_name="test")
g = ns["main"].__globals__
g["say"] = lambda *a: None
g["contar"] = lambda *a: None
g["EFFORT_CFG"]["mode"] = "persistente"
responses = iter([
    {"role": "assistant", "content": "Primeira versão"},
    {"role": "assistant", "content": '{"complete":false,"feedback":"Revise o detalhe"}'},
    {"role": "assistant", "content": "Versão revisada"},
    {"role": "assistant", "content": '{"complete":true,"feedback":"OK"}'},
])
g["chat"] = lambda *a: (next(responses), 1)
messages = [{"role": "user", "content": "Faça o projeto"}]
result, exhausted = g["loop"](messages, ["ler_arquivo"], "test", "", 25, g["BIG"])
assert result == "Versão revisada" and not exhausted
assert any("Revise o detalhe" in m.get("content", "") for m in messages)
g["EFFORT_CFG"]["mode"] = "baixo"
g["chat"] = lambda *a: ({"role": "assistant", "tool_calls": [
    {"id": "x", "function": {"name": "ler_arquivo", "arguments": "{}"}}
]}, 0)
g["run_tool"] = lambda *a: "OK"
_, exhausted = g["loop"]([], ["ler_arquivo"], "test", "", 25, g["BIG"])
assert exhausted
print("OK: revisão persistente e limite baixo.")
