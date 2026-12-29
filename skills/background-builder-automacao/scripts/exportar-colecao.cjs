#!/usr/bin/env node
/**
 * Exporta a coleção do Background Builder sem cliques humanos.
 *
 * Uso:
 *   node exportar-colecao.cjs --ficha "<arquivo .md ou .json>" --saida "<pasta>" [--url <endereço>] [--navegador msedge|chrome|chromium] [--visivel] [--sem-marca]
 *
 *   node exportar-colecao.cjs --listar-temas   (só mostra os temas que o Builder tem hoje)
 *
 * O que faz:
 *   1. Lê a Ficha Técnica (.md com bloco ```json no fim) ou um .json puro.
 *   2. Remove os campos só de saída (_appVersion, resolvedPalette, filtrosForaDoPainel)
 *      para o Builder não abrir o aviso de "ficha de versão anterior".
 *   3. Abre o Builder num navegador sem janela, carrega a ficha pelo campo
 *      "Abrir Ficha Técnica" e confere se o H1 foi aplicado.
 *   4. Clica em "Exportar coleção", espera a verificação de pixels e salva o ZIP.
 *      Com --sem-marca, antes liga o modo sem marca (white label) pelo atalho Ctrl+Alt+8.
 *
 * Requisito: o pacote "playwright" (npm). Por padrão usa o Microsoft Edge já
 * instalado no Windows, então não precisa baixar navegador.
 * Saída: imprime uma linha JSON com { ok, zip, paginas, versaoBuilder, avisos } ou { ok:false, erro }.
 */
const fs = require("fs");
const os = require("os");
const path = require("path");

function args() {
  const a = process.argv.slice(2);
  const out = { url: "https://backgroundbuilder.officetuning.ai/", navegador: "msedge", visivel: false };
  for (let i = 0; i < a.length; i++) {
    const k = a[i];
    if (k === "--ficha") out.ficha = a[++i];
    else if (k === "--saida") out.saida = a[++i];
    else if (k === "--url") out.url = a[++i];
    else if (k === "--navegador") out.navegador = a[++i];
    else if (k === "--visivel") out.visivel = true;
    else if (k === "--sem-marca") out.semMarca = true;
    else if (k === "--listar-temas") out.listarTemas = true;
  }
  if (!out.listarTemas && (!out.ficha || !out.saida)) {
    throw new Error('Informe --ficha "<arquivo>" e --saida "<pasta>" (ou só --listar-temas).');
  }
  return out;
}

/** Último bloco ```json que parseia (mesma regra do Builder) ou o arquivo inteiro, se for JSON. */
function lerColecao(arquivo) {
  const texto = fs.readFileSync(arquivo, "utf8");
  const blocos = [...texto.matchAll(/```json\s*([\s\S]*?)```/g)];
  for (let i = blocos.length - 1; i >= 0; i--) {
    try { return JSON.parse(blocos[i][1]); } catch { /* tenta o anterior */ }
  }
  return JSON.parse(texto);
}

function montarFicha(colecao) {
  const limpo = { ...colecao };
  for (const k of ["_appVersion", "_origem", "resolvedPalette", "filtrosForaDoPainel"]) delete limpo[k];
  if (typeof limpo.h1 !== "string" || !limpo.h1.trim()) throw new Error("A ficha precisa de h1.");
  const json = JSON.stringify(limpo, null, 2).replace(/`/g, "\\u0060");
  return { limpo, md: `# Ficha Técnica — ${limpo.h1}\n\n\`\`\`json\n${json}\n\`\`\`\n` };
}

/** playwright do projeto/NODE_PATH ou, se não houver, da pasta padrão ~/.bb-automacao. */
function carregarPlaywright() {
  try { return require("playwright"); } catch { /* tenta a pasta padrão */ }
  const padrao = path.join(os.homedir(), ".bb-automacao", "node_modules", "playwright");
  try { return require(padrao); } catch {
    throw new Error(`Playwright não instalado. Rode uma vez nesta máquina: npm install --prefix "${path.join(os.homedir(), ".bb-automacao")}" playwright`);
  }
}

const TENTATIVAS = 4;
const ESPERA_H1_MS = 10000;

/**
 * Entrega a ficha ao campo de "Abrir Ficha Técnica" até o H1 aparecer. Em carga lenta o
 * campo já está na página antes de o site ligar o tratamento dele, e o arquivo entregue
 * nessa hora se perde sem erro: por isso limpa o campo e tenta de novo.
 */
async function carregarFicha(page, arquivo, h1) {
  // Campo exato da ficha. O outro campo (".json,.md,...") é o importador de projeto de
  // outro endereço e abre uma janela diferente.
  const campo = page.locator('input[type=file][accept=".md,text/markdown"]');
  await campo.waitFor({ state: "attached", timeout: 30000 });
  for (let i = 0; i < TENTATIVAS; i++) {
    await campo.setInputFiles([]);
    await campo.setInputFiles(arquivo);
    const aplicou = await page.waitForFunction(
      (esperado) => [...document.querySelectorAll("input")].some((e) => e.value === esperado),
      h1,
      { timeout: ESPERA_H1_MS },
    ).then(() => true, () => false);
    if (aplicou) return;
  }
  throw new Error(`O Builder não aplicou a ficha (H1 não apareceu em ${TENTATIVAS} tentativas). Rode de novo; se repetir, confira a conexão e a ficha: a interface pode ter mudado.`);
}

const lerTemas = (page) => page.evaluate(() => {
  const lista = [...document.querySelectorAll("select")].find((s) => s.querySelector("optgroup"));
  if (!lista) return null;
  return { atual: lista.value, grupos: [...lista.querySelectorAll("optgroup")].map((g) => ({
    grupo: g.label.replace("●", "").trim(),
    temas: [...g.querySelectorAll("option")].map((t) => ({ chave: t.value, nome: t.textContent.trim() })),
  })) };
});

/** O Builder ignora, sem avisar, um tema que ele não conhece; aqui isso vira erro. */
async function conferirTema(page, tema) {
  if (!tema) return [];
  const lista = await lerTemas(page);
  if (!lista) return ["Tema: não achei a lista de temas do Builder para conferir o da ficha. Abra o PNG do Início e veja se a ilustração é a do tema pedido."];
  const chaves = lista.grupos.flatMap((g) => g.temas.map((t) => t.chave));
  if (!chaves.includes(tema)) {
    throw new Error(`O Builder não conhece o tema "${tema}" da ficha e usaria outro sem avisar. Temas de hoje: ${chaves.join(", ")}.`);
  }
  if (lista.atual !== tema) {
    throw new Error(`O Builder não aplicou o tema "${tema}" da ficha (ficou "${lista.atual}"). Rode de novo; se repetir, a interface pode ter mudado.`);
  }
  return [];
}

// O que o Builder corta sem avisar. Medido na 1.036: o cartão Fonte de Dados mostra 3 linhas.
function avisos(ficha) {
  const linhas = String(ficha.dataSources || "").split("\n").map((f) => f.trim()).filter(Boolean)
    .reduce((n, f) => n + Math.ceil(f.length / 52), 0); // linha longa quebra por volta de 52
  if (linhas <= 3) return [];
  return [`Fonte de Dados: cerca de ${linhas} linhas e o cartão da Sobre mostra 3; o resto é cortado com "…". `
    + "Junte ou encurte as fontes e confira o PNG da Sobre."];
}

async function main() {
  const o = args();
  const { chromium } = carregarPlaywright();
  const { limpo, md } = o.listarTemas ? {} : montarFicha(lerColecao(o.ficha));
  // pasta própria por execução: duas exportações ao mesmo tempo não disputam o mesmo arquivo
  const pastaTmp = md ? fs.mkdtempSync(path.join(os.tmpdir(), "bb-ficha-")) : null;
  const tmp = md ? path.join(pastaTmp, "ficha.md") : null;
  if (md) {
    fs.writeFileSync(tmp, md, "utf8");
    fs.mkdirSync(o.saida, { recursive: true });
  }

  const lancar = { headless: !o.visivel };
  if (o.navegador !== "chromium") lancar.channel = o.navegador;
  const browser = await chromium.launch(lancar);
  try {
    const ctx = await browser.newContext({ acceptDownloads: true, locale: "pt-BR", viewport: { width: 1600, height: 1000 } });
    // Sem a janela de boas-vindas.
    await ctx.addInitScript(() => { try { localStorage.setItem("bgbuilder.welcomeSeen", "1"); } catch { /* ignora */ } });
    const page = await ctx.newPage();
    const alertas = [];
    page.on("dialog", (d) => { alertas.push(d.message()); d.dismiss().catch(() => {}); });
    // Uma só navegação: o site mantém conexões abertas (métricas) e em algumas redes
    // "networkidle" nunca chega; espera por ele sem recarregar a página.
    await page.goto(o.url, { waitUntil: "domcontentloaded", timeout: 90000 });
    await page.waitForLoadState("networkidle", { timeout: 30000 }).catch(() => {});

    const lerVersao = () => page.evaluate(() => document.body.innerText.match(/v\d+\.\d+/)?.[0] ?? null);
    if (o.listarTemas) {
      const lista = await lerTemas(page);
      if (!lista) throw new Error("Não achei a lista de temas na página do Builder; a interface pode ter mudado.");
      console.log(JSON.stringify({ ok: true, versaoBuilder: await lerVersao(), temas: lista.grupos }));
      return;
    }

    const h1 = limpo.h1.trim();
    await carregarFicha(page, tmp, h1);
    const avisosTema = await conferirTema(page, limpo.theme);

    // Modo sem marca (white label): a assinatura vertical do rodapé sai dos PNGs
    if (o.semMarca) { await page.keyboard.press("Control+Alt+8"); await page.waitForTimeout(1500); }
    const versaoBuilder = await lerVersao();
    const botao = page.locator('[role=toolbar] button.bg-accent').first();
    const [download] = await Promise.all([
      page.waitForEvent("download", { timeout: 240000 }),
      botao.click(),
    ]).catch(async (e) => {
      const relatorio = await page.locator("[role=region]").first().innerText().catch(() => "");
      if (relatorio.includes("✗")) throw new Error(`ZIP bloqueado pela verificação de pixels:\n${relatorio}`);
      if (alertas.length) throw new Error(`Falha na exportação: ${alertas.join(" | ")}`);
      throw e;
    });
    // Mesmo nome que o Builder dá ao arquivo; sem caracteres proibidos no Windows.
    const nome = `${h1.replace(/[\\/:*?"<>|]/g, "-")} - Coleção.zip`;
    const zip = path.join(o.saida, nome);
    await download.saveAs(zip);
    const paginas = await page.$$eval("[role=region] tbody tr", (linhas) =>
      linhas.map((tr) => ({ pagina: tr.cells[0]?.innerText.trim(), ok: !tr.innerText.includes("✗") })));
    console.log(JSON.stringify({ ok: true, zip, paginas, versaoBuilder, avisos: [...avisosTema, ...avisos(limpo)] }));
  } finally {
    await browser.close();
    if (pastaTmp) fs.rmSync(pastaTmp, { recursive: true, force: true });
  }
}

main().catch((e) => {
  console.log(JSON.stringify({ ok: false, erro: String(e && e.message ? e.message : e) }));
  process.exit(1);
});
