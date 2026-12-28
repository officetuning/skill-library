#!/usr/bin/env python3
"""Autoteste de bandeiras.py e do índice, sem rede (roda no CI)."""
import collections
import csv
import pathlib
import subprocess
import sys
import tempfile
import urllib.error

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bandeiras as b  # noqa: E402

for s in (sys.stdout, sys.stderr):
    s.reconfigure(encoding="utf-8")
feitos = 0


def conferir(nome, condicao):
    global feitos
    feitos += 1
    if not condicao:
        print("FALHOU:", nome)
        sys.exit(1)


UFS = "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO".split()
regs, muns = b.ler("bandeiras.csv"), b.ler("municipios.csv")
pngs = {p.stem: p for p in (b.BASE / "png").glob("*.png")}
conferir("27 estados", sorted(r["Código"][3:] for r in regs if r["Tipo"] == "estado") == UFS)
conferir("todos os países da ISO", sum(r["Tipo"] == "pais" and len(r["Código"]) == 2 and r["Código"] != "XK" for r in regs) == 249)
conferir("código único", len({r["Código"] for r in regs}) == len(regs))
conferir("licença livre", all(r["Licença"] in b.LIVRES for r in regs) and all(r["Licença"] in b.LIVRES for r in muns if r["Arquivo"]))
conferir("nome nos três idiomas", all(r["Português"] and r["Inglês"] and r["Espanhol"] and r["Página"] for r in regs))
conferir("PNG para cada linha", {r["Código"] for r in regs} <= set(pngs))
conferir("municípios do IBGE", len(muns) == 5571 and len({r["Código"] for r in muns}) == 5571 and {r["UF"] for r in muns} == set(UFS))
arquivos = collections.Counter(r["Arquivo"] for r in muns if r["Arquivo"])
oficiais = {r["Arquivo"] for r in regs}
conferir("município não leva a bandeira do estado nem do país", not [r for r in muns if r["Arquivo"] in oficiais and r["UF"] != "DF"])
conferir("nenhum arquivo em dois municípios", max(arquivos.values()) == 1)
capitais = [r for r in muns if r["Código"] in pngs]
conferir("capitais prontas", len(capitais) == len({r["UF"] for r in capitais}) >= 26)
for p in pngs.values():
    d = p.read_bytes()
    conferir(f"PNG 120×80 leve: {p.name}", d[:8] == b"\x89PNG\r\n\x1a\n" and d[16:24] == bytes([0, 0, 0, 120, 0, 0, 0, 80]) and len(d) < 12000)

for tipo in ("pais", "estado"):
    dup = {k: list(v) for k, v in b.indice(tipo).items() if len(v) > 1}
    conferir(f"nome leva a um só código ({tipo}): {dup}", not dup)
i = b.indice()
for nome, cod in (("quênia", "KE"), ("KENYA", "KE"), ("Holanda", "NL"), ("EUA", "US"), ("inglaterra", "GB-ENG"), ("são paulo", "BR-SP"), ("BRA", "BR")):
    conferir(f"acha {nome}", list(i[b.chave(nome)]) == [cod])
conferir("PA é ambíguo sem o tipo", set(i[b.chave("PA")]) == {"PA", "BR-PA"})
m = b.indice("municipio")
conferir("município por código, nome com UF e nome", all(list(m[b.chave(x)]) == ["3550308"] for x in ("3550308", "São Paulo/SP", "sao paulo")))

with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t)
    linhas, faltas = b.gerar(t / "a", ["Quênia", "Brasil", "Brasil", "Atlântida", "PA"])
    conferir("gera, tira repetido e lista o que falta", len(linhas) == 2 and [f[0] for f in faltas] == ["Atlântida", "PA"])
    with open(t / "a" / "Bandeiras.csv", encoding="utf-8-sig", newline="") as f:
        l = list(csv.DictReader(f, delimiter=";"))
    conferir("imagem em texto cabe no Power BI", all(r["Bandeira"].startswith("data:image/png;base64,") and len(r["Bandeira"]) < b.LIMITE for r in l))
    conferir("fontes e prévia", (t / "a" / "Fontes.csv").exists() and "KE.png" in (t / "a" / "previa.html").read_text(encoding="utf-8"))
    conferir("endereço da miniatura", b.endereco("Bandeira de Capela, AL.png", 800).endswith("/thumb/5/56/Bandeira_de_Capela%2C_AL.png/250px-Bandeira_de_Capela%2C_AL.png"))
    pedidos = []

    def recusa(pedido, timeout):
        pedidos.append(pedido)
        raise urllib.error.HTTPError(pedido.full_url, 429, "does not comply with our robot policy", {}, None)
    b.urllib.request.urlopen, original = recusa, b.urllib.request.urlopen
    fora = [r["Código"] for r in muns if r["Arquivo"] and r["Código"] not in pngs][:4]
    faltas = b.gerar(t / "r", fora, "municipio")[1]
    b.urllib.request.urlopen = original
    conferir("recusado pelo Wikimedia, para de pedir e avisa", len(faltas) == 4 and len(pedidos) <= 3 and all(b.AVISO in f[1] for f in faltas))
    conferir("capital sem rede", len(b.gerar(t / "b", ["São Paulo/SP"], "municipio")[0]) == 1)
    rep = next(r["Município"] for r in muns if len(m[b.chave(r["Município"])]) > 1)
    conferir("nome repetido pede a UF", "Diga a UF" in b.gerar(t / "c", [rep], "municipio")[1][0][1])
    (t / "x.csv").write_text("País;V\nChile;1\nPeru;2\n", encoding="utf-8")
    cmd = [sys.executable, str(pathlib.Path(b.__file__)), str(t / "d"), "--arquivo", str(t / "x.csv"), "--coluna"]
    conferir("linha de comando", subprocess.run(cmd + ["País"], capture_output=True).returncode == 0)
    conferir("coluna errada", subprocess.run(cmd + ["Nada"], capture_output=True).returncode == 2)
print(f"OK: {feitos} conferências")
