#!/usr/bin/env python3
"""Autoteste da conferência de privacidade da devolutiva (só dados inventados).

Uso:
    python autoteste_devolutiva.py
"""
import pathlib
import subprocess
import sys
import tempfile

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from checar_devolutiva import achados  # noqa: E402

for _fluxo in (sys.stdout, sys.stderr):
    try:
        _fluxo.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

CASOS = [
    ("e-mail", "fulano@exemplo.com", ["email"]),
    ("caminho do Windows", r"C:\Users\fulano\Vendas.pbip", ["caminho"]),
    ("caminho com barra comum", "abra D:/clientes/x.pbix", ["caminho"]),
    ("caminho de rede", r"em \\servidor\pasta\a.xlsx", ["caminho"]),
    ("caminho do Linux", "/home/fulano/x", ["caminho"]),
    ("valor em real", "o cartão mostrou R$ 1.234,56", ["valor"]),
    ("valor em dólar sem espaço", "deu $848 na loja", ["valor"]),
    ("valor em euro", "€ 12 mil", ["valor"]),
    ("formato, geometria e versão passam", 'formato "US$" #,0 em 600×456, versão 2.19.0', []),
    ("endereço da web e marcação passam", "ver https://exemplo.com/a e `<svg/>`, 50% e p. 3", []),
    ("DAX genérico passa", "CALCULATE ( [Medida], 'Tabela'[Coluna] = \"x\" )", []),
]


def main():
    falhas = 0
    for nome, texto, esperado in CASOS:
        tipos = [t for _, t, _ in achados(texto)]
        ok = tipos == esperado
        falhas += not ok
        print(f"{'OK   ' if ok else 'FALHA'}  {nome}" + ("" if ok else f": {tipos}"))
    linha = achados("a\nb fulano@exemplo.com")
    ok = linha == [(2, "email", "fulano@exemplo.com")]
    falhas += not ok
    print(f"{'OK   ' if ok else 'FALHA'}  linha e trecho" + ("" if ok else f": {linha}"))
    with tempfile.TemporaryDirectory() as pasta:
        limpo, sujo = pathlib.Path(pasta) / "limpo.md", pathlib.Path(pasta) / "sujo.md"
        limpo.write_text("# Devolutiva\nSem lição nova.\n", encoding="utf-8")
        sujo.write_text("\ufeffcontato: fulano@exemplo.com\n", encoding="utf-8")
        for nome, arquivo, saida in (("limpo sai 0", limpo, 0), ("com achado sai 1", sujo, 1),
                                     ("inexistente sai 2", pathlib.Path(pasta) / "nao.md", 2)):
            r = subprocess.run([sys.executable, str(AQUI / "checar_devolutiva.py"), str(arquivo)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            ok = r.returncode == saida
            falhas += not ok
            print(f"{'OK   ' if ok else 'FALHA'}  {nome}" + ("" if ok else f": {r.returncode} {r.stderr}"))
    total = len(CASOS) + 4
    print(f"\n{falhas} falha(s) em {total} casos" if falhas else f"\nAutoteste aprovado: {total} casos")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
