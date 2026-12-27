#!/usr/bin/env python3
"""Exporta a coleção do Background Builder sem cliques, para máquina sem Node.

Uso:
    python exportar-colecao.py --ficha "<arquivo .md ou .json>" --saida "<pasta>"
        [--url <endereço>] [--navegador msedge|chrome|chromium] [--visivel]
        [--sem-marca] [--bloquear-envios]
    python exportar-colecao.py --listar-temas   (só mostra os temas que o Builder tem hoje)

Mesmo fluxo do exportar-colecao.cjs: carrega a ficha em "Abrir Ficha Técnica", confere
o H1, clica em "Exportar coleção" e salva o ZIP. Com --bloquear-envios, aborta toda
requisição que não seja GET: a ficha é lida só no navegador (as contagens de uso do site
também deixam de ser enviadas).

Requisito: pacote "playwright" do Python (pip install playwright), de preferência num
ambiente virtual. Por padrão usa o Microsoft Edge instalado; não baixa navegador.
Saída: uma linha JSON com { ok, zip, paginas, versaoBuilder, bloqueados, avisos } ou { ok, erro }.
"""
import argparse
import json
import os
import re
import sys
import tempfile

URL = "https://backgroundbuilder.officetuning.ai/"
SO_SAIDA = ("_appVersion", "_origem", "resolvedPalette", "filtrosForaDoPainel")
TENTATIVAS, ESPERA_H1_MS = 4, 10000


def ler_colecao(arquivo):
    """Último bloco ```json que interpreta (mesma regra do Builder) ou o arquivo inteiro."""
    with open(arquivo, encoding="utf-8-sig") as f:
        texto = f.read()
    for bloco in reversed(re.findall(r"```json\s*(.*?)```", texto, re.S)):
        try:
            return json.loads(bloco)
        except ValueError:
            pass
    return json.loads(texto)


def montar_ficha(colecao):
    limpo = {k: v for k, v in colecao.items() if k not in SO_SAIDA}
    h1 = limpo.get("h1")
    if not isinstance(h1, str) or not h1.strip():
        raise ValueError("A ficha precisa de h1.")
    corpo = json.dumps(limpo, ensure_ascii=False, indent=2).replace("`", "\\u0060")
    return h1.strip(), f"# Ficha Técnica — {h1}\n\n```json\n{corpo}\n```\n"


def carregar_ficha(pagina, ficha, h1):
    """Entrega a ficha ao campo de "Abrir Ficha Técnica" até o H1 aparecer.

    Em carga lenta o campo já está na página antes de o site ligar o tratamento dele, e o
    arquivo entregue nessa hora se perde sem erro: por isso limpa o campo e tenta de novo.
    """
    # Campo exato da ficha; o outro (".json,.md,...") é o importador de projeto.
    campo = pagina.locator('input[type=file][accept=".md,text/markdown"]')
    campo.wait_for(state="attached", timeout=30000)
    for _ in range(TENTATIVAS):
        campo.set_input_files([])
        campo.set_input_files(ficha)
        try:
            pagina.wait_for_function(
                "e => [...document.querySelectorAll('input')].some(i => i.value === e)",
                arg=h1, timeout=ESPERA_H1_MS)
            return
        except Exception:
            pass
    raise RuntimeError(
        f"O Builder não aplicou a ficha (H1 não apareceu em {TENTATIVAS} tentativas). Rode de novo; "
        "se repetir, confira a conexão e a ficha: a interface pode ter mudado.")


LER_TEMAS = """() => {
  const lista = [...document.querySelectorAll('select')].find((s) => s.querySelector('optgroup'));
  if (!lista) return null;
  return { atual: lista.value, grupos: [...lista.querySelectorAll('optgroup')].map((g) => ({
    grupo: g.label.replace('●', '').trim(),
    temas: [...g.querySelectorAll('option')].map((t) => ({ chave: t.value, nome: t.textContent.trim() })),
  })) };
}"""


def conferir_tema(pagina, tema):
    """O Builder ignora, sem avisar, um tema que ele não conhece; aqui isso vira erro."""
    if not tema:
        return []
    lista = pagina.evaluate(LER_TEMAS)
    if not lista:
        return ["Tema: não achei a lista de temas do Builder para conferir o da ficha. Abra o PNG do Início e veja se a ilustração é a do tema pedido."]
    chaves = [t["chave"] for g in lista["grupos"] for t in g["temas"]]
    if tema not in chaves:
        raise RuntimeError(f'O Builder não conhece o tema "{tema}" da ficha e usaria outro sem avisar. '
                           f"Temas de hoje: {', '.join(chaves)}.")
    if lista["atual"] != tema:
        raise RuntimeError(f'O Builder não aplicou o tema "{tema}" da ficha (ficou "{lista["atual"]}"). '
                           "Rode de novo; se repetir, a interface pode ter mudado.")
    return []


def avisos(ficha):
    """O que o Builder corta sem avisar. Medido na 1.036: o cartão Fonte de Dados mostra 3 linhas."""
    fontes = str(ficha.get("dataSources") or "").split("\n")
    linhas = sum(-(-len(f.strip()) // 52) for f in fontes if f.strip())  # linha longa quebra por volta de 52
    if linhas <= 3:
        return []
    return [f"Fonte de Dados: cerca de {linhas} linhas e o cartão da Sobre mostra 3; o resto é cortado com \"…\". "
            "Junte ou encurte as fontes e confira o PNG da Sobre."]


def exportar(o):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise RuntimeError("Playwright não instalado. Rode uma vez: python -m pip install playwright")
    h1 = md = colecao = None
    if not o.listar_temas:
        colecao = ler_colecao(o.ficha)
        h1, md = montar_ficha(colecao)
        os.makedirs(o.saida, exist_ok=True)
    bloqueados = []
    with tempfile.TemporaryDirectory() as pasta, sync_playwright() as p:
        ficha = os.path.join(pasta, "ficha.md")
        if md:
            with open(ficha, "w", encoding="utf-8") as f:
                f.write(md)
        opcoes = {"headless": not o.visivel}
        if o.navegador != "chromium":
            opcoes["channel"] = o.navegador
        navegador = p.chromium.launch(**opcoes)
        try:
            contexto = navegador.new_context(accept_downloads=True, locale="pt-BR",
                                             viewport={"width": 1600, "height": 1000})
            contexto.add_init_script("try { localStorage.setItem('bgbuilder.welcomeSeen', '1'); } catch (e) {}")
            if o.bloquear_envios:
                def filtrar(rota):
                    if rota.request.method != "GET":
                        bloqueados.append(rota.request.method)
                        return rota.abort()
                    return rota.continue_()
                contexto.route("**/*", filtrar)
            pagina = contexto.new_page()
            alertas = []
            pagina.on("dialog", lambda d: (alertas.append(d.message), d.dismiss()))
            # Uma só navegação: o site mantém conexões abertas e "networkidle" pode nunca
            # chegar; espera por ele sem recarregar a página.
            pagina.goto(o.url, wait_until="domcontentloaded", timeout=90000)
            try:
                pagina.wait_for_load_state("networkidle", timeout=30000)
            except Exception:
                pass
            if o.listar_temas:
                lista = pagina.evaluate(LER_TEMAS)
                if not lista:
                    raise RuntimeError("Não achei a lista de temas na página do Builder; a interface pode ter mudado.")
                versao = pagina.evaluate("() => document.body.innerText.match(/v\\d+\\.\\d+/)?.[0] ?? null")
                return {"ok": True, "versaoBuilder": versao, "temas": lista["grupos"]}
            carregar_ficha(pagina, ficha, h1)
            avisos_tema = conferir_tema(pagina, colecao.get("theme"))
            if o.sem_marca:
                pagina.keyboard.press("Control+Alt+8")
                pagina.wait_for_timeout(1500)
            versao = pagina.evaluate("() => document.body.innerText.match(/v\\d+\\.\\d+/)?.[0] ?? null")
            try:
                with pagina.expect_download(timeout=240000) as baixado:
                    pagina.locator("[role=toolbar] button.bg-accent").first.click()
            except Exception:
                regiao = pagina.locator("[role=region]").first
                relatorio = regiao.inner_text() if regiao.count() else ""
                if "✗" in relatorio:
                    raise RuntimeError("ZIP bloqueado pela verificação de pixels:\n" + relatorio)
                if alertas:
                    raise RuntimeError("Falha na exportação: " + " | ".join(alertas))
                raise
            nome = re.sub(r'[\\/:*?"<>|]', "-", h1) + " - Coleção.zip"
            destino = os.path.join(o.saida, nome)
            baixado.value.save_as(destino)
            paginas = pagina.eval_on_selector_all(
                "[role=region] tbody tr",
                "l => l.map(tr => ({ pagina: tr.cells[0]?.innerText.trim(), ok: !tr.innerText.includes('✗') }))")
        finally:
            navegador.close()
    return {"ok": True, "zip": destino, "paginas": paginas, "versaoBuilder": versao,
            "bloqueados": len(bloqueados), "avisos": avisos_tema + avisos(colecao)}


def main():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except Exception:
            pass
    a = argparse.ArgumentParser(description="Exporta a coleção do Background Builder.")
    a.add_argument("--ficha")
    a.add_argument("--saida")
    a.add_argument("--listar-temas", action="store_true")
    a.add_argument("--url", default=URL)
    a.add_argument("--navegador", default="msedge", choices=["msedge", "chrome", "chromium"])
    a.add_argument("--visivel", action="store_true")
    a.add_argument("--sem-marca", action="store_true")
    a.add_argument("--bloquear-envios", action="store_true")
    o = a.parse_args()
    if not o.listar_temas and not (o.ficha and o.saida):
        a.error("informe --ficha e --saida (ou só --listar-temas)")
    try:
        print(json.dumps(exportar(o), ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"ok": False, "erro": str(e)}, ensure_ascii=False))
        sys.exit(1)


if __name__ == "__main__":
    main()
