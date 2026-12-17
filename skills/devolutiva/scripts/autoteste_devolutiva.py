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
from checar_devolutiva import achados, referencias_inexistentes  # noqa: E402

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


# (nome, texto, tipo, o que o trecho acusado precisa conter)
INTEIROS = [
    ("nome com espaço sai inteiro", r'"C:\Users\Maria Silva\Documents\x.pbix"', "caminho", r"Silva\Documents\x.pbix"),
    ("pasta com nome de empresa", r"C:\Users\fulano\OneDrive - Acme Ltda\v.xlsx", "caminho", "Acme Ltda"),
    ("Git Bash", "/c/Users/fulano/x", "caminho", "fulano"),
    ("WSL", "em /mnt/c/Users/fulano", "caminho", "fulano"),
    ("relativo com Users", r"..\Users\fulano\x", "caminho", "fulano"),
    ("relativo de dados", r"Dados\Clientes\Acme\vendas.xlsx", "caminho", "Acme"),
    ("relativo com barra comum", "Dados/Clientes/Acme/vendas.xlsx", "caminho", "Acme"),
    ("SharePoint", "https://empresa-acme.sharepoint.com/sites/x", "caminho", "empresa-acme"),
    ("negativo", "R$ -1.234", "valor", "1.234"),
    ("contábil", "R$ (1.234)", "valor", "1.234"),
    ("sem símbolo", "Erro: valor 1.234.567,89 fora do intervalo", "valor", "1.234.567,89"),
    ("sem milhar", "Valor: 1234567,89", "valor", "1234567,89"),
    ("sigla", "BRL 1.234,56 e USD 1,000", "valor", "1.234,56"),
    ("por extenso", "faltaram 1,2 milhão", "valor", "1,2"),
    ("reais", "são 350 reais", "valor", "350"),
]
PASSAM = ["skills/bi-qa-documentacao/scripts/gerar_manual.py", "1920×1080 no Desktop 2.160.1233.0, 14 de 14 páginas",
          "margem de 41,9% e fonte 10,5", "ver https://github.com/officetuning/skill-library"]


def main():
    falhas = 0
    for nome, texto, tipo, dentro in INTEIROS:
        r = achados(texto)
        ok = any(t == tipo and dentro in trecho for _, t, trecho in r)
        falhas += not ok
        print(f"{'OK   ' if ok else 'FALHA'}  {nome}" + ("" if ok else f": {r}"))
    for texto in PASSAM:
        r = achados(texto)
        falhas += bool(r)
        print(f"{'FALHA' if r else 'OK   '}  passa: {texto[:40]}" + (f": {r}" if r else ""))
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
                                     ("inexistente sai 3, não o 2 do Python", pathlib.Path(pasta) / "nao.md", 3)):
            r = subprocess.run([sys.executable, str(AQUI / "checar_devolutiva.py"), str(arquivo)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            ok = r.returncode == saida
            falhas += not ok
            print(f"{'OK   ' if ok else 'FALHA'}  {nome}" + ("" if ok else f": {r.returncode} {r.stderr}"))
    extras = 0
    with tempfile.TemporaryDirectory() as pasta:
        raiz = pathlib.Path(pasta) / "plugin"
        (raiz / "skills/x/references").mkdir(parents=True)
        (raiz / "skills/x/references/real-doc.md").write_text("x", encoding="utf-8")
        (raiz / "skills/x/scripts").mkdir()
        (raiz / "skills/x/scripts/real.py").write_text("x", encoding="utf-8")

        def refs(texto, pasta_raiz=raiz):
            return [trecho for _, _, trecho in referencias_inexistentes(texto, pasta_raiz)]
        for nome, texto, esperado in (
                ("arquivo que existe passa", "- **Já coberto?:** sim, em real.py", []),
                ("arquivo que não existe é acusado", "- **Já coberto?:** sim, em fantasma.md", ["fantasma.md"]),
                ("referência por nome sem extensão, existente, passa", "- **Onde entra no plugin:** referência real-doc", []),
                ("referência por nome inexistente é acusada", "- **Onde entra no plugin:** referências real-doc e outra-coisa", ["outra-coisa"]),
                ("outras linhas não são conferidas", "- **O que aconteceu:** abri fantasma.md e perdi tempo", []),
                ("pasta sem skills não confere", "- **Já coberto?:** sim, em fantasma.md", None)):
            r = refs(texto, pasta_raiz=raiz if esperado is not None else pathlib.Path(pasta) / "sozinha")
            ok = r == (esperado or [])
            falhas += not ok
            extras += 1
            print(f"{'OK   ' if ok else 'FALHA'}  referências: {nome}" + ("" if ok else f": {r}"))
        log = pathlib.Path(pasta) / ".codex" / "sessao.jsonl"
        log.parent.mkdir()
        log.write_text("\n".join([
            "x" * 7000 + " auditar_visuais.py skills/criar-relatorio/SKILL.md",
            "ler skills/criar-relatorio/SKILL.md",
            'cmd: python skills/bi-qa-documentacao/scripts/auditar_visuais.py "R"',
            "texto que só cita regua.py sem rodar",
            "python skills/criar-relatorio/scripts/regua.py paginas",
        ]), encoding="utf-8")
        r = subprocess.run([sys.executable, str(AQUI / "resumo_sessao.py"), str(log)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        saida = r.stdout
        for nome, condicao in (
                ("saída 0", r.returncode == 0),
                ("identifica o Codex pelo caminho", "Codex CLI" in saida),
                ("leitura de skill contada uma vez (a linha enorme não conta)", "leitura   criar-relatorio" in saida and "1 linhas" in saida.split("criar-relatorio")[1][:60]),
                ("execução do auditor contada", "execução  auditar_visuais.py" in saida),
                ("execução da régua contada uma vez (citar sem rodar não conta)", "execução  regua.py" in saida and "1 linhas" in saida.split("regua.py")[1][:60]),
                ("não imprime o conteúdo do registro", "texto que só cita" not in saida)):
            falhas += not condicao
            extras += 1
            print(f"{'OK   ' if condicao else 'FALHA'}  resumo da sessão: {nome}" + ("" if condicao else f": {saida}"))
    total = len(CASOS) + len(INTEIROS) + len(PASSAM) + 4 + extras
    print(f"\n{falhas} falha(s) em {total} casos" if falhas else f"\nAutoteste aprovado: {total} casos")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
