#!/usr/bin/env python3
"""Usa o relatório publicado como um leitor: menu, filtros, Limpar, passeio, Dica e Detalhe, usando o mouse de verdade.

Uso:
    python testar_publicado.py "<link de Publicar na Web>" --saida <pasta das telas> [--projeto <Projeto>.pbip]

O auditor lê arquivos e a captura não clica: menu que não responde, "(Em branco)" na lista de um filtro e botão sem efeito
só aparecem aqui. Só aceita link de Publicar na Web (https://app.powerbi.com/view?r=...), que abre sem entrar em conta.
Não entra em conta, não digita dados e não muda o relatório: a escolha nos filtros vale só para esta visita.
Com --projeto, confere também se cada botão do menu abriu a página certa (pelos textos alternativos) e se o número de
botões bate com o de páginas visíveis.

[corrigir]: menu que não responde ou abre outra página, "(Em branco)" ou item vazio num filtro, filtro que não aplica,
Limpar que não limpa, visual com erro, passeio que não abre, não anda ou não fecha
(em todas as páginas que têm), Dica ou Detalhe sem item, Detalhe sem volta.
[não testado]: o que o script não achou na tela (por exemplo, nenhum gráfico com Detalhe). Não é aprovação.

Precisa do playwright (python -m pip install playwright) e usa o Microsoft Edge já instalado.
Saída 1: há [corrigir]. 0: não há (olhe as telas mesmo assim). 2: não deu para testar.
"""
import argparse
import json
import pathlib
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

LINK = re.compile(r"https://app\.powerbi\.com/view\?r=[\w=%&.\-]+$")
VAZIO = re.compile(r"^\s*(\((em branco|blank|en blanco)\))?\s*$", re.I)
ERRO = re.compile(r"não é possível exibir (o|este) visual|can.t display (the|this) visual|não foi possível carregar os dados"
                  r"|couldn.t load the data|erro ao (buscar|carregar) (os )?dados|no se puede mostrar el objeto visual", re.I)
LIMPAR = re.compile(r"limpar|clear|borrar|reset", re.I)
APLICAR = re.compile(r"\b(aplicar|apply)\b", re.I)
PASSEIO = re.compile(r"como usar|passeio|how to use|guided tour|cómo usar|recorrido", re.I)
AVANCAR = re.compile(r"\b(começar|próximo|start|next|empezar|comenzar|siguiente)\b", re.I)
CONCLUIR = re.compile(r"\b(concluir|finish|done|finalizar|terminar)\b", re.I)
VOLTAR = re.compile(r"\b(voltar|back|volver|atrás)\b", re.I)
IMAGEM_DE_CAPA = re.compile(r"&embedImagePlaceholder=true", re.I)  # com isto o link abre uma foto e espera um clique
DETALHE = re.compile(r"drill[ -]?through|detalhamento|obtener detalles", re.I)
MENU = "[role=button].pageNavigator"
LISTA = ".slicer-dropdown-menu"
ITEM = ".slicerItemContainer:visible"  # a lista fechada continua na página, escondida
VISUAL = ".visualContainer[aria-label]"
MARCAS = "rect.bar, rect.column, path.slice, rect.treemapNode, .pivotTableCellWrap[role=gridcell], [role=gridcell].pivotTableCellWrap"
DICA = ".visual-tooltip-container .visualContainer"  # página de Dica; a dica simples do Power BI não tem visual dentro


def paginas_do_projeto(pbip):
    """[(nome, visível, textos alternativos)] na ordem do relatório."""
    pbip = pathlib.Path(pbip)
    raiz = pbip.with_suffix(".Report") / "definition" / "pages"
    ordem = json.loads((raiz / "pages.json").read_text(encoding="utf-8-sig"))["pageOrder"]
    saida = []
    for p in ordem:
        pagina = json.loads((raiz / p / "page.json").read_text(encoding="utf-8-sig"))
        textos = set()
        for v in (raiz / p / "visuals").glob("*/visual.json"):
            texto = v.read_text(encoding="utf-8-sig")
            if json.loads(texto).get("isHidden"):  # passos do passeio, fechados até alguém abrir
                continue
            for t in re.findall(r'"altText":\s*\{\s*"expr":\s*\{\s*"Literal":\s*\{\s*"Value":\s*"\'(.*?)\'"', texto, re.S):
                textos.add(re.sub(r"\s+", " ", t.replace("''", "'").replace('\\"', '"')).strip())
        saida.append((pagina.get("displayName", p), pagina.get("visibility") != "HiddenInViewMode", textos))
    # só o texto exclusivo identifica a página: menu, filtros e Limpar se repetem em todas
    return [(nome, visivel, {t for t in textos if t and sum(t in o[2] for o in saida) == 1}) for nome, visivel, textos in saida]


class Teste:
    def __init__(self, tela, saida, paginas=None, prefixo="tela"):
        self.g, self.saida, self.paginas, self.prefixo = tela, pathlib.Path(saida), paginas, prefixo
        self.corrigir, self.nao_testado, self.ok, self.fotos = [], [], [], 0

    # ---- apoio
    def foto(self, nome):
        self.fotos += 1
        self.g.screenshot(path=str(self.saida / f"{self.prefixo} {self.fotos:02d} {re.sub(r'[^\w -]+', '', nome)[:50].strip()}.png"))

    def visiveis(self, seletor):
        # elementos fixos, e não locators: um que saiu da tela entre duas leituras não pode prender o teste por 15 s
        return [e for e in self.g.query_selector_all(seletor) if e.is_visible()]

    def rotulos(self):
        return self.g.evaluate("s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length)"
                               ".map(e=>(e.getAttribute('aria-label')||'').replace(/\\s+/g,' ').trim())", VISUAL)

    def estado(self):
        return self.g.evaluate("s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length)"
                               ".map(e=>(e.getAttribute('aria-label')||'')+'|'+(e.innerText||'')).join('\\n')", VISUAL)

    def quieto(self, limite=15.0, minimo=1.0):
        """Espera a tela parar de mudar (duas leituras iguais seguidas, sem indicador de carga)."""
        fim, antes, iguais = time.monotonic() + limite, None, 0
        self.g.wait_for_timeout(int(minimo * 1000))
        while time.monotonic() < fim:
            agora = self.estado()
            iguais = iguais + 1 if agora == antes else 0
            if iguais >= 2:
                return
            antes = agora
            self.g.wait_for_timeout(500)

    def esperar(self, achou, limite=10.0):
        """Repete até `achou()` dar resultado: máquina ou rede lenta não pode virar defeito do relatório."""
        fim = time.monotonic() + limite
        while not (valor := achou()) and time.monotonic() < fim:
            self.g.wait_for_timeout(300)
        return valor

    def filtro_mostra(self, k):
        listas = self.visiveis(LISTA)
        return listas[k].inner_text().strip() if k < len(listas) else None

    def botao(self, padrao, menos=None):
        for e in self.visiveis(VISUAL):
            if (e.get_attribute("role") or "") in ("button", "link") and padrao.search(e.get_attribute("aria-label") or "") \
                    and not (menos and menos.search(e.get_attribute("aria-label") or "")):
                return e
        return None

    def clicar(self, e):
        """Clique no ponto, como o mouse: elemento por cima (menu coberto) aparece como falha, não é contornado."""
        c = e.bounding_box()
        self.g.mouse.move(c["x"] + c["width"] / 2, c["y"] + c["height"] / 2)
        self.g.mouse.click(c["x"] + c["width"] / 2, c["y"] + c["height"] / 2)

    def nome(self, i):
        vis = [p for p in self.paginas or [] if p[1]]
        return vis[i][0] if i < len(vis) else f"página {i + 1}"

    def ir(self, i):
        for _ in range(20):  # a página troca antes de o menu dela aparecer
            botoes = self.visiveis(MENU)
            if len(botoes) > i:
                break
            self.g.wait_for_timeout(500)
        else:
            raise RuntimeError(f"a página aberta não mostra o menu; não deu para ir a {self.nome(i)}")
        self.clicar(botoes[i])
        self.quieto()

    # ---- testes
    def menu(self):
        botoes = len(self.visiveis(MENU))
        if not botoes:
            self.nao_testado.append("menu: nenhum botão de página na tela")
            return
        if self.paginas:
            esperadas = sum(p[1] for p in self.paginas)
            if botoes != esperadas:
                self.corrigir.append(f"menu com {botoes} botões para {esperadas} páginas visíveis (página oculta aparece no menu?)")
        vistas = {}
        # a partir da segunda: a primeira já está aberta e só prova algo na volta
        for i in [*range(1, botoes), 0]:
            antes = "\n".join(self.rotulos())
            self.ir(i)
            if botoes > 1 and self.esperar(lambda: "\n".join(self.rotulos()) != antes):
                self.quieto()
            r = self.rotulos()
            agora = "\n".join(r)
            self.foto(f"pagina {i + 1} {self.nome(i)}")
            if agora == antes and botoes > 1:
                self.corrigir.append(f"menu: o botão {i + 1} ({self.nome(i)}) não respondeu")
                continue
            if agora in vistas:
                self.corrigir.append(f"menu: os botões {vistas[agora] + 1} e {i + 1} abriram a mesma página")
            vistas[agora] = i
            if self.paginas:
                pontos = [sum(any(t in x for x in r) for t in p[2]) for p in self.paginas]
                certa = [k for k, p in enumerate(self.paginas) if p[1]][i:i + 1]
                if certa and pontos[certa[0]] < max(pontos):
                    self.corrigir.append(f"menu: o botão de {self.nome(i)} abriu {self.paginas[pontos.index(max(pontos))][0]}")
            if ERRO.search(self.estado()):
                self.corrigir.append(f"{self.nome(i)}: visual com mensagem de erro")
        self.ok.append(f"menu: {botoes} botões clicados")

    def abrir_lista(self, lista):
        for _ in range(2):  # relatório pesado: o primeiro clique pode se perder enquanto os gráficos carregam
            self.clicar(lista)
            if self.esperar(lambda: self.visiveis(ITEM)):
                break
            self.fechar_lista()
            self.quieto()
        else:
            return []
        self.g.wait_for_timeout(700)
        return [(e, (e.inner_text() or "").strip()) for e in self.visiveis(ITEM)]

    def fechar_lista(self):
        self.g.keyboard.press("Escape")
        self.g.wait_for_timeout(500)
        if self.visiveis(ITEM):  # Esc nem sempre fecha: clique num canto sem visual
            self.g.mouse.click(3, 3)
            self.g.wait_for_timeout(500)

    def filtros(self, onde):
        """Lista de cada filtro, uma escolha e o Limpar. Devolve False se a página não tem filtro em lista."""
        # aqui, locators: a tela redesenha o filtro a cada clique, e o da vez precisa ser achado de novo
        listas = [e for e in self.g.locator(LISTA).all() if e.is_visible()]
        if not listas:
            return False
        inicio = [e.inner_text().strip() for e in listas]
        escolhido = None
        for k, lista in enumerate(listas):
            campo = lista.get_attribute("aria-label") or f"filtro {k + 1}"
            itens = self.abrir_lista(lista)
            if not itens:
                self.corrigir.append(f"{onde}, filtro {campo}: a lista não abriu ou está vazia")
            elif any(VAZIO.match(t) for _, t in itens):
                self.corrigir.append(f"{onde}, filtro {campo}: item (Em branco) na lista (rode conferir_relacoes.py --filtros)")
                self.foto(f"em branco {campo}")
            elif escolhido is None and len(itens) > 1:
                escolhido = k, campo, itens[1][1]
            self.fechar_lista()
        if escolhido:  # só depois de abrir todas: uma escolha encurta, com razão, as listas dos outros filtros
            k, campo, item = escolhido
            alvo = next((e for e, texto in self.abrir_lista(self.visiveis(LISTA)[k]) if texto == item), None)
            if alvo is not None:
                self.clicar(alvo)
                self.quieto(minimo=1.5)
            self.fechar_lista()
            aplicar = self.botao(APLICAR)
            if aplicar is not None:  # filtros que só valem depois do botão Aplicar
                if LIMPAR.search(aplicar.get_attribute("aria-label")):
                    self.corrigir.append(f"{onde}: o botão Aplicar se apresenta também como Limpar (dica ou texto alternativo trocado)")
                self.clicar(aplicar)
                self.quieto(minimo=1.5)
            self.esperar(lambda: self.filtro_mostra(k) not in (None, inicio[k]))
            depois = [e.inner_text().strip() for e in self.visiveis(LISTA)]
            self.foto(f"filtro {campo}")
            if depois[k] == inicio[k]:
                self.corrigir.append(f"{onde}, filtro {campo}: escolher um item não mudou o filtro")
            else:
                self.ok.append(f"filtro {campo}: aplicou uma escolha")
                limpar = self.botao(LIMPAR, APLICAR)
                if limpar is None:
                    self.nao_testado.append(f"Limpar: nenhum botão com esse nome em {onde}")
                else:
                    self.clicar(limpar)
                    self.esperar(lambda: self.filtro_mostra(k) == inicio[k])
                    self.quieto(minimo=1.5)
                    self.foto("limpou")
                    fim = [e.inner_text().strip() for e in self.visiveis(LISTA)]
                    presos = [listas[i].get_attribute("aria-label") or str(i + 1) for i in range(len(inicio)) if fim[i:i + 1] == [item]]
                    if presos:
                        self.corrigir.append(f"{onde}: Limpar não desfez {', '.join(presos)}")
                    else:
                        self.ok.append("Limpar: desfez a escolha")
        self.ok.append(f"{onde}: {len(listas)} filtros abertos")
        return True

    def marcas(self, por_quadro=3):
        """Alguns dados de cada quadro: a primeira célula pode ser uma imagem ou um total, que não abre nada."""
        self.esperar(lambda: self.visiveis(MARCAS), 8)
        lidas = self.g.evaluate("""s=>[...document.querySelectorAll(s)].map(e=>{const c=e.getBoundingClientRect(),
            d=e.closest('.visualContainer'),g=e.getAttribute('role')==='gridcell';
            return {x:c.x+c.width/2,y:c.y+c.height/2,w:c.width,h:c.height,dono:(d&&d.getAttribute('aria-label'))||'',
            coluna:g?Math.round(c.x):null,vazia:g&&!(e.innerText||'').trim()}}).filter(m=>m.w>=4&&m.h>=4&&!m.vazia)""", MARCAS)
        escolhidas, usadas = [], {}
        for m in lidas:
            ja = usadas.setdefault(m["dono"], [])
            lugar = m["coluna"] if m["coluna"] is not None else len(ja)
            if len(ja) < por_quadro and lugar not in ja:
                ja.append(lugar)
                escolhidas.append(m)
        return sorted(escolhidas, key=lambda m: usadas[m["dono"]].index(m["coluna"]) if m["coluna"] is not None else 0)

    def dica(self, onde):
        """Para o mouse sobre os dados até uma página de Dica aparecer."""
        for m in self.marcas(2):
            for d in (24, 8, 0):  # o Power BI só responde a movimento, não a um salto
                self.g.mouse.move(m["x"] + d, m["y"] + d)
                self.g.wait_for_timeout(120)
            if not self.esperar(lambda: self.visiveis(DICA), 2.5):
                continue
            self.g.wait_for_timeout(2500)
            self.foto("dica")
            textos = [(e.inner_text() or "").strip() for e in self.visiveis(DICA)]
            if any(t == "-" or t.startswith("-\n") for t in textos):
                self.corrigir.append("Dica: o nome do item saiu \"-\" (o filtro não chegou à página)")
            elif any(ERRO.search(t) for t in textos):
                self.corrigir.append("Dica: visual com mensagem de erro")
            else:
                self.ok.append(f"Dica: apareceu em {onde}")
            return True
        return False

    def passeios(self, resto=0, partes=1):
        """O passeio de cada página: o leitor pode começar por qualquer uma. Em partes, para dois navegadores dividirem."""
        com = []
        for i in range(resto, len(self.visiveis(MENU)) or 1, partes):
            if i:
                self.ir(i)
            antes = len(self.corrigir)
            if self.passeio(self.nome(i)):
                com.append(self.nome(i))
            if len(self.corrigir) > antes:  # parado por cima da página, ele cobre o menu: recomeça do zero
                self.g.reload(wait_until="domcontentloaded")
                self.g.locator(VISUAL).first.wait_for(state="visible", timeout=60000)
                self.quieto(limite=30, minimo=2)
        if not com and partes == 1:
            self.nao_testado.append("passeio: não achei em nenhuma página")

    def passeio(self, onde):
        entrada = self.botao(PASSEIO)
        if entrada is None:
            return False
        self.clicar(entrada)
        if not self.esperar(lambda: self.botao(AVANCAR) or self.botao(CONCLUIR)):
            self.corrigir.append(f"{onde}: o botão do passeio não abriu nada")
            return True
        self.foto(f"passeio abriu {onde}")
        passos = 1
        while (seguinte := self.botao(AVANCAR)) is not None and passos < 15:
            antes = "\n".join(self.rotulos())
            self.clicar(seguinte)
            self.g.wait_for_timeout(800)
            if not self.esperar(lambda: "\n".join(self.rotulos()) != antes):
                self.corrigir.append(f"{onde}: o passeio parou no passo {passos}")
                return True
            passos += 1
        self.foto(f"passeio passo {passos}")
        fim = self.botao(CONCLUIR)
        if fim is not None:
            self.clicar(fim)
        if fim is None or not self.esperar(lambda: self.botao(CONCLUIR) is None):
            self.corrigir.append(f"{onde}: o passeio não fecha no fim")
        else:
            self.ok.append(f"passeio de {onde}: {passos} passos, abriu e fechou")
        return True

    def detalhe(self, onde):
        """Botão direito num dado, menu de detalhamento, página de Detalhe e volta."""
        for m in self.marcas():
            self.g.mouse.click(m["x"], m["y"], button="right")
            self.esperar(lambda: self.visiveis("[role=menuitem]"), 2)
            opcao = next((e for e in self.visiveis("[role=menuitem]") if DETALHE.search(e.inner_text() or "")), None)
            if opcao is None:
                self.g.keyboard.press("Escape")
                continue
            antes = "\n".join(self.rotulos())
            menu = {(e.inner_text() or "").strip() for e in self.visiveis("[role=menuitem]")}
            opcao.click()
            destinos = self.esperar(lambda: [e for e in self.visiveis("[role=menuitem]") if (e.inner_text() or "").strip() not in menu])
            if destinos:
                destinos[0].click()
            self.esperar(lambda: "\n".join(self.rotulos()) != antes)
            self.quieto(minimo=2.0)
            self.foto("detalhe")
            if "\n".join(self.rotulos()) == antes:
                self.corrigir.append(f"{onde}: o Detalhe não abriu pelo botão direito")
                return True
            if any(re.fullmatch(r"\s*-\s*", (e.inner_text() or "")) for e in self.visiveis(VISUAL)):
                self.corrigir.append("Detalhe: o nome do item saiu \"-\" (o filtro não chegou à página)")
            volta = self.botao(VOLTAR)
            if volta is None:
                self.corrigir.append("Detalhe: sem botão Voltar")
                return True
            self.clicar(volta)
            if not self.esperar(lambda: set(self.rotulos()) == set(antes.split("\n")), 20):
                self.corrigir.append("Detalhe: o Voltar não trouxe à página de origem")
            else:
                self.ok.append(f"Detalhe: abriu a partir de {onde} e voltou")
            return True
        return False

    def procurar(self, teste):
        """Percorre as páginas até achar uma em que o teste se aplique."""
        for i in range(len(self.visiveis(MENU)) or 1):
            if i:
                self.ir(i)
            if getattr(self, teste)(self.nome(i)):
                return
        self.nao_testado.append(f"{teste}: não achei em nenhuma página")


TESTES = ("passeio 1", "passeio 2", "menu", "filtros", "dica", "detalhe")  # o mais demorado primeiro, em duas partes


def abrir(jogo, endereco, visivel=False):
    navegador = jogo.chromium.launch(channel="msedge", headless=not visivel)
    tela = navegador.new_page(viewport={"width": 1920, "height": 1136}, locale="pt-BR")
    tela.set_default_timeout(15000)
    tela.goto(endereco, wait_until="domcontentloaded", timeout=60000)
    tela.locator(VISUAL).first.wait_for(state="visible", timeout=60000)
    return navegador, tela


def rodar(teste, endereco, saida, paginas=None, visivel=False):
    """Um teste em um navegador próprio, para correrem em paralelo."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as jogo:
        navegador = None
        t = Teste(None, saida, paginas, teste)
        try:
            navegador, t.g = abrir(jogo, endereco, visivel)
            t.quieto(limite=30, minimo=2)
            {"menu": t.menu, "passeio": t.passeios, "passeio 1": lambda: t.passeios(0, 2), "passeio 2": lambda: t.passeios(1, 2)}.get(
                teste, lambda: t.procurar(teste))()
        except Exception as erro:  # um teste que tropeça não esconde o resultado dos outros
            t.nao_testado.append(f"{teste}: parou no meio ({str(erro).splitlines()[0][:140]})")
        finally:
            if navegador:
                navegador.close()
    return t


def main():
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("link")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--projeto")
    ap.add_argument("--visivel", action="store_true", help="abre a janela para acompanhar")
    a = ap.parse_args()
    a.link = IMAGEM_DE_CAPA.sub("", a.link)
    if not LINK.match(a.link):
        print("Não testado: use o link de Publicar na Web (https://app.powerbi.com/view?r=...). Relatório que pede entrar na conta é a pessoa quem testa.")
        return 2
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("Não testado: falta o playwright (python -m pip install playwright).")
        return 2
    try:
        paginas = paginas_do_projeto(a.projeto) if a.projeto else None
    except (OSError, ValueError, KeyError) as erro:
        print(f"Não testado: não li as páginas do projeto ({erro}).")
        return 2
    pathlib.Path(a.saida).mkdir(parents=True, exist_ok=True)
    # dois navegadores por vez: quatro esgotam a memória de um computador comum que já está em uso
    with ThreadPoolExecutor(2) as fila:
        feitos = list(fila.map(lambda x: rodar(x, a.link, a.saida, paginas, a.visivel), TESTES))
    corrigir, nao_testado, ok = ([i for t in feitos for i in getattr(t, campo)] for campo in ("corrigir", "nao_testado", "ok"))
    if not any("passeio" in x for x in corrigir + nao_testado + ok):
        nao_testado.append("passeio: não achei em nenhuma página")
    for marca, itens in (("corrigir", corrigir), ("não testado", nao_testado), ("ok", ok)):
        for i in itens:
            print(f"[{marca}] {i}")
    fotos = sum(t.fotos for t in feitos)
    print(f"{len(corrigir)} a corrigir, {len(nao_testado)} não testado(s). {fotos} telas em {a.saida}: olhe uma a uma.")
    if not fotos:
        return 2
    return 1 if corrigir else 0


if __name__ == "__main__":
    sys.exit(main())
