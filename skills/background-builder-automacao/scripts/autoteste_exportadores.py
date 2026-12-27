#!/usr/bin/env python3
"""Autoteste dos dois exportadores contra uma página local que imita o Background Builder.

Uso:
    python autoteste_exportadores.py [--navegador msedge|chrome|chromium]

A página falsa tem só o campo da ficha, um campo para o H1 e o botão de exportar, e liga
o campo depois de um atraso, como o site faz em carga lenta. Nada sai da máquina.
Requisitos: "playwright" do Python para o .py e Node com o Playwright do npm para o .cjs;
o exportador sem requisito é pulado e informado. Não prova que a interface do site real
continua igual.
"""
import argparse
import http.server
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.parse

SCRIPTS = pathlib.Path(__file__).resolve().parent

PAGINA = """<!doctype html><meta charset="utf-8"><title>Builder falso</title>
<input type="file" accept=".md,text/markdown">
<input id="h1">
<select hidden><optgroup label="Comercial  ●"><option value="vendas">Vendas</option></optgroup>
<optgroup label="Cidades  ●"><option value="sao-paulo">São Paulo</option></optgroup></select>
<div role="toolbar"><button class="bg-accent">Exportar coleção</button></div>
<script>
const q = new URLSearchParams(location.search);
const atraso = Number(q.get("atraso"));          // ms até ligar o campo; -1 = nunca
if (q.has("semlista")) document.querySelector("select").remove();   // interface mudou
if (q.has("ocupada")) fetch("/pendura");          // a rede nunca fica ociosa
if (atraso >= 0) setTimeout(() => {
  document.querySelector("input[type=file]").addEventListener("change", async (e) => {
    const arquivo = e.target.files[0];
    if (!arquivo) return;
    const bloco = (await arquivo.text()).match(/```json\\s*([\\s\\S]*?)```/);
    const ficha = JSON.parse(bloco[1]), lista = document.querySelector("select");
    document.getElementById("h1").value = ficha.h1;
    // como o Builder: tema que ele não conhece é ignorado sem aviso
    if (lista && [...lista.options].some((x) => x.value === ficha.theme) && !q.has("ignora")) lista.value = ficha.theme;
    fetch("/aplicada");
  });
}, atraso);
document.querySelector("button").addEventListener("click", () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob(["zip falso"]));
  a.download = "colecao.zip";
  a.click();
});
</script>
"""

contagem = {"pagina": 0, "aplicada": 0}
solta = threading.Event()


class Servidor(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        caminho = urllib.parse.urlparse(self.path).path
        if caminho == "/pendura":
            solta.wait(120)
            return
        if caminho == "/aplicada":
            contagem["aplicada"] += 1
        elif caminho == "/":
            contagem["pagina"] += 1
        corpo = PAGINA.encode("utf-8") if caminho == "/" else b""
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *args):
        pass


def disponiveis():
    runners, pulados = {}, []
    if importlib.util.find_spec("playwright"):
        runners[".py"] = [sys.executable, str(SCRIPTS / "exportar-colecao.py")]
    else:
        pulados.append(".py (sem o pacote playwright neste Python)")
    node = shutil.which("node")
    pacote = pathlib.Path.home() / ".bb-automacao" / "node_modules" / "playwright"
    tem = node and (pacote.is_dir() or subprocess.run(
        [node, "-e", "require.resolve('playwright')"], capture_output=True, cwd=SCRIPTS).returncode == 0)
    if tem:
        runners[".cjs"] = [node, str(SCRIPTS / "exportar-colecao.cjs")]
    else:
        pulados.append(".cjs (sem Node ou sem o pacote playwright do npm)")
    return runners, pulados


def main():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    a = argparse.ArgumentParser(description="Autoteste dos exportadores do Background Builder.")
    a.add_argument("--navegador", default="msedge", choices=["msedge", "chrome", "chromium"])
    o = a.parse_args()
    runners, pulados = disponiveis()
    for p in pulados:
        print("PULADO " + p)
    if not runners:
        sys.exit(2)

    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Servidor)
    servidor.daemon_threads = True
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{servidor.server_address[1]}/"
    ambiente = {k: v for k, v in os.environ.items() if k != "PYTHONIOENCODING"}
    ambiente["PYTHONDONTWRITEBYTECODE"] = "1"
    falhas, total = [], 0
    casos = [  # nome, consulta, deve exportar
        ("campo já ligado", "atraso=0", True),
        ("campo ligado só depois de 17 s", "atraso=17000", True),
        ("rede nunca ociosa: uma só navegação", "atraso=2000&ocupada=1", True),
        ("campo nunca ligado: erro claro", "atraso=-1", False),
    ]
    fontes = [  # nome, dataSources, deve avisar
        ("quatro fontes curtas: avisa o corte", "Um\nDois\nTrês\nQuatro", True),
        ("fonte longa ocupa duas linhas: avisa o corte", "Planilha " * 9 + "\nDois\nTrês", True),
        ("três fontes curtas: sem aviso", "Um\nDois\nTrês\n", False),
    ]
    temas = [  # nome, tema da ficha, consulta, trecho do erro ("" = exporta), deve avisar
        ("tema que o Builder conhece: exporta", "sao-paulo", "atraso=0", "", False),
        ("tema inexistente: para e lista os que existem", "nao-existe", "atraso=0", "sao-paulo", False),
        ("tema conhecido mas não aplicado: para", "sao-paulo", "atraso=0&ignora=1", "não aplicou o tema", False),
        ("lista de temas não encontrada: exporta e avisa", "sao-paulo", "atraso=0&semlista=1", "", True),
    ]

    def rodar(comando, *argumentos):
        r = subprocess.run([*comando, *argumentos, "--navegador", o.navegador], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env=ambiente, timeout=300)
        try:
            return r, json.loads(r.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return r, {}

    def anotar(certo, extensao, nome, r):
        print(f"{'OK    ' if certo else 'FALHA '} {extensao}: {nome}", flush=True)
        if not certo:
            falhas.append(nome)
            print(f"       {(r.stdout + r.stderr).strip()[-400:]}")

    try:
        with tempfile.TemporaryDirectory() as pasta:
            for extensao, comando in runners.items():
                for nome, tema, consulta, erro, deve_avisar in temas:
                    ficha_t = pathlib.Path(pasta) / "tema.json"
                    ficha_t.write_text(json.dumps({"h1": "Teste Ação", "theme": tema}), encoding="utf-8")
                    saida = pathlib.Path(pasta) / f"t{total}"
                    r, resposta = rodar(comando, "--ficha", str(ficha_t), "--saida", str(saida), "--url", f"{base}?{consulta}")
                    zips = any(saida.glob("*.zip"))
                    if erro:
                        certo = r.returncode == 1 and erro in resposta.get("erro", "") and not zips
                    else:
                        avisou = any("Tema:" in a for a in resposta.get("avisos", []))
                        certo = r.returncode == 0 and zips and avisou == deve_avisar
                    total += 1
                    anotar(certo, extensao, nome, r)
                r, resposta = rodar(comando, "--listar-temas", "--url", f"{base}?atraso=0")
                esperado = [{"grupo": "Comercial", "temas": [{"chave": "vendas", "nome": "Vendas"}]},
                            {"grupo": "Cidades", "temas": [{"chave": "sao-paulo", "nome": "São Paulo"}]}]
                total += 1
                anotar(r.returncode == 0 and resposta.get("temas") == esperado, extensao, "--listar-temas sem ficha", r)

            for extensao, comando in runners.items():
                for nome, texto, deve_avisar in fontes:
                    ficha_f = pathlib.Path(pasta) / "fontes.json"
                    ficha_f.write_text(json.dumps({"h1": "Teste Ação", "dataSources": texto}), encoding="utf-8")
                    contagem.update(pagina=0, aplicada=0)
                    r = subprocess.run(
                        [*comando, "--ficha", str(ficha_f), "--saida", str(pathlib.Path(pasta) / f"f{total}"),
                         "--url", f"{base}?atraso=0", "--navegador", o.navegador],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", env=ambiente, timeout=300)
                    try:
                        resposta = json.loads(r.stdout.strip().splitlines()[-1])
                    except (ValueError, IndexError):
                        resposta = {}
                    avisou = any("Fonte de Dados" in a for a in resposta.get("avisos", []))
                    certo = r.returncode == 0 and avisou == deve_avisar
                    total += 1
                    print(f"{'OK    ' if certo else 'FALHA '} {extensao}: {nome}", flush=True)
                    if not certo:
                        falhas.append(nome)
                        print(f"       {(r.stdout + r.stderr).strip()[-400:]}")

            ficha = pathlib.Path(pasta) / "ficha.json"
            ficha.write_text(json.dumps({"h1": "Teste Ação"}), encoding="utf-8")
            for extensao, comando in runners.items():
                for nome, consulta, deve in casos:
                    contagem.update(pagina=0, aplicada=0)
                    saida = pathlib.Path(pasta) / f"saida{total}"
                    r = subprocess.run(
                        [*comando, "--ficha", str(ficha), "--saida", str(saida), "--url", f"{base}?{consulta}",
                         "--navegador", o.navegador],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", env=ambiente, timeout=300)
                    try:
                        resposta = json.loads(r.stdout.strip().splitlines()[-1])
                    except (ValueError, IndexError):
                        resposta = {}
                    if deve:
                        certo = (r.returncode == 0 and resposta.get("ok") is True and any(saida.glob("*.zip"))
                                 and contagem["pagina"] == 1 and contagem["aplicada"] == 1)
                    else:
                        certo = (r.returncode == 1 and resposta.get("ok") is False
                                 and "não aplicou a ficha" in resposta.get("erro", "") and not any(saida.glob("*.zip")))
                    total += 1
                    print(f"{'OK    ' if certo else 'FALHA '} {extensao}: {nome}", flush=True)
                    if not certo:
                        falhas.append(nome)
                        print(f"       saída {r.returncode}; {contagem}; {(r.stdout + r.stderr).strip()[-400:]}")
    finally:
        solta.set()
        servidor.shutdown()
    if falhas:
        print(f"\n{len(falhas)} falha(s) em {total} casos")
        sys.exit(1)
    print(f"\nAutoteste aprovado: {total} casos")


if __name__ == "__main__":
    main()
