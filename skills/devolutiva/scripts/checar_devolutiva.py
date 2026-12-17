#!/usr/bin/env python3
"""Procura dado sensível na devolutiva antes de o aluno revisar: e-mail, caminho de arquivo e valor.

Uso:
    python checar_devolutiva.py devolutiva-AAAA-MM-DD.md

Sai com 0 sem achado, 1 com achado e 2 se não conseguir ler. Nome de empresa ou de pessoa
o script NÃO detecta: isso é releitura de quem escreve e revisão do aluno.
"""
import pathlib
import re
import sys

# o caminho segue pelos espaços até aspas, crase, parêntese ou fim da linha: melhor acusar demais
_RESTO = r"""[^"'`<>|\n)\]]*"""
CAMINHOS = (
    r"(?<![\w])[A-Za-z]:[\\/]" + _RESTO,
    r"\\\\[\w.?-]+\\" + _RESTO,
    r"(?<![\w./])/(?:mnt/)?[a-z]/" + _RESTO,
    r"(?<![\w])(?:\.\.?[\\/])*/?(?:home|Users)[\\/]" + _RESTO,
    r"(?:[\w.-]+\\){2,}[\w.-]+",
    r"(?:[\w.-]+/){2,}[\w .-]+\.(?:xlsx|xlsm|xls|csv|pbix|pbip|pdf|docx|accdb)\b",
    r"https?://[\w.-]*(?:sharepoint|onedrive)[^\s\"'`)]*",
)
_NUM = r"[-(]?\s?\d[\d.,]*"
VALORES = (
    r"(?:R\$|US\$|\$|€|£|\b(?:BRL|USD|EUR)\b)\s?" + _NUM,
    r"(?<![\w.,])(?:\d{1,3}(?:\.\d{3})+|\d{4,}),\d{2}(?![\d%])",
    r"(?<![\w.,])\d[\d.,]*\s(?:mil\b|milh(?:ão|ões)|bilh(?:ão|ões)|reais\b|dólares\b|euros\b)",
)

PADROES = (
    ("email", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("caminho", re.compile("|".join(CAMINHOS))),
    ("valor", re.compile("|".join(VALORES))),
)


def achados(texto):
    """[(linha, tipo, trecho)] na ordem em que aparecem."""
    saida = []
    for numero, linha in enumerate(texto.lstrip("\ufeff").splitlines(), 1):
        da_linha = [(m.start(), numero, tipo, m[0].rstrip()) for tipo, padrao in PADROES for m in padrao.finditer(linha)]
        saida += [item[1:] for item in sorted(da_linha)]
    return saida


RAIZ_DO_PLUGIN = pathlib.Path(__file__).resolve().parents[3]
CITADAS = re.compile(r"\s*-\s*\*\*(?:Já coberto\?|Onde entra no plugin):\*\*")


def referencias_inexistentes(texto, raiz=RAIZ_DO_PLUGIN):
    """[(linha, tipo, trecho)] de arquivos e referências que "Já coberto?" e "Onde entra no plugin" citam e que não
    existem no plugin. Quem escreve de memória diz "já coberto" sem ter procurado; aqui isso aparece."""
    if not (raiz / "skills").is_dir():  # pasta copiada sozinha: nada a comparar
        return []
    arquivos = [f for f in raiz.rglob("*") if f.is_file() and ".git" not in f.parts]
    nomes = {f.name.lower() for f in arquivos}
    radicais = {f.stem.lower() for f in arquivos}
    saida = []
    for numero, linha in enumerate(texto.lstrip("\ufeff").splitlines(), 1):
        if not CITADAS.match(linha):
            continue
        for m in re.finditer(r"[\w.-]+\.(?:md|py|ps1|psm1|json|cjs)\b", linha):
            if m[0].lower() not in nomes:
                saida.append((numero, "referência inexistente no plugin", m[0]))
        for m in re.finditer(r"refer[êe]ncias?\s+`?([a-z0-9_]+(?:-[a-z0-9_]+)+(?:`?\s*(?:,|e)\s*`?[a-z0-9_]+(?:-[a-z0-9_]+)+)*)", linha, re.I):
            for token in re.findall(r"[a-z0-9_]+(?:-[a-z0-9_]+)+", m[1].lower()):
                if not any(r == token or r.startswith(token) for r in radicais):
                    saida.append((numero, "referência inexistente no plugin", token))
    return saida


def main():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        texto = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as erro:
        print(f"Não foi possível ler: {erro}", file=sys.stderr)
        return 3
    lista = sorted(achados(texto) + referencias_inexistentes(texto))
    for numero, tipo, trecho in lista:
        print(f"linha {numero}: {tipo}: {trecho}")
    print(f"{len(lista)} achado(s): corrija e rode de novo." if lista else
          "Nenhum e-mail, caminho, valor nem referência inexistente. Releia atrás de nomes e de números do negócio.")
    return 1 if lista else 0


if __name__ == "__main__":
    sys.exit(main())
