#!/usr/bin/env python3
"""Ícones coloridos para o cartão longo, com a técnica das cenas: contorno escuro, formas pintadas em várias cores
e mancha de aquarela por trás. As cores saem do tema do relatório.

    python icones_cena.py "<pasta>" --tema "<Tema.json>" faturado=real entregas=caminhao no_prazo=caminhao+ok
    python icones_cena.py "<pasta>" --escuro "#071D41" --destaque "#FF8C42" pedidos=recibo
    python icones_cena.py --lista

Cada par é arquivo=desenho ou arquivo=desenho+selo (selo pequeno no canto: ok, x, mais, menos, moeda, relogio, percentual,
alerta, sobe, desce). Gera <arquivo>.png de 192 px (Edge ou Chrome sem janela) e previa.html, com os ícones grandes e em 53 px.
Nomes de arquivo sem acento. Um desenho por indicador: o script recusa o mesmo desenho duas vezes na mesma chamada.
"""
import argparse
import concurrent.futures
import json
import pathlib
import re
import sys
import tempfile

AZUL, OURO, BRANCO, CLARO, VERDE, MAGENTA, VERMELHO, CINZA = "#1E88E5", "#F2B233", "#FFFFFF", "#BFDDF8", "#2E9E5B", "#D6247F", "#E0263C", "#C9D3DE"
PELE = ("#F3C9A5", "#B87A4B", "#8A5535", "#E3A97C")
CABELO = ("#2B1B14", "#6B3E26")


def f(d, c, x=""):  # forma pintada, com contorno
    return f"<path d='{d}' fill='{c}' {x}/>"


def o(d, c=None, w=None):  # só traço
    return f"<path d='{d}' fill='none'" + (f" stroke='{c}'" if c else "") + (f" stroke-width='{w}'" if w else "") + "/>"


def s(d, c):  # só cor, sem contorno
    return f"<path d='{d}' fill='{c}' stroke='none'/>"


def b(x, y, r, c, e=""):
    return f"<circle cx='{x}' cy='{y}' r='{r}' fill='{c}' {e}/>"


def p(x, y, r, c):  # ponto sem contorno
    return b(x, y, r, c, "stroke='none'")


def pessoa(x, y, roupa, pele=PELE[0], k=1.0):
    return f(f"M{x - 9 * k} {y + 21 * k}c0 {-8 * k} {4 * k} {-11 * k} {9 * k} {-11 * k}s{9 * k} {3 * k} {9 * k} {11 * k}Z", roupa) + b(x, y, 6 * k, pele)


def texto(t, x, y, tam, c):
    return f"<text x='{x}' y='{y}' font-family='Arial' font-weight='700' font-size='{tam}' text-anchor='middle' fill='{c}' stroke='none'>{t}</text>"


CIFRAO = "M28.500 18.500c-1.500-3-9.500-3-9.500 1.500s10 3 10 8-8.500 4.500-10.500 1.500M24 12.500v3.500m0 16v3.500"
FOLHA_PAPEL = "M10 4h20l8 8v32H10Z"
RECIBO = "M10 4h28v40l-4.700-4-4.600 4-4.700-4-4.700 4-4.600-4-4.700 4Z"
ESTRELA = "M24 4l6 12.500 13.500 1.800-9.900 9.400 2.500 13.500L24 34.700l-12.100 6.500 2.500-13.500-9.900-9.400L18 16.500Z"


def desenhos(N, P):
    """N = cor escura do tema (contorno); P = destaque do tema."""
    A, Y, W, C, G, K, R, Z = AZUL, OURO, BRANCO, CLARO, VERDE, MAGENTA, VERMELHO, CINZA
    papel = f(FOLHA_PAPEL, W) + f("M30 4v8h8", C)
    linhas = o("M16 20h16M16 27h16M16 34h9", A)
    cal = f("M6 9h36v34H6Z", W) + f("M6 9h36v10H6Z", P) + o("M15 4v9M33 4v9")
    relogio = b(24, 24, 19, W) + s("M24 24V9a15 15 0 0113 22.500Z", P) + o("M24 9v2M24 37v2M9 24h2M37 24h2") + o("M24 24V13M24 24l8 5", w=3) + p(24, 24, 2.4, N)
    predio = f("M8 6h20v37H8Z", A) + f("M28 18h12v25H28Z", P) + "".join(s(f"M{x} {y}h4v4h-4Z", W) for x in (13, 20) for y in (11, 19, 27)) + s("M32 23h4v4h-4ZM32 31h4v4h-4Z", W) + f("M15 35h6v8h-6Z", Y) + o("M4 43h40")
    balao = lambda c: f("M5 6h38v27H25l-10 10V33H5Z", c)
    rosto = lambda c: b(24, 24, 19, c) + p(17, 19, 2.6, N) + p(31, 19, 2.6, N)
    barras = lambda alt, cor: "".join(f(f"M{5 + 8 * i} 42v-{h}h7v{h}Z", cor(i)) for i, h in enumerate(alt)) + o("M3 42h42")
    caminhao = f("M3 11h25v24H3Z", P) + f("M28 18h9l8 9v8H28Z", A) + s("M31 21h5l5 6H31Z", W) + s("M6 14h19v4H6Z", W) + b(12, 36, 5, W) + b(36, 36, 5, W) + p(12, 36, 1.8, N) + p(36, 36, 1.8, N)
    caixa = f("M24 4l18 9-18 9L6 13Z", Y) + f("M6 13l18 9v22L6 35Z", P) + f("M42 13l-18 9v22l18-9Z", A) + s("M13 9.500l18 9v6l4-2v-6L17 7.500Z", W) + o("M24 4l18 9-18 9L6 13ZM24 22v22")
    casa = f("M9 22h30v21H9Z", W) + f("M4 24L24 6l20 18Z", P) + f("M20 31h8v12h-8Z", A) + f("M31 9h5v9l-5-5Z", Y)
    livro = f("M24 11C18 6 10 6 4 8v31c6-2 14-2 20 3Z", W) + f("M24 11c6-5 14-5 20-3v31c-6-2-14-2-20 3Z", P) + o("M10 16c3-.5 6 0 9 2M10 23c3-.5 6 0 9 2", A) + o("M29 18c3-2 6-2.500 9-2M29 25c3-2 6-2.500 9-2", W)
    mapa = f("M4 10l13-5v33L4 43Z", G) + f("M17 5l14 5v33l-14-5Z", W) + f("M31 10l13-5v33l-13 5Z", A) + o("M21 26c3-5 5 2 8-4", P, 3)
    moeda = lambda t: b(24, 24, 19, Y) + b(24, 24, 14, "#FFD677", "stroke-width='1.600'") + t
    D = {
        # dinheiro
        "moeda": moeda(o(CIFRAO, w=3)), "real": moeda(texto("R$", 24, 30.5, 17, N)),
        "moedas": "".join(f(f"M{x} {y}v5c0 5 18 5 18 0v-5Z", c) + f"<ellipse cx='{x + 9}' cy='{y}' rx='9' ry='4' fill='#FFD677'/>" for x, y, c in ((4, 35, Y), (4, 28, P), (4, 21, Y), (25, 35, P), (25, 28, Y), (25, 21, P), (25, 14, Y), (25, 7, P))),
        "cedula": f("M3 12h42v25H3Z", G) + b(24, 24.5, 7.5, W) + texto("$", 24, 29.5, 13, N) + p(9, 18, 2, W) + p(39, 31, 2, W) + p(39, 18, 2, W) + p(9, 31, 2, W),
        "cofrinho": f("M8 24c0-9 8-13 17-13 4 0 7 1 9 2l6-3v8l4 4v8l-5 3-2 8h-7v-4H20v4h-7l-2-8c-2-2-3-5-3-9Z", P) + o("M8 24c-4 0-5-3-4-6") + p(35, 21, 1.9, N) + b(24, 7, 5, Y) + o("M20 17c3-1 6-1 8 0", W),
        "cartao": f("M3 9h42v30H3Z", P) + s("M4 15h40v7H4Z", N) + f("M8 28h9v6H8Z", Y) + o("M29 31h10", W, 3),
        "carteira": f("M8 13L34 4l4 9Z", G) + f("M4 13h36v29H4Z", P) + f("M30 22h15v11H30a5.500 5.500 0 010-11Z", Y) + p(32, 27.5, 2, N) + o("M9 18h16", W),
        "calculadora": f("M9 3h30v42H9Z", P) + f("M14 8h20v9H14Z", C) + "".join(p(x, y, 2.4, W if y < 37 else Y) for x in (16, 24, 32) for y in (24, 31, 38)),
        # documentos
        "recibo": f(RECIBO, W) + s("M11.200 5.200h25.600v7H11.200Z", P) + o("M16 19h16M16 25h16", A) + o("M16 31h7", A) + o("M28 31h4", Y, 3.4) + o(RECIBO),
        "documento": papel + linhas, "contrato": papel + o("M16 19h15M16 25h9", A) + f("M26 33l-3 12 6-3 6 3-3-12Z", A) + b(29, 31, 7, P) + p(29, 31, 2.6, W),
        "prancheta": f("M8 8h32v36H8Z", P) + f("M12 13h24v27H12Z", W) + f("M17 4h14v8H17Z", Y) + o("M16 20l2 2 4-4M16 30l2 2 4-4", G) + o("M26 21h7M26 31h7", A),
        "lista": f("M5 5h38v38H5Z", W) + b(13, 14, 3, P) + b(13, 24, 3, A) + b(13, 34, 3, Y) + o("M21 14h16M21 24h16M21 34h16"),
        "tarefas": f("M5 5h38v38H5Z", W) + o("M10 14l3 3 5-6M10 24l3 3 5-6M10 34l3 3 5-6", G, 2.8) + o("M24 14h13M24 24h13", A) + o("M24 34h13", P),
        "formulario": papel + b(17, 20, 2.6, P) + b(17, 28, 2.6, W) + b(17, 36, 2.6, Y) + o("M24 20h9M24 28h9M24 36h9", A),
        "requisicao": papel + o("M16 20h13M16 27h7", A) + f("M22 38l2-7 14-14 5 5-14 14Z", Y) + s("M38 17l5 5-3 3-5-5Z", P) + o("M22 38l2-7 14-14 5 5-14 14Z"),
        "copias": f("M4 4h24v28H4Z", Y) + f("M11 9h24v28H11Z", A) + f("M18 14h25v30H18Z", W) + o("M24 23h13M24 30h13M24 37h7", P),
        "envelope": f("M4 10h40v29H4Z", W) + f("M4 10l20 17 20-17Z", P) + o("M4 39l14-16M44 39L30 23") + b(39, 10, 5, Y),
        "caderno": f("M10 4h31v40H10Z", P) + f("M17 10h18v11H17Z", W) + o("M6 11h8M6 20h8M6 29h8M6 38h8") + o("M20 15.500h12", A) + s("M31 22h5v14l-2.500-3-2.500 3Z", Y),
        "pasta": f("M4 9h15l4 5h21v28H4Z", Y) + f("M9 12h28v14H9Z", W) + f("M4 20h40v22H4Z", P) + o("M17 31h14", W, 3.4),
        "cupom": f("M4 11h40v9a4.500 4.500 0 000 9v9H4v-9a4.500 4.500 0 000-9Z", P) + o("M17 13v23", W, 2.4) + f(f"M30.500 16l2.500 5 5.500.800-4 3.900 1 5.500-5-2.700-5 2.700 1-5.500-4-3.900 5.500-.800Z", Y),
        # comércio
        "etiqueta": f("M5 6h18l21 21-17 17L5 23Z", P) + b(14, 15, 3.6, W) + o("M22 23l8 8M27 18l8 8", W, 2.6),
        "etiqueta_desconto": f("M5 6h18l21 21-17 17L5 23Z", Y) + b(13, 14, 3.2, W) + o("M18 31L31 24", w=2.8) + b(20, 24, 2.7, P) + b(29, 31, 2.7, P),
        "etiqueta_lupa": f("M5 6h18l19 19-17 17L5 23Z", Y) + b(13, 14, 3.2, W) + o("M37 37l7 7", w=4.4) + b(31, 31, 8.5, C) + o("M31 27v8M27 31h8", P, 2.8),
        "carrinho": f("M12 12h32l-5 18H16Z", P) + o("M3 6h7l7 30h22", w=3) + o("M22 13l2 16M32 13l-1 16M14 20h28", W, 2) + o("M12 12h32l-5 18H16Z") + b(19, 40, 3.6, Y) + b(36, 40, 3.6, Y),
        "sacola": f("M8 15h32l3 29H5Z", P) + o("M16 20v-6a8 8 0 0116 0v6", w=3) + s("M15 27h18v11H15Z", W) + o("M19 32l4 4 7-7", G, 3),
        "caixa": caixa, "caixas": f("M15 5h18v17H15Z", Y) + f("M4 24h19v18H4Z", P) + f("M25 24h19v18H25Z", A) + s("M21 6h6v6h-6ZM10.500 25h6v6h-6ZM31.500 25h6v6h-6Z", W) + o("M15 5h18v17H15ZM4 24h19v18H4ZM25 24h19v18H25Z"),
        "loja": f("M7 20h34v23H7Z", W) + "".join(f(f"M{4 + 8 * i} 7h8v10a4 4 0 01-8 0Z", P if i % 2 == 0 else W) for i in range(5)) + f("M27 28h9v15h-9Z", A) + f("M12 28h10v8H12Z", Y),
        "camiseta": f("M17 6L4 13l4 11 6-2v21h20V22l6 2 4-11-13-7c-2 5-12 5-14 0Z", P) + s("M20 24h8v3h-8ZM20 30h8v3h-8Z", W) + o("M17 6c2 5 12 5 14 0", Y, 3),
        "sorvete": f("M14 24l10 21 10-21Z", Y) + o("M18 26l9 12M30 26l-9 12", w=1.6) + f("M11 25c-3-7 2-11 5-11 0-6 4-9 8-9s8 3 8 9c3 0 8 4 5 11Z", P) + f("M16 14c0-6 4-9 8-9s8 3 8 9c-3 4-6-1-8 1s-5 3-8-1Z", W) + b(24, 5, 3, R),
        "gota": f("M24 3c10 13 14 19 14 26a14 14 0 01-28 0c0-7 4-13 14-26Z", A) + o("M16 29c0 5 3 8 7 8", W, 3),
        # logística
        "caminhao": caminhao, "estrada": f("M17 5h14l13 38H4Z", N) + s("M3 43h9L19 5h-4ZM45 43h-9L29 5h4Z", G) + o("M24 9v5M24 20v7M24 33v8", Y, 3.4) + o("M17 5h14l13 38H4Z"),
        "rota": o("M12 40h19a6.500 6.500 0 000-13H18a6 6 0 010-12h8", A, 4) + b(10, 40, 4, Y) + f("M36 22s-7-7-7-12a7 7 0 0114 0c0 5-7 12-7 12Z", P) + p(36, 10, 2.4, W),
        "peso": b(24, 10, 6, Y) + f("M13 16h22l7 28H6Z", P) + texto("kg", 24, 36, 15, W),
        "peso_moeda": f("M11 20h18l5 24H6Z", P) + b(20, 14, 5, W) + texto("kg", 20, 37, 12, W) + b(36, 15, 9.5, Y) + texto("$", 36, 20, 14, N),
        "cubo": f("M25 9l15 7-15 7-15-7Z", C) + f("M10 16l15 7v18l-15-7Z", A) + f("M40 16l-15 7v18l15-7Z", P) + o("M4 15v20M2 17l2-3 2 3M2 33l2 3 2-3", w=2),
        "cubo_moeda": f("M20 11l15 7-15 7-15-7Z", C) + f("M5 18l15 7v18L5 36Z", A) + f("M35 18l-15 7v18l15-7Z", P) + b(36, 13, 9.5, Y) + texto("$", 36, 18, 14, N),
        "palete": f("M8 21h15v14H8Z", P) + f("M25 21h15v14H25Z", A) + f("M16 6h16v14H16Z", Y) + f("M4 36h40v4H4Z", "#B87A4B") + o("M8 40v4M24 40v4M40 40v4", w=3.2) + s("M22 7h4v5h-4ZM13 22h4v5h-4ZM30 22h4v5h-4Z", W),
        "escudo": f("M24 3l17 6v13c0 11-7 18-17 23C14 40 7 33 7 22V9Z", P) + s("M24 6v35.500C16 37 10 31 10 22V11Z", W) + o("M16 23l6 6 11-12", G, 4) + o("M24 3l17 6v13c0 11-7 18-17 23C14 40 7 33 7 22V9Z"),
        # tempo
        "relogio": relogio, "despertador": o("M11 41l-4 4M37 41l4 4", w=3) + b(24, 27, 16, W) + f("M4 14A8 8 0 0116 6ZM44 14A8 8 0 0032 6Z", P) + o("M24 17v10l7 4", R, 3) + p(24, 27, 2.2, N),
        "cronometro": o("M19 4h10M24 4v7M37 13l3-3", w=3.2) + b(24, 28, 16, W) + s("M24 28V16a12 12 0 0110.400 18Z", P) + o("M24 28V17M24 28l8 5") + p(24, 28, 2, N),
        "relogio_veloz": o("M3 16h9M1 24h9M3 32h9", P, 3) + b(28, 24, 16, W) + s("M28 24V12a12 12 0 0112 12Z", G) + o("M28 24V14M28 24h8", w=3) + p(28, 24, 2.2, N),
        "ampulheta": f("M14 7c0 11 8 12 8 17s-8 6-8 17h20c0-11-8-12-8-17s8-6 8-17Z", W) + s("M17 14h14c-1 4-5 6-7 9-2-3-6-5-7-9ZM16 40c1-6 5-6 8-9 3 3 7 3 8 9Z", P) + o("M24 23v8", P) + o("M14 7c0 11 8 12 8 17s-8 6-8 17M34 7c0 11-8 12-8 17s8 6 8 17") + f("M10 4h28v4H10ZM10 40h28v4H10Z", Y),
        "calendario": cal + "".join(p(x, y, 2.4, A if (x, y) != (33, 35) else P) for x in (15, 24, 33) for y in (27, 35)),
        "calendario_dia": cal + s("M27 29h10v9H27Z", Y) + o("M12 26h8M12 33h8M27 29h10v9H27Z", w=2),
        "calendario_ok": cal + o("M15 31l6 6 12-12", G, 4.2), "calendario_x": cal + o("M17 25l14 13M31 25L17 38", R, 4.2),
        "calendario_moeda": cal + b(24, 31, 8.500, Y) + texto("$", 24, 36, 13, N),
        "ciclo": o("M40 18A17 17 0 0010 14M8 30a17 17 0 0030 4", w=5.4) + o("M40 18A17 17 0 0010 14", P, 3) + o("M8 30a17 17 0 0030 4", A, 3) + f("M4 15l12 2-6-11Z", P) + f("M44 33l-12-2 6 11Z", A) + b(24, 24, 7, Y) + o("M24 20v4l3 2", w=2),
        "troca": f("M4 16h26V9l14 11-14 0H4Z", P) + f("M44 32H18v7L4 28l14 0h26Z", A),
        "giro": o("M40 18A17 17 0 0010 14M8 30a17 17 0 0030 4", w=5.4) + o("M40 18A17 17 0 0010 14", P, 3) + o("M8 30a17 17 0 0030 4", A, 3) + f("M4 15l12 2-6-11Z", P) + f("M44 33l-12-2 6 11Z", A) + pessoa(24, 19, Y, PELE[1], .72),
        "repeticao": f("M8 20a14 14 0 0126-5l4-4v13H25l4-4a8 8 0 00-15 1Z", P) + f("M40 28a14 14 0 01-26 5l-4 4V24h13l-4 4a8 8 0 0015-1Z", A),
        # pessoas
        "pessoas": pessoa(13, 17, A) + pessoa(35, 17, Y, PELE[3]) + f("M13 43c0-10 5-14 11-14s11 4 11 14Z", P) + b(24, 20, 7.5, PELE[1]),
        "duas_pessoas": pessoa(16, 14, A, PELE[1], 1.25) + pessoa(33, 18, P, PELE[0], 1.12),
        "pessoa": f("M9 44c0-11 6-16 15-16s15 5 15 16Z", P) + b(24, 17, 10, PELE[1]) + f("M14 15c0-8 4-11 10-11s10 3 10 11c-4-4-6-4-10-4s-6 0-10 4Z", CABELO[0]),
        "cliente": pessoa(20, 13, A, PELE[3], 1.45) + f("M28 26h15l2 18H26Z", P) + o("M32 30v-4a3.500 3.500 0 017 0v4"),
        "mulher": f("M12 43c0-10 5-14 12-14s12 4 12 14Z", K) + f("M30 12c9-3 13 3 11 9-1 4 1 6 3 7-6 3-11-1-11-7 0-3 0-6-3-9Z", CABELO[1]) + b(24, 20, 8.5, PELE[0]) + f("M15 21c-2-9 4-13 10-13 5 0 9 4 8 11-5 0-9-2-11-5-1 3-4 6-7 7Z", CABELO[1]),
        "homem": f("M12 43c0-10 5-14 12-14s12 4 12 14Z", A) + b(24, 19, 8.5, PELE[1]) + f("M15 18c0-8 4-11 9-11s9 3 9 11c-3-4-5-4-9-4s-6 0-9 4Z", CABELO[0]),
        "idosos": f("M11 44c0-11 5-15 13-15s13 4 13 15Z", P) + b(24, 19, 9.5, PELE[0]) + f("M14 18c-3-9 4-14 10-14s13 5 10 14c-3-1-4-5-10-5s-7 4-10 5Z", "#DDE3EA") + b(20, 20, 3.2, W, "stroke-width='1.600'") + b(28, 20, 3.2, W, "stroke-width='1.600'"),
        "mae": f("M10 44c0-11 5-15 13-15s13 4 13 15Z", K) + f("M13 20C10 9 16 5 23 5s13 4 10 15l2 9H11Z", CABELO[0]) + b(23, 18, 7.6, PELE[1]) + f("M22 41c0-7 4-9 9-9s9 3 7 9-14 5-16 0Z", W) + b(33, 31, 5, PELE[3]),
        "gravata": f("M7 44c0-11 6-15 17-15s17 4 17 15Z", N) + s("M17 30l7 11 7-11-7-1Z", W) + f("M22 31h4l2 9-4 4-4-4Z", P) + b(24, 17, 9.5, PELE[3]) + f("M14 15c0-8 5-11 10-11s10 3 10 11c-5-1-8-3-10-5-2 3-6 5-10 5Z", CABELO[1]),
        "lider": f("M9 44c0-10 6-14 15-14s15 4 15 14Z", A) + b(24, 23, 8.500, PELE[1]) + f("M14 15L12 4l7 4 5-6 5 6 7-4-2 11Z", Y),
        "equipe": o("M24 17v7M10 32v-6h28v6") + b(24, 11, 7, Y) + pessoa(10, 32, P, PELE[0], .62) + pessoa(24, 32, A, PELE[1], .62) + pessoa(38, 32, P, PELE[3], .62) + texto("★", 24, 15.5, 11, N),
        "cracha": o("M17 3l7 8 7-8", P, 4) + f("M9 11h30v33H9Z", W) + s("M10 12h28v6H10Z", A) + pessoa(24, 24, P, PELE[1], .72) + o("M9 11h30v33H9Z") + o("M17 41h14", w=1),
        "entrevista": pessoa(13, 24, A, PELE[1], .95) + f("M21 5h23v16H33l-7 7v-7h-5Z", P) + o("M26 11h13M26 15.500h8", W),
        "acesso": b(18, 7, 4.4, Y) + o("M18 14v13h13l6 13h5", w=7) + o("M18 14v13h13l6 13h5", A, 3.600) + o("M18 20h11", w=6) + o("M18 20h11", A, 2.800) + o("M13 22a12 12 0 1018 16", w=6) + o("M13 22a12 12 0 1018 16", P, 3),
        # grupos de cor ou raça: a pele é a informação, a roupa é a do tema
        **{f"grupo_{k}": pessoa(13, 17, A, t[0]) + pessoa(35, 17, Y, t[1]) + f("M13 43c0-10 5-14 11-14s11 4 11 14Z", P) + b(24, 20, 7.5, t[0]) for k, t in (("claro", ("#F6D7BD", "#EFC3A0")), ("escuro", ("#5F3A26", "#A56B43")), ("medio", ("#EBC08B", "#B5713F")))},
        "diversidade": b(17, 18, 12, A, "fill-opacity='.85'") + b(31, 18, 12, Y, "fill-opacity='.85'") + b(24, 30, 12, P, "fill-opacity='.85'"),
        # lugares
        "predio": predio, "cidade": f("M4 20h12v23H4Z", P) + f("M16 7h15v36H16Z", A) + f("M31 15h13v28H31Z", Y) + "".join(s(f"M{x} {y}h3.500v3.500h-3.500Z", W) for x, y in ((8, 25), (8, 32), (19, 12), (25, 12), (19, 19), (25, 19), (19, 26), (25, 26), (35.5, 20), (35.5, 27), (35.5, 34))) + o("M2 43h44"),
        "casa": casa, "casas": f("M3 25h19v18H3Z", W) + f("M1 26L12 14l12 12Z", P) + f("M26 20h19v23H26Z", W) + f("M24 21L35 7l12 14Z", A) + s("M9 32h6v11H9Z", Y) + s("M32 28h7v6h-7Z", Y) + o("M9 43V32h6v11M32 28h7v6h-7Z"),
        "vila": f("M3 27h16v16H3Z", P) + f("M19 19h13v24H19Z", Y) + f("M32 27h13v16H32Z", A) + f("M8 14h12v13H8Z", W) + s("M7 33h5v5H7ZM23 25h5v5h-5ZM36 33h5v5h-5ZM12 18h4v4h-4Z", N) + o("M1 43h46"),
        "pino": f("M24 45S8 30 8 18a16 16 0 0132 0c0 12-16 27-16 27Z", P) + b(24, 18, 6.5, W), "pino_mapa": f("M4 28l12-4 16 5 12-4v15l-12 4-16-5-12 4Z", G) + f("M25 34S14 22 14 13a11 11 0 0122 0c0 9-11 21-11 21Z", P) + b(25, 13, 4.4, W),
        "mapa": mapa, "bandeira_mapa": f("M4 30l12-4 16 5 12-4v13l-12 4-16-5-12 4Z", G) + o("M20 35V4", w=3.4) + f("M20 5h20l-5 7 5 7H20Z", P),
        "globo": b(24, 23, 18, A) + s("M12 13c4-6 10-8 14-6 0 5-4 5-4 9s-6 3-8 7c-3-2-4-6-2-10ZM28 20c5-2 10 0 12 4-1 7-5 10-9 13-4-2-1-7-4-9-2-3-1-7 1-8Z", G) + b(24, 23, 18, "none") + o("M16 45h16"),
        "globo_pessoas": b(24, 18, 15, A) + s("M14 12c4-6 9-6 12-5 0 4-4 4-4 8s-5 3-7 6c-2-2-3-6-1-9ZM28 16c4-2 8 0 9 3-1 5-4 8-8 10-3-2 0-5-3-7-1-3 0-5 2-6Z", G) + b(24, 18, 15, "none") + pessoa(14, 30, P, PELE[1], .72) + pessoa(34, 30, Y, PELE[0], .72),
        "templo": f("M4 18L24 5l20 13Z", P) + "".join(f(f"M{x} 21h5v15h-5Z", W) for x in (9, 21.5, 34)) + f("M5 37h38v6H5Z", Y) + p(24, 13, 2.4, W),
        "banco": f("M4 18L24 5l20 13Z", A) + "".join(f(f"M{x} 21h5v15h-5Z", W) for x in (8, 35)) + b(24, 28, 7.5, Y) + texto("$", 24, 32.5, 12, N) + f("M5 37h38v6H5Z", P),
        "parque": f("M4 38c8-6 32-6 40 0v5H4Z", G) + f("M13 27h4v13h-4Z", "#8A5535") + b(15, 18, 11, "#58B368") + f("M27 31h17v3H27ZM30 34v6M41 34v6", P) + b(36, 11, 5, Y),
        "arvore": f("M21 28h6v16h-6Z", "#8A5535") + f("M24 3c8 0 12 5 12 9 5 1 7 5 7 9 0 6-5 10-11 10H16C10 31 5 27 5 21c0-4 2-8 7-9 0-4 4-9 12-9Z", G) + p(17, 19, 2, W) + p(29, 14, 2, W) + p(31, 24, 2, Y),
        "folha": f("M7 41C3 20 16 5 43 5c1 26-13 39-32 33Z", G) + o("M6 44C13 30 22 21 34 14M18 29V19M25 23l8 3", W, 2.4),
        "chamine": f("M6 43l3-20h9l2 20Z", P) + f("M20 43V29l10 6v-6l12 6v8Z", A) + b(17, 14, 5, Z) + b(25, 9, 6, Z) + b(35, 8, 4.6, Z) + s("M25 38h4v3h-4ZM33 38h4v3h-4Z", Y),
        "hotel": f("M4 12v31M44 30v13", N) + o("M4 11v32M44 29v14", w=3.4) + f("M4 27h40v9H4Z", P) + f("M9 19h12v8H9Z", W) + f("M21 21c12-2 23 0 23 6H21Z", A) + p(36, 11, 5, Y),
        "sineta": f("M7 34a17 17 0 0134 0Z", Y) + b(24, 13, 3.4, P) + f("M4 34h40v6H4Z", P) + o("M14 30c1-5 4-7 7-8", W, 2.8),
        "berco": f("M7 21h34v15H7Z", W) + o("M14 21v15M21 21v15M28 21v15M35 21v15", A, 2.6) + f("M5 18h38v4H5Z", P) + o("M7 22v20M41 22v20", w=3.2) + b(24, 9, 5, PELE[3]) + p(22.4, 9, .9, N) + p(25.6, 9, .9, N),
        "blocos": f("M15 5h18v17H15Z", Y) + f("M5 23h18v18H5Z", P) + f("M25 23h18v18H25Z", A) + texto("A", 24, 18.5, 13, N) + texto("B", 14, 37, 13, W) + texto("C", 34, 37, 13, W),
        "semaforo": f("M14 3h20v38H14Z", N) + b(24, 10.5, 4.6, R) + b(24, 22, 4.6, Y) + b(24, 33.5, 4.6, G) + o("M24 41v5", w=4), "xicara": f("M36 21c10-3 10 12-1 11Z", W) + f("M7 18h30v11c0 8-5 11-11 11h-8C12 40 7 37 7 29Z", P) + o("M15 5c-3 3 3 5 0 8M23 5c-3 3 3 5 0 8M31 5c-3 3 3 5 0 8", A) + o("M4 44h36", w=3),
        "talheres": b(24, 24, 15, W) + b(24, 24, 9, P) + o("M5 6v10c0 4 6 4 6 0V6M8 6v36", w=2.6) + f("M43 5c-5 3-6 12-5 20h5Z", A) + o("M43 5v37", w=2.6),
        # metas e qualidade
        "alvo": b(22, 26, 18, W) + b(22, 26, 12, P) + b(22, 26, 6, W) + p(22, 26, 2.6, P) + o("M22 26L38 10", w=3) + f("M36 12l1-7 5-3v5h5l-4 5Z", Y),
        "bandeira": o("M11 4v41", w=3.4) + f("M11 6c10-5 17 5 30 0v20c-13 5-20-5-30 0Z", P) + s("M16 11c5-1 9 1 13 2v4c-4-1-8-3-13-2Z", W) + b(11, 4, 2.4, Y),
        "bandeira_alerta": o("M9 4v41", w=3.4) + f("M9 6c9-5 16 5 27 0v18c-11 5-18-5-27 0Z", P) + b(34, 33, 10.5, R) + o("M34 27v7M34 39v.100", W, 3.4),
        "bandeira_ok": o("M9 4v41", w=3.4) + f("M9 6c9-5 16 5 27 0v18c-11 5-18-5-27 0Z", P) + b(34, 33, 10.5, G) + o("M29 33l4 4 6-7", W, 3.2),
        "bandeira_moeda": o("M9 4v41", w=3.4) + f("M9 6c9-5 16 5 27 0v18c-11 5-18-5-27 0Z", A) + b(34, 33, 10.5, Y) + texto("$", 34, 38.500, 15, N),
        "trofeu": o("M14 10H6c0 9 4 13 10 13M34 10h8c0 9-4 13-10 13") + f("M13 5h22v15a11 11 0 01-22 0Z", Y) + f("M22 31h4v7h-4Z", Y) + f("M14 38h20v6H14Z", P) + s("M24 10l2 4 4.500.500-3.300 3 1 4.500-4.200-2.300-4.200 2.300 1-4.500-3.300-3 4.500-.500Z", W),
        "medalha": f("M10 4h11l5 14h-9Z", A) + f("M38 4H27l-5 14h9Z", P) + b(24, 31, 13, Y) + s("M24 23l2.500 5 5.500.700-4 3.800 1 5.500-5-2.700-5 2.700 1-5.500-4-3.800 5.500-.700Z", W),
        "presente": f("M7 20h34v24H7Z", P) + f("M4 13h40v8H4Z", A) + s("M21 14h6v29h-6Z", Y) + o("M24 13C18 0 8 6 14 13M24 13c6-13 16-7 10 0", w=3) + o("M7 21h34v23H7ZM4 13h40v8H4Z"),
        "estrela": f(ESTRELA, Y) + s("M24 11l4 8.300 5 .700L24 28Z", W), "coroa": f("M7 36L4 12l11 9 9-16 9 16 11-9-3 24Z", Y) + f("M7 36h34v6H7Z", P) + p(24, 28, 3, P) + p(14, 30, 2, A) + p(34, 30, 2, A),
        "estrela_grafico": f("M5 30h8v13H5Z", A) + f("M16 22h8v21h-8Z", P) + f("M27 32h8v11h-8Z", A) + f("M34 3l3.300 6.700 7.400 1.100-5.400 5.200 1.300 7.400L34 19.900l-6.600 3.500 1.300-7.400-5.400-5.200 7.400-1.100Z", Y) + o("M2 43h42"),
        "alerta": f("M24 4l21 38H3Z", Y) + o("M24 17v12M24 35.500v.100", w=4), "alerta_moeda": f("M18 6l16 30H2Z", Y) + o("M18 16v10M18 31v.100", w=3.4) + b(35, 33, 10, P) + texto("$", 35, 38.500, 14, W),
        "fogo": f("M25 3c2 8 14 13 14 26a15 15 0 01-30 0c0-6 3-9 6-13 1 4 3 5 5 6 0-7 1-13 5-19Z", R) + s("M24 24c2 4 7 6 7 12a7 7 0 01-14 0c0-5 5-7 7-12Z", Y), "cadeado_aberto": o("M15 21v-7a9 9 0 0118-2", w=6.4) + o("M15 21v-7a9 9 0 0118-2", Z, 2.6) + f("M8 21h32v23H8Z", P) + b(24, 30, 3.4, Y) + o("M24 33v5", w=3),
        "termometro": f("M17 9a5 5 0 0110 0v19a9 9 0 11-10 0Z", W) + s("M19.500 17h5v13a6.500 6.500 0 11-5 0Z", P) + o("M32 10h9M32 17h6M32 24h9", A, 2.8) + o("M17 9a5 5 0 0110 0v19a9 9 0 11-10 0Z"),
        "bateria": f("M3 13h36v23H3Z", W) + f("M39 20h5v9h-5Z", Y) + s("M7 17h7v15H7Z", G) + s("M16 17h7v15h-7Z", A) + s("M25 17h7v15h-7Z", P), "telescopio": o("M20 26L9 45M24 26l11 19M22 26v18", w=3) + f("M5 22L34 6l6 11-30 14Z", P) + f("M32 4l5-2 9 15-5 3Z", A) + b(22, 27, 3.6, Y) + texto("✦", 10, 11, 12, Y),
        "progresso": f("M3 18h42v14H3Z", W) + s("M6 21h24v8H6Z", P) + f("M30 3l6 9h-4v5h-4v-5h-4Z", Y) + o("M8 38v3M19 38v3M30 38v3M41 38v3", A),
        "curtir": f("M3 21h10v22H3Z", A) + f("M13 23l8-18c5-1 7 3 6 8l-1 6h12c4 0 6 3 5 7l-3 13c-1 3-3 4-5 4H13Z", Y),
        # rostos e conversa
        "sorriso": rosto(Y) + s("M14 27h20c-1 7-5 9-10 9s-9-2-10-9Z", W) + o("M14 27h20c-1 7-5 9-10 9s-9-2-10-9Z"), "neutro": rosto(C) + o("M16 31h16", w=3), "triste": rosto("#F08A8A") + o("M15 34c3-6 15-6 18 0", w=3),
        "balao": balao(P) + o("M12 15h24M12 23h16", W, 3), "balao_ok": balao(A) + o("M15 20l6 6 12-13", W, 4.2), "balao_mais": balao(G) + o("M24 12v15M16.500 19.500h15", W, 4.2), "balao_menos": balao(R) + o("M16 19.500h16", W, 4.2),
        "espelho": f("M21 34h6v10h-6Z", Y) + f"<ellipse cx='24' cy='19' rx='15' ry='17' fill='{P}'/><ellipse cx='24' cy='19' rx='10.500' ry='12.500' fill='{C}'/>" + pessoa(24, 15.5, A, PELE[1], .72),
        "medidor": f("M4 36a20 20 0 0140 0Z", W) + o("M9 34a15 15 0 015-10", R, 4.6) + o("M18 21a15 15 0 0112 0", Y, 4.6) + o("M34 24a15 15 0 015 10", G, 4.6) + o("M24 36l9-12", w=3.2) + b(24, 36, 3.4, P) + o("M4 36a20 20 0 0140 0Z"),
        "velocimetro": b(24, 25, 19, W) + o("M11 31a14 14 0 1126 0", P, 5) + o("M24 27l7-9", w=3.4) + b(24, 27, 3.4, Y) + s("M17 35h14v4H17Z", A),
        # análise
        "percentual": b(24, 24, 20, P) + o("M15 33L33 15", W, 3.4) + b(17, 17, 4, W, "stroke='none'") + b(31, 31, 4, W, "stroke='none'"),
        "pizza": b(23, 25, 18, C) + f("M23 25V7a18 18 0 0118 18Z", P) + f("M23 25h18a18 18 0 01-9 15.600Z", Y) + o("M23 25L10 38"),
        "pizza_fatia": b(21, 27, 17, A) + f("M27 21V3a18 18 0 0118 18Z", P), "rosca": b(24, 24, 20, C) + s("M24 4a20 20 0 0117 30.500L24 24Z", P) + b(24, 24, 9, W) + o("M24 4v11M41 34.500L31.700 28.700") + b(24, 24, 20, "none"),
        "metade": b(24, 24, 20, W) + s("M24 4a20 20 0 000 40Z", P) + o("M24 4v40") + b(24, 24, 20, "none") + texto("½", 34, 31, 17, N),
        "subida": f("M4 5h40v38H4Z", W) + o("M10 34l9-10 7 6 12-15", P, 4) + f("M30 12h11v11Z", P) + o("M10 38h28", A), "linha": f("M4 5h40v38H4Z", W) + s("M8 34l9-9 7 5 9-13 7 5v16H8Z", C) + o("M8 34l9-9 7 5 9-13 7 5", P, 3.4) + b(33, 17, 3, Y),
        "barras_subida": f("M4 43h9v-9H4Z", Y) + f("M15 43h9V27h-9Z", A) + f("M26 43h9V20h-9Z", Y) + f("M37 43h8V12h-8Z", P) + o("M5 25L27 6M17 5h11v10", P, 3.6), "barras_descida": f("M4 43h9V12H4Z", P) + f("M15 43h9V20h-9Z", Y) + f("M26 43h9V28h-9Z", A) + f("M37 43h8v-8h-8Z", Y) + o("M19 6l22 18M42 14v11H31", G, 3.6), "balanca": o("M24 6v36", w=3.4) + f("M14 40h20v4H14Z", P) + o("M7 12h34", w=3.4) + b(24, 7, 3.6, Y) + o("M10 12L4 28M10 12l7 16M38 12l-7 16M38 12l6 16", w=1.8) + f("M3 28h15a7.500 7.500 0 01-15 0Z", A) + f("M30 28h15a7.500 7.500 0 01-15 0Z", P),
        "funil": f("M4 6h40L30 24v14l-12 6V24Z", P) + s("M8.500 8h31l-4 5h-23Z", W) + s("M20 25h8v5h-8Z", Y) + o("M4 6h40L30 24v14l-12 6V24Z"), "funil_pessoa": f("M4 20h40L30 33v7l-12 5V33Z", P) + pessoa(24, 7, A, PELE[1], .62) + pessoa(11, 9, Y, PELE[0], .55) + pessoa(37, 9, Y, PELE[3], .55),
        "ima": f("M7 6h11v18a6 6 0 0012 0V6h11v18a17 17 0 01-34 0Z", P) + s("M8.200 7.200h8.600v7H8.200ZM31.200 7.200h8.600v7h-8.600Z", W) + o("M7 15h11M30 15h11") + p(24, 6, 1.8, Y) + p(24, 13, 1.8, Y),
        "lupa": o("M32 32l12 12", w=6) + b(20, 20, 16, C) + f("M13 27v-6h4v6ZM19 27V14h4v13ZM25 27V18h3v9Z", P, "stroke-width='1.600'"), "engrenagem": f("M20 3h8l1 6 5 2 5-3 5 6-4 5 1 5 5 2-2 8-6 0-4 4 1 6-7 3-4-5h-4l-4 5-7-3 1-6-4-4-6 0-2-8 5-2 1-5-4-5 5-6 5 3 5-2Z", A) + b(24, 24, 8, Y),
        "celular": f("M12 3h24v42H12Z", N) + s("M14.500 8h19v29h-19Z", W) + p(24, 41, 1.8, W) + f("M18 17h14l-2 9H20Z", P) + o("M15.500 13h2l3 16h9") + p(22, 32.500, 2, Y) + p(28, 32.500, 2, Y),
        "soma": f("M5 5h38v38H5Z", P) + o("M33 14H16l9 10-9 10h17", W, 4.2), "minimo": barras((26, 20, 9, 23, 30), lambda i: P if i == 2 else C) + o("M24.500 8v15M20 19l4.500 5 4.500-5", P, 3.2),
        "maximo": barras((14, 19, 28, 17, 11), lambda i: P if i == 2 else C) + f("M24.500 1l2 4 4.400.600-3.200 3 .800 4.400-4-2-4 2 .800-4.400-3.200-3 4.400-.600Z", Y, "stroke-width='1.600'"), "media": barras((14, 30, 20, 35, 24), lambda i: A if i % 2 else C) + o("M2 19h44", w=5) + o("M2 19h44", P, 2.8),
        "mediana": barras((10, 17, 24, 31, 38), lambda i: P if i == 2 else C) + b(24.5, 10, 4, Y), "desvio": f("M3 40c10 0 11-31 21-31s11 31 21 31Z", C) + s("M16 40V24c2-8 5-14 8-14s6 6 8 14v16Z", P) + o("M24 9v31", W, 2) + o("M3 40c10 0 11-31 21-31s11 31 21 31Z") + o("M12 45h24M15 42l-4 3 4 3M33 42l4 3-4 3", w=1.8),
        "quartil_1": barras((12, 18, 25, 32, 38), lambda i: P if i < 1 else C) + b(8.5, 22, 4, Y), "quartil_3": barras((12, 18, 25, 32, 38), lambda i: P if i == 3 else (A if i < 3 else C)),
        "concentracao": f("M5 5h38v38H5Z", W) + s("M6 42C28 40 40 28 42 6Z", P) + o("M6 42L42 6", w=1.800) + o("M6 42C28 40 40 28 42 6", w=2.6) + o("M5 5h38v38H5Z"), "topo_5": f("M24 4l6 11H18Z", P) + f("M17 17h14l5 10H12Z", C) + f("M11 29h26l7 14H4Z", C), "topo_10": f("M24 4l6 11H18Z", P) + f("M17 17h14l5 10H12Z", Y) + f("M11 29h26l7 14H4Z", C),
        "primeiro_segundo": f("M5 9h17v34H5Z", P) + f("M27 27h15v16H27Z", A) + texto("1º", 13.5, 24, 13, W) + texto("2º", 34.5, 39, 11, W) + o("M2 43h44"), "podio": f("M16 17h16v26H16Z", P) + f("M3 26h13v17H3Z", A) + f("M32 31h13v12H32Z", Y) + texto("1", 24, 32, 14, W) + texto("2", 9.5, 40, 11, W) + b(24, 9, 5.500, Y),
        # estudo, cultura e saúde
        "livro": livro, "livros": f("M5 7h10v36H5Z", P) + f("M15 11h10v32H15Z", Y) + f("M26 12l9-3 10 32-9 3Z", A) + s("M7 13h6v4H7ZM17 17h6v4h-6Z", W) + o("M29 18l6-2", W, 3), "autor": papel + o("M16 21h12M16 28h8", A) + f("M20 41c4-16 12-27 25-31-1 15-9 23-20 27Z", P) + o("M20 43c4-12 10-20 17-26", w=1.8),
        "diploma": f("M12 23v11c5 6 19 6 24 0V23Z", A) + f("M2 18L24 7l22 11-22 11Z", P) + o("M41 21v12", Y, 3) + p(41, 35, 3, Y), "oculos": b(13, 26, 9, C) + b(35, 26, 9, C) + o("M22 25c1-2 3-2 4 0M4 24L9 9M44 24L39 9", w=3) + o("M9 24l5-4M31 24l5-4", W), "coracao": f("M24 43C8 32 4 24 4 17a10 10 0 0120-4 10 10 0 0120 4c0 7-4 15-20 26Z", P) + o("M7 24h9l4-8 6 15 4-7h11", W, 3),
        "flor": o("M24 27v17M24 40c-8 0-9-5-9-7 6 0 9 3 9 7", G, 3.4) + "".join(b(24 + x, 15 + y, 6, P) for x, y in ((0, -7), (7, -1), (4, 7), (-4, 7), (-7, -1))) + b(24, 16, 4.6, Y), "musica": o("M17 36V10l22-5v26", w=3.6) + s("M17 10l22-5v7l-22 5Z", P) + o("M17 10l22-5v7l-22 5Z") + b(12, 37, 6, A) + b(34, 32, 6, Y),
        "filme": f("M4 18h40v26H4Z", W) + f("M4 9l38-6 2 8L5 18Z", N) + s("M12 8l6-1 3 7-6 1ZM25 6l6-1 3 7-6 1Z", W) + f("M19 24l12 7-12 7Z", P), "disco": b(21, 26, 18, N) + b(21, 26, 11, "none", f"stroke='{Z}' stroke-width='1.400'") + b(21, 26, 7, P) + p(21, 26, 2, W) + o("M43 5v20l-9 8", Y, 3.600), "vitral": f("M9 44V20a15 15 0 0130 0v24Z", W) + s("M11 21a13 13 0 0112-13v14H11ZM25 24h12v9H25Z", P) + s("M25 8a13 13 0 0112 13H25ZM11 35h12v7H11Z", A) + s("M11 24h12v9H11ZM25 35h12v7H25Z", Y) + o("M9 44V20a15 15 0 0130 0v24ZM24 5v39M9 23h30M9 34h30"),
        "mala": o("M17 12V5h14v7", w=3.2) + f("M8 12h32v28H8Z", P) + s("M15 13h4v26h-4ZM29 13h4v26h-4Z", Y) + o("M8 12h32v28H8Z") + o("M14 41v4M34 41v4", w=3.4), "passaporte": f("M9 4h30v40H9Z", A) + b(24, 20, 8.5, W) + o("M15.500 20h17M24 11.500c-5 5-5 12 0 17M24 11.500c5 5 5 12 0 17", w=1.6) + o("M16 36h16", Y, 3.2),
        "aviao": f("M24 4c3 0 4 3 4 7v7l16 9v5l-16-5v9l5 4v3l-9-2-9 2v-3l5-4v-9L4 32v-5l16-9v-7c0-4 1-7 4-7Z", A) + s("M24 6c1.500 0 2 2 2 5h-4c0-3 .500-5 2-5Z", W) + s("M29 22l13 7.200v1L29 26ZM19 22L6 29.200v1L19 26Z", P), "chave": o("M24 20l18 18M35 31l5-5M40 36l4-4", w=7) + o("M24 20l18 18M35 31l5-5M40 36l4-4", Y, 3) + b(15, 14, 11, P) + b(13, 12, 4, W), "densidade": f("M5 5h38v38H5Z", W) + "".join(p(x, y, 2.5, c) for x, y, c in ((12, 12, A), (20, 15, P), (30, 11, A), (37, 17, Y), (13, 22, Y), (24, 23, P), (32, 25, P), (18, 30, A), (27, 32, P), (36, 34, A), (12, 37, P), (24, 39, Y))),
        "remedio": f("M8 14h32v29H8Z", W) + f("M15 5h18v9H15Z", A) + o("M24 21v15M16.500 28.500h15", R, 5),
        # mídia
        "olho": f("M3 24C12 9 36 9 45 24 36 39 12 39 3 24Z", W) + b(24, 24, 9, A) + p(24, 24, 4.2, N) + p(27, 21, 2, W) + o("M10 9l3 4M24 5v4M38 9l-3 4", P, 3), "cursor": f("M13 11l27 11-11 5-5 11Z", P) + o("M29 27l11 11", w=5) + o("M11 3v5M3 11h5M5 5l3 3M18 5l-2 3", Y, 3), "megafone": f("M6 19h9L37 7v32L15 28H6Z", P) + f("M12 28h8l3 15h-8Z", A) + o("M42 17c3 4 3 9 0 13", Y, 3.4) + s("M8 21h6v5H8Z", W),
        "antena": o("M24 24L15 44M24 24l9 20M18 37h12", w=3) + o("M14 12a13 13 0 000 16M34 12a13 13 0 010 16", P, 3.4) + o("M8 7a21 21 0 000 26M40 7a21 21 0 010 26", A, 3.4) + b(24, 20, 5, Y), "video": f("M4 8h40v30H4Z", N) + s("M7 11h34v24H7Z", C) + f("M19 15l13 8-13 8Z", P) + o("M16 43h16", w=3.4), "engajamento": f("M4 5h28v20H18l-8 7v-7H4Z", A) + f("M31 44C20 37 18 31 18 27a6.500 6.500 0 0113-2 6.500 6.500 0 0113 2c0 4-2 10-13 17Z", P) + o("M10 12h16M10 18h8", W), "retorno": b(17, 31, 13, Y) + texto("$", 17, 37, 17, N) + o("M23 15L38 5", w=0.1) + f("M28 26V15h-6L34 3l12 12h-6v11Z", G),
        "clique_moeda": f("M5 5l22 9-9 4-4 9Z", A) + o("M18 18l6 6", w=4) + b(32, 32, 12, Y) + texto("$", 32, 38, 16, N), "clique_percentual": f("M5 5l22 9-9 4-4 9Z", P) + o("M18 18l6 6", w=4) + b(32, 32, 12, A) + texto("%", 32, 37.5, 15, W), "mil_olhos": f("M2 17c7-11 24-11 31 0-7 11-24 11-31 0Z", W) + b(17.5, 17, 5.500, A) + p(17.5, 17, 2.4, N) + b(33, 33, 12, Y) + texto("$", 33, 39, 16, N),
    }
    return D


def selo(nome, N, P):
    base = lambda c: b(37, 37, 9.5, c)
    m = {"ok": base(VERDE) + o("M32.500 37l3.200 3.200 6-6.500", BRANCO, 3), "x": base(VERMELHO) + o("M33.500 33.500l7 7M40.500 33.500l-7 7", BRANCO, 3), "mais": base(VERDE) + o("M37 32v10M32 37h10", BRANCO, 3), "menos": base(VERMELHO) + o("M32 37h10", BRANCO, 3),
         "moeda": base(OURO) + texto("$", 37, 42, 14, N), "relogio": base(BRANCO) + o("M37 31.500V37l4 2.500", P, 2.6), "percentual": base(AZUL) + texto("%", 37, 41.5, 12.5, BRANCO), "alerta": base(OURO) + o("M37 32v5.500M37 41.500v.100", None, 3),
         "sobe": base(VERDE) + o("M37 42V32.500M33 36l4-4 4 4", BRANCO, 2.8), "desce": base(VERMELHO) + o("M37 32v9.500M33 38l4 4 4-4", BRANCO, 2.8), "entra": base(VERDE) + o("M42 37h-9M36.500 33l-4 4 4 4", BRANCO, 2.8), "sai": base(VERMELHO) + o("M32 37h9M37.500 33l4 4-4 4", BRANCO, 2.8)}
    return m[nome]


SELOS = ("ok", "x", "mais", "menos", "moeda", "relogio", "percentual", "alerta", "sobe", "desce", "entra", "sai")
# manchas de aquarela, alternadas para os ícones não parecerem carimbo
MANCHAS = ("M3 25C1 12 13 2 25 4s22 8 20 22-13 19-24 18S5 38 3 25Z", "M5 18C9 5 24 0 35 6s13 20 8 30-20 12-30 7S0 30 5 18Z", "M4 30C0 18 8 6 20 4s24 4 25 17-6 21-18 23S8 42 4 30Z")
GOTAS = (((45, 7, 1.6), (2, 40, 1.2)), ((3, 6, 1.5), (46, 42, 1.3)), ((44, 44, 1.6), (4, 8, 1.1)))


def svg(receita, escuro, destaque, i=0, tamanho=192):
    nome, _, sel = receita.partition("+")
    D = desenhos(escuro, destaque)
    if nome not in D or (sel and sel not in SELOS):
        raise ValueError("desenho desconhecido: %r (veja --lista)" % receita)
    corpo, x = D[nome], i % 3
    if sel:  # o desenho encolhe um pouco e abre o canto para o selo
        corpo = f"<g transform='scale(.9)'>{corpo}</g>" + selo(sel, escuro, destaque)
    gotas = "".join(f"<circle cx='{a}' cy='{c}' r='{r}' fill='{AZUL}' stroke='none' opacity='.35'/>" for a, c, r in GOTAS[x])
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{tamanho}' height='{tamanho}' viewBox='-2 -1 52 50' stroke='{escuro}' stroke-width='2.200' stroke-linecap='round' stroke-linejoin='round'>"
            f"<path d='{MANCHAS[x]}' fill='{CLARO}' stroke='none' opacity='.55'/><path d='{MANCHAS[(x + 1) % 3]}' fill='{CLARO}' stroke='none' opacity='.5' transform='translate(5 5) scale(.8)'/>{gotas}"
            f"<g transform='translate(3.600 3.400) scale(.85)'>{corpo}</g></svg>")


def cores_do_tema(caminho):
    t = json.loads(pathlib.Path(caminho).read_text(encoding="utf-8-sig"))
    return t["dataColors"][0], t.get("tableAccent") or t["dataColors"][2]


def gerar(pasta, pares, escuro, destaque, foto=True):
    for c in (escuro, destaque):
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", c):
            raise ValueError("cor precisa ser #RRGGBB: %r" % c)
    if len(set(pares.values())) < len(pares):
        raise ValueError("o mesmo desenho em dois indicadores: %s" % sorted({v for v in pares.values() if list(pares.values()).count(v) > 1}))
    for a in pares:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", a):
            raise ValueError("nome de arquivo sem acento nem espaço: %r" % a)
    prontos = {a: svg(d, escuro, destaque, i) for i, (a, d) in enumerate(pares.items())}
    pasta = pathlib.Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "previa.html").write_text(
        "<!doctype html><meta charset='utf-8'><style>body{margin:0;background:#fbfbf8;font:12px Segoe UI}div{display:flex;flex-wrap:wrap;gap:8px;padding:8px}figure{margin:0;width:112px;text-align:center}"
        "figure svg{width:100px;height:100px}.p svg{width:53px;height:53px}</style><div>" + "".join(f"<figure>{v}<figcaption>{a}</figcaption></figure>" for a, v in prontos.items())
        + "</div><div class=p>" + "".join(prontos.values()) + "</div>", encoding="utf-8")
    feitos = []
    if foto:
        from cena import fotografar
        with tempfile.TemporaryDirectory() as tmp:
            def um(par):
                html = pathlib.Path(tmp) / f"{par[0]}.html"
                html.write_text("<!doctype html><meta charset='utf-8'><style>html,body{margin:0;background:transparent}svg{display:block}</style>" + par[1], encoding="utf-8")
                return par[0] if fotografar(html, pasta / f"{par[0]}.png", 192, 192) else None
            with concurrent.futures.ThreadPoolExecutor(4) as ex:
                feitos = [x for x in ex.map(um, prontos.items()) if x]
    return {"icones": len(pares), "png": len(feitos), "pasta": str(pasta)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="ícones coloridos para o cartão longo")
    ap.add_argument("pasta", nargs="?")
    ap.add_argument("pares", nargs="*", metavar="arquivo=desenho[+selo]")
    ap.add_argument("--tema", help="Tema.json do relatório: a cor escura e o destaque saem dele")
    ap.add_argument("--escuro")
    ap.add_argument("--destaque")
    ap.add_argument("--lista", action="store_true")
    a = ap.parse_args()
    if a.lista:
        print("desenhos:", " ".join(sorted(desenhos("#071D41", "#FF8C42"))))
        print("selos:", " ".join(SELOS))
        sys.exit(0)
    try:
        esc, des = cores_do_tema(a.tema) if a.tema else (a.escuro, a.destaque)
        if not a.pasta or not esc or not des or not a.pares or any("=" not in x for x in a.pares):
            ap.error("informe a pasta, as cores (--tema, ou --escuro e --destaque) e ao menos um arquivo=desenho")
        r = gerar(a.pasta, dict(x.split("=", 1) for x in a.pares), esc, des)
    except ValueError as e:
        print(e, file=sys.stderr)
        sys.exit(2)
    print(r)
    sys.exit(0 if r["png"] == r["icones"] else 1)
