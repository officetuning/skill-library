#!/usr/bin/env python3
"""Autoteste de cena.py e icones.py, sem navegador (roda no CI)."""
import pathlib
import re
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import cena  # noqa: E402
import icones  # noqa: E402

feitos = 0


def conferir(nome, condicao):
    global feitos
    feitos += 1
    if not condicao:
        print("FALHOU:", nome)
        sys.exit(1)


def cadeias(dax):
    """Conteúdo das cadeias DAX que entram na data URI."""
    return [m.replace('""', '"') for m in re.findall(r'"((?:[^"]|"")*)"', dax.split("RETURN", 1)[1])]


tema = cena.Tema("#7548d6", "#132845")
for sujeito in cena.SUJEITOS:
    for cenario in cena.CENARIOS:
        c = cena.Cena('Peso & <entrega> "100%" #1', "Subtítulo 50% #2", "Chamada", "legenda", "[Medida]", sujeito, cenario,
                      nota='FORMAT ( [N], "0" ) & " itens"', exemplo=1.364, exemplo_nota="<x> & y")
        cena.conferir(c, tema)
        conferir(f"xml {sujeito}/{cenario}", True)
        dax = c.dax(tema)
        conferir(f"tamanho {sujeito}/{cenario}", len(dax) < cena.LIMITE_DAX)
        partes = [p for p in cadeias(dax)[1:] if "<" in p and ">" in p]
        conferir(f"sem # solto {sujeito}/{cenario}", not any("#" in p for p in partes))
        conferir(f"sem % solto {sujeito}/{cenario}", not any(re.search(r"%(?![0-9A-F]{2})", p) for p in partes))
        conferir(f"nota escapada {sujeito}", dax.index('"%", "%25"') < dax.index('"&", "&amp;"'))
        conferir(f"estado vazio {sujeito}", "Sem dados para este recorte" in dax and "ISBLANK ( vP )" in dax)

c = cena.Cena("T", "S", "C", "l", "[M]", "caixas")
conferir("degrau some e aparece", cena.Degrau(0.5).previa(0.49) == "0" and cena.Degrau(0.5).previa(0.5) == "1")
conferir("ligado limita a 100%", cena.Ligado(200, 10).previa(2.2) == "210" and cena.Ligado(200).previa(-1) == "0")
conferir("número real acima de 100%", "136,4%" in c.svg(tema, 1.364))
conferir("nada por preencher", "{{" not in c.svg(tema) and "{{" not in c.dax(tema))
ET.fromstring(c.svg(tema, "vazio"))

for ruim in ({"sujeito": "foguete"}, {"sujeito": "caixas", "cenario": "lua"}):
    try:
        cena.Cena("T", "S", "C", "l", "[M]", **ruim)
        conferir("recusa " + str(ruim), False)
    except ValueError:
        conferir("recusa", True)

with tempfile.TemporaryDirectory() as tmp:
    r = cena.exemplo(tmp, foto=False)
    t = (pathlib.Path(tmp) / "medidas.tmdl").read_text(encoding="utf-8")
    conferir("uma imagem e uma leitura por cena", t.count("dataCategory: ImageUrl") == r["cenas"]
             and t.count("measure 'Leitura ") == r["cenas"])
    conferir("folha de prévia", (pathlib.Path(tmp) / "previa.html").read_text(encoding="utf-8").count("<img") == r["cenas"])
    for nome in icones.DESENHOS:
        ET.fromstring(icones.svg(nome, "#123456"))
    conferir("ícones são XML", len(icones.DESENHOS) >= 16)
    for pares, cor in (({"ícone": "moeda"}, "#123456"), ({"a": "nada"}, "#123456"), ({"a": "moeda"}, "red")):
        try:
            icones.gerar(tmp, pares, cor, foto=False)
            conferir("recusa ícone", False)
        except ValueError:
            conferir("recusa ícone", True)

print(f"Autoteste aprovado: {feitos} casos")
