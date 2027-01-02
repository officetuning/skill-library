#!/usr/bin/env python3
"""Autoteste de lugar_3d.py e do molde do visual, sem rede e sem Power BI (roda no CI)."""
import base64
import csv
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import zlib

AQUI = pathlib.Path(__file__).resolve().parent
for s in (sys.stdout, sys.stderr):
    s.reconfigure(encoding="utf-8", errors="replace")
falhas, feitos = [], 0


def conferir(nome, condicao, detalhe=""):
    global feitos
    feitos += 1
    if not condicao:
        falhas.append(nome)
        print("FALHOU:", nome, str(detalhe)[-400:])


def rodar(pasta, linhas, *args, cabecalho="Endereço,Rua,Vão,Nível"):
    pasta.mkdir()
    (pasta / "e.csv").write_text("\n".join([cabecalho, *linhas]) + "\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(AQUI / "lugar_3d.py"), str(pasta / "e.csv"), "--saida", str(pasta / "s"), *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr, pasta / "s"


def tabela(caminho):
    with open(caminho, encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def grade(ruas, vaos, niveis):
    return [f"{r}-{v:02d}-{n},Rua {r},{v},{n}" for r in ruas for v in range(1, vaos + 1) for n in range(1, niveis + 1)]


with tempfile.TemporaryDirectory() as t:
    T = pathlib.Path(t)
    codigo, texto, s = rodar(T / "a", grade("ABCD", 12, 3) + ["A-01-1,Rua A,1,1"], "--nome", "Armazém d'Água")
    conferir("144 endereços e um repetido: grava", codigo == 0 and "144 endereços em 4 fileira(s)" in texto, texto)
    pecas, celula = tabela(s / "Peças do Lugar.csv"), tabela(s / "Desenho do Lugar.csv")
    conferir("uma peça por endereço, sem repetir", len(pecas) == 145 and len({p[1] for p in pecas}) == 145)
    conferir("código só com algarismos, três por letra", all(re.fullmatch(r"\d{66}", p[1]) for p in pecas[1:]))
    pacote = json.loads(celula[1][0])
    conferir("o desenho cabe na célula do modelo", len(celula) == 2 and len(celula[1][0]) <= 32766)
    dados = pacote["data"]
    ifc = zlib.decompress(base64.urlsafe_b64decode(dados + "=" * (-len(dados) % 4)), -15).decode("ascii")
    conferir("a célula guarda o mesmo desenho do arquivo", ifc == (s / "lugar.ifc").read_text(encoding="ascii"))
    linhas = dict(re.findall(r"^#(\d+)=(.+);$", ifc, re.M))
    citadas = {n for corpo in linhas.values() for n in re.findall(r"#(\d+)", corpo)}
    conferir("toda referência do desenho existe", citadas <= set(linhas), sorted(citadas - set(linhas))[:5])
    conferir("nenhuma linha aponta para si ou para a frente",
             all(int(n) < int(k) for k, corpo in linhas.items() for n in re.findall(r"#(\d+)", corpo)))
    guids = re.findall(r"^#\d+=IFC\w+\('([0-9A-Za-z_$]{22})'", ifc, re.M)
    conferir("nenhum código IFC repetido", len(guids) == len(set(guids)) and len(guids) > 144)
    doletras = {"".join(chr(int(p[1][i:i + 3])) for i in range(0, 66, 3)): p[0] for p in pecas[1:]}
    nomes = dict(re.findall(r"IFCBUILDINGELEMENTPROXY\('(.{22})',#\d+,'([^']*)'", ifc))
    conferir("cada código leva à caixa do seu endereço", all(nomes.get(c) == e for c, e in doletras.items()))
    conferir("aspa e acento do nome não quebram o arquivo", "'Armazem d''Agua'" in ifc)

    _, _, s2 = rodar(T / "b", grade("ABCD", 12, 3) + ["E-01-1,Rua E,1,1"])
    conferir("endereço novo não muda o código dos outros", dict(map(tuple, pecas[1:])).items() <= dict(map(tuple, tabela(s2 / "Peças do Lugar.csv")[1:])).items())
    codigo, texto, s3 = rodar(T / "c", ["12;Norte;1", "14;Norte;2"], "--endereco", "Vaga", "--rua", "Fila", "--vao", "Número",
                              cabecalho="Vaga;Fila;Número")
    conferir("outros nomes, ponto e vírgula e sem altura", codigo == 0 and "2 endereços" in texto, texto)
    for k, (nome, ls, args, msg) in enumerate((
            ("coluna ausente", ["1,2"], ["--rua", "Ala"], "faltam colunas"),
            ("posição que não é número", ["A1,A,x,1"], [], "números inteiros"),
            ("posição zero", ["A1,A,0,1"], [], "começam em 1"),
            ("linha curta", ["A1,A"], [], "números inteiros"),
            ("dois endereços no mesmo lugar", ["A1,A,1,1", "A2,A,1,1"], [], "no mesmo lugar"),
            ("um endereço em dois lugares", ["A1,A,1,1", "A1,A,2,1"], [], "em dois lugares"),
            ("planilha vazia", [], [], "nenhum endereço"),
            ("lugar grande demais", grade("ABCDEFGH", 25, 3), [], "--sem-estrutura"))):
        codigo, texto, pasta = rodar(T / f"r{k}", ls, *args)
        conferir(f"{nome}: explica e não grava", codigo == 1 and msg in texto and "Traceback" not in texto and not pasta.exists(), texto)
    codigo, texto, _ = rodar(T / "alto", grade("AB", 3, 5))
    conferir("muitos níveis com duas fileiras: avisa", codigo == 0 and "esconder as de trás" in texto, texto)

molde = json.loads((AQUI.parent / "references/modelos/lugar-3d.json").read_text(encoding="utf-8"))
conferir("molde: visual e papéis certos", molde["visual"]["visualType"] == "ifcviewer"
         and set(molde["visual"]["query"]["queryState"]) == {"IfcChunks", "Ids"})
print(f"{'FALHOU' if falhas else 'Aprovado'}: {feitos - len(falhas)} de {feitos}")
sys.exit(1 if falhas else 0)
