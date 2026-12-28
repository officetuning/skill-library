#!/usr/bin/env python3
"""Autoteste do banco de medidas para analogias (sem rede, roda no CI)."""
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import analogias as a  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
b = a.ler()
base = {u for u, _ in a.UNIDADES.values()}
for r in b:
    assert r["valor"] > 0 and r["Unidade"] in base and r["Verificado em"], r
    assert r["Precisão"] in ("exato", "aproximado", "calculado", "varia", "convenção"), r
    assert r["Fonte"].startswith("https://") or r["Fonte"] in ("cálculo", "definição", "convenção"), r
assert len({(r["Assunto"], r["Medida"]) for r in b}) == len(b), "item repetido"
s = a.sugerir(250000, "pessoas")
assert any(r["Assunto"] == "Maracanã" and round(v, 2) == 3.17 for v, r in s) and 1 <= s[0][0] <= 20
assert a.sugerir(804, "km", "distância")[0][0] == 2.0
assert round(a.sugerir(9.8e6, "litros")[0][0], 2) == 3.92
assert [a.do_texto(t) for t in ("250.000", "1.250.000,5", "2,5", "2.5", "0.300", "250000")] == [250000, 1250000.5, 2.5, 2.5, .3, 250000]
for ruim in ((1, "xx"), (0, "m")):
    try:
        a.sugerir(*ruim)
        raise SystemExit(f"FALHOU: aceitou {ruim}")
    except ValueError:
        pass
c = [sys.executable, a.__file__]
assert subprocess.run(c + ["2,5", "km"], capture_output=True).returncode == 0
assert subprocess.run(c + ["2,5", "xx"], capture_output=True).returncode == 2
print(f"OK: {len(b)} medidas")
