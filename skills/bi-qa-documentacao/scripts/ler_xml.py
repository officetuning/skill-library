# -*- coding: utf-8 -*-
"""Lê a resposta XMLA de um EVALUATE (arquivo JSON gerado por consulta_motor.ps1) e devolve linhas.

Uso:  python ler_xml.py resposta.json q1        -> imprime as linhas de q1 como JSON
      from ler_xml import linhas, carregar      -> carregar(caminho) = {"q1": [ {coluna: valor} ], ...}

Valores vêm como texto, crus (sem strip). BLANK() vem como "" ou como coluna ausente.
Se a consulta falhou, a lista vem vazia: use erro(xml) para ler a mensagem do motor."""
import html, json, re, sys
import xml.etree.ElementTree as ET


def _decodifica(tag):
    return re.sub(r"_x([0-9A-Fa-f]{4})_", lambda m: chr(int(m.group(1), 16)), tag)


def linhas(xml):
    raiz = ET.fromstring(xml)
    saida = []
    for el in raiz.iter():
        if el.tag.endswith("}row"):
            r = {}
            for c in el:
                nome = _decodifica(c.tag.split("}")[1])
                m = re.match(r"^(.*)\[(.*)\]$", nome)          # SELECTCOLUMNS devolve "Nome"; EVALUATE 'T' devolve "T[Coluna]"
                r[m.group(2) if m else nome] = c.text if c.text is not None else ""
            saida.append(r)
    return saida


def erro(xml):
    achados = re.findall(r'Description="(.*?)"', xml)
    return html.unescape(achados[0]) if achados else None


def carregar(caminho):
    j = json.load(open(caminho, encoding="utf-8-sig"))
    return {k: linhas(v) for k, v in j.items() if k != "refresh"}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # redirecionado no Windows, o padrão é cp1252
    dados = carregar(sys.argv[1])
    print(json.dumps(dados[sys.argv[2]] if len(sys.argv) > 2 else dados, ensure_ascii=False, indent=1))
