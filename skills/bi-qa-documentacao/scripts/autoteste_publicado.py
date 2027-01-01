#!/usr/bin/env python3
"""Autoteste de testar_publicado.py com uma página falsa local (mesmas classes do relatório publicado). Não prova que o serviço
da Microsoft não mudou: isso só um relatório de verdade mostra. Precisa do playwright e do Edge."""
import json
import pathlib
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import testar_publicado as T  # noqa: E402

PAGINA = r"""<!doctype html><meta charset="utf-8"><style>body{margin:0;font:14px Arial}.visualContainer,.item,[role=menuitem]{position:absolute}
.pageNavigator{position:absolute;top:10px;width:100px;height:30px;background:#ddd}</style><div id="r"></div><script>
const D=new Set(location.hash.slice(1).split(',')),N=['Início','Vendas','Lojas','Sobre'];let p=0,passo=-1,F=['Todos','Todos'],aberta=-1,ctx=0,det=false;
const vc=(l,x,y,w,h,t,role='group',id='')=>`<div class="visualContainer" id="${id}" role="${role}" aria-label="${l}" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px">${t}</div>`;
function des(){let h='';
 if(!det)N.forEach((n,i)=>h+=`<div role="button" class="cell pageNavigator" style="left:${300+i*110}px" onclick="nav(${i})"></div>`);
 h+=vc(det?'Detalhe da loja':'Conteúdo de '+N[p],300,60,400,60,det?'Norte':'Total '+(F[0]=='Todos'?100:40)+(D.has('erro')&&p==2?' Não é possível exibir o visual':''));
 if(det)h+=vc('Item em foco',800,60,200,30,D.has('traco')?'-':'Norte')+vc('Voltar à página anterior',1100,60,80,30,'',"button",'volta');
 if(p==2&&!det)h+=vc('Como usar: passeio guiado',20,500,100,30,'','link','como')+(passo>=0?vc('Passo '+(passo+1),750,200,300,100,'texto')+(passo<2?vc('Próximo passo',750,320,80,30,'','button','prox'):vc('Concluir o passeio',750,320,80,30,'','button','fim')):'');
 if(p==1&&!det){h+=vc('Limpar os filtros',20,60,100,30,'','button','limpa')+vc('Como usar: passeio guiado',20,500,100,30,'','link','como');
  ['Região','Canal'].forEach((c,i)=>h+=vc('Filtro '+c,20,120+i*50,200,34,`<div class="slicer-dropdown-menu" role="combobox" aria-label="${c}" style="width:190px;height:30px" onclick="abre(${i})">${F[i]}</div>`));
  h+=vc('Vendas por Loja',300,200,400,100,''+(D.has('tabela')?'<div role="gridcell" class="pivotTableCellWrap" style="position:absolute;left:0;top:10px;width:40px;height:30px"><img></div><div role="gridcell" class="pivotTableCellWrap" style="position:absolute;left:60px;top:10px;width:40px;height:30px">BR</div><div role="gridcell" class="pivotTableCellWrap" style="position:absolute;left:120px;top:10px;width:100px;height:30px" oncontextmenu="event.preventDefault();ctx=1;des()">Norte</div>':'<svg width="300" height="80"><rect class="bar" x="0" y="10" width="200" height="30" onmousemove="mostra()" oncontextmenu="event.preventDefault();ctx=1;des()"/></svg>')+'');
  if(passo>=0){h+=vc('Passo '+(passo+1),750,200,300,100,'texto');h+=passo<2?vc('Próximo passo',750,320,80,30,'','button','prox'):vc('Concluir o passeio',750,320,80,30,'','button','fim')}}
 [0,1].forEach(i=>{const L=['Norte','Sul'];if(D.has('branco')&&i==1)L.unshift('(Em branco)');h+=`<div style="position:absolute;left:20px;top:${160+i*50}px;z-index:9;background:#fff;display:${aberta==i&&p==1?'block':'none'}">`+L.map(x=>`<div class="slicerItemContainer" style="width:180px;height:26px" onclick="esc(${i},'${x}')">${x}</div>`).join('')+'</div>'});
 if(ctx)h+=`<div role="menuitem" style="left:500px;top:240px;width:120px;height:24px" onclick="ctx=2;des()">Drill-through</div><div role="menuitem" style="left:500px;top:300px;width:120px;height:24px">Mostrar como tabela</div>`+(ctx==2?`<div role="menuitem" style="left:640px;top:240px;width:120px;height:24px" onclick="ctx=0;det=true;des()">Detalhe</div>`:'');
 r.innerHTML=h;const on=(i,f)=>{const e=document.getElementById(i);if(e)e.onclick=f};
 on('limpa',()=>{if(!D.has('limpar'))F=['Todos','Todos'];des()});on('como',()=>{if(!D.has('passeio'))passo=0;des()});
 on('prox',()=>{if(!D.has('parado')&&!(D.has('parado2')&&p==2))passo++;des()});on('fim',()=>{passo=-1;des()});on('volta',()=>{det=false;des()})}
function mostra(){if(D.has('dica')||document.querySelector('.visual-tooltip-container'))return;const t=document.createElement('div');t.className='visual-tooltip-container';t.style='position:absolute;left:750px;top:420px';t.innerHTML='<div class="visualContainer" style="position:static">'+(D.has('dicatraco')?'-':'Norte')+'</div>';document.body.append(t)}
function nav(i){if(D.has('menu')&&i==2)return;p=D.has('errada')&&i==2?3:i;des()}
function abre(i){aberta=i;des()}function esc(i,x){if(!D.has('filtro'))F[i]=x;aberta=-1;des()}
addEventListener('keydown',e=>{if(e.key=='Escape'){aberta=-1;ctx=0;des()}});des()</script>"""
CASOS = [  # defeito, teste, trecho esperado em [corrigir] (None = nenhum)
    ("", "menu", None), ("", "filtros", None), ("", "passeio", None), ("", "detalhe", None),
    ("menu", "menu", "o botão 3 (Lojas) não respondeu"), ("errada", "menu", "o botão de Lojas abriu Sobre"),
    ("erro", "menu", "visual com mensagem de erro"), ("branco", "filtros", "filtro Canal: item (Em branco)"),
    ("filtro", "filtros", "não mudou o filtro"), ("limpar", "filtros", "Limpar não desfez Região"),
    ("passeio", "passeio", "não abriu nada"), ("parado", "passeio", "parou no passo 1"), ("traco", "detalhe", 'saiu "-"'),
    ("parado2", "passeio", "Lojas: o passeio parou no passo 1"), ("tabela", "detalhe", None), ("", "dica", None),
    ("dicatraco", "dica", 'Dica: o nome do item saiu "-"')]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    falhas = []
    with tempfile.TemporaryDirectory() as pasta:
        pasta = pathlib.Path(pasta)
        (pasta / "r.html").write_text(PAGINA, encoding="utf-8")
        raiz = pasta / "P.Report/definition/pages"
        nomes = ["Início", "Vendas", "Lojas", "Sobre", "Detalhe"]
        for n in nomes:
            alt = {"visual": {"visualContainerObjects": {"general": [{"properties": {"altText": {"expr": {"Literal": {"Value": f"'Conteúdo de {n}'"}}}}}]}}}
            (raiz / n / "visuals/v").mkdir(parents=True)
            (raiz / n / "visuals/v/visual.json").write_text(json.dumps(alt, ensure_ascii=False), encoding="utf-8")
            (raiz / n / "page.json").write_text(json.dumps({"displayName": n, **({"visibility": "HiddenInViewMode"} if n == "Detalhe" else {})}), encoding="utf-8")
        (raiz / "pages.json").write_text(json.dumps({"pageOrder": nomes}), encoding="utf-8")
        paginas = T.paginas_do_projeto(pasta / "P.pbip")
        with ThreadPoolExecutor(3) as fila:
            feitos = list(fila.map(lambda c: T.rodar(c[1], (pasta / "r.html").as_uri() + "#" + c[0], pasta, paginas), CASOS))
        for (defeito, teste, trecho), t in zip(CASOS, feitos):
            certo = (not t.corrigir if trecho is None else bool(t.corrigir) and trecho in t.corrigir[0]) and not t.nao_testado
            print(("OK     " if certo else "FALHA  ") + f"{teste} com {defeito or 'tudo certo'}")
            if not certo:
                falhas.append(teste)
                print("      ", t.corrigir, t.nao_testado, t.ok)
        r = subprocess.run([sys.executable, str(AQUI / "testar_publicado.py"), "https://example.com/view?r=abc", "--saida", str(pasta)],
                           capture_output=True, text=True, encoding="utf-8")
        dois = T.rodar("passeio", (pasta / "r.html").as_uri(), pasta, paginas).ok
        certo = [x for x in dois if "Vendas" in x] and [x for x in dois if "Lojas" in x]
        print(("OK     " if certo else "FALHA  ") + "passeio percorrido em todas as páginas que têm")
        falhas += [] if certo else ["passeios"]
        t = T.rodar("dica", (pasta / "r.html").as_uri() + "#dica", pasta, paginas)
        certo = t.nao_testado == ["dica: não achei em nenhuma página"] and not t.ok
        print(("OK     " if certo else "FALHA  ") + "relatório sem Dica é dito como não testado")
        falhas += [] if certo else ["sem dica"]
        limpo = T.LINK.match(T.IMAGEM_DE_CAPA.sub("", "https://app.powerbi.com/view?r=abc&embedImagePlaceholder=true"))
        print(("OK     " if limpo and "embed" not in limpo[0] else "FALHA  ") + "link com foto de capa é aberto sem ela")
        falhas += [] if limpo and "embed" not in limpo[0] else ["capa"]
        recusou = r.returncode == 2 and "Publicar na Web" in r.stdout
        print(("OK     " if recusou else "FALHA  ") + "link de outro site é recusado")
        falhas += [] if recusou else ["link"]
    print(f"{len(CASOS) + 4 - len(falhas)} de {len(CASOS) + 4} casos passaram")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
