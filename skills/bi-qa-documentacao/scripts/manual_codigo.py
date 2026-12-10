"""Formata e colore DAX e M no próprio computador; só espaços e quebras de linha mudam.

DAX segue as regras da SQLBI (sqlbi.com/articles/rules-for-dax-code-formatting). Onde elas calam
(VAR/RETURN, largura) e no M, o padrão é próprio.
"""
import re

LARGURA = 90
RECUO = "    "
PALAVRAS = {
    "dax": {"VAR", "RETURN", "IN", "NOT", "AND", "OR", "TRUE", "FALSE", "DEFINE", "EVALUATE", "ORDER",
            "BY", "MEASURE", "COLUMN", "ASC", "DESC"},
    "m": {"let", "in", "each", "if", "then", "else", "and", "or", "not", "type", "as", "is", "try",
          "otherwise", "error", "meta", "section", "shared", "true", "false", "null"},
}
# onde a linha quebra, do operador que liga menos para o que liga mais
OPERADORES = {"dax": (("||",), ("&&",), ("&",), ("+", "-"), ("*", "/")),
              "m": (("then", "else"), ("??",), ("or",), ("and",), ("&", "+", "-"), ("*", "/"))}
BINARIOS = {"=", "==", "<>", "<", ">", "<=", ">=", "&&", "||", "&", "+", "-", "*", "/", "^", "=>", ":=", "??"}
_COMUM = (r'(?P<bloco>/\*.*?(?:\*/|\Z))|(?P<texto>"(?:[^"]|"")*(?:"|\Z))|'
          r'(?P<numero>0[xX][0-9a-fA-F]+|(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+-]?\d+)?)|'
          r'(?P<op>\?\?|&&|\|\||<=|>=|<>|==|=>|:=|\.\.\.|\.\.)|')
LEXICO = {
    "dax": re.compile(r"(?P<linha>(?://|--)[^\n]*)|(?P<tabela>'(?:[^']|'')*(?:'|\Z))|(?P<campo>\[(?:[^\]]|\]\])*\])|"
                      r'(?P<data>\b[dD][tT]"[^"]*")|'
                      + _COMUM + r"(?P<nome>[^\W\d][\w.]*)|(?P<sinal>\S)", re.S),
    "m": re.compile(r'(?P<linha>//[^\n]*)|(?P<citado>#"(?:[^"]|"")*(?:"|\Z))|(?P<campo>\[(?:(?!//|/\*)[^\[\]=,"()])+\])|'
                    r'(?P<verbatim>#!"(?:[^"]|"")*(?:"|\Z))|'
                    + _COMUM + r"(?P<nome>#?[^\W\d][\w.]*)|(?P<sinal>\S)", re.S),
}


def _lex(codigo, lingua):
    saida, anterior = [], 0
    for m in LEXICO[lingua].finditer(codigo):
        texto = m[0].rstrip() if m.lastgroup == "linha" else m[0]
        saida.append({"t": texto, "k": m.lastgroup, "colado": m.start() == anterior and m.start() > 0})
        anterior = m.end()
    return _decimais_com_virgula(saida) if lingua == "dax" and _separador(saida) == ";" else saida


def _separador(lista):
    """DAX escrito com ';' entre argumentos usa a vírgula nos decimais."""
    return ";" if any(t["k"] == "sinal" and t["t"] == ";" for t in lista) else ","


def _decimais_com_virgula(lista):
    saida = []
    for t in lista:
        if (t["k"] == "numero" and t["colado"] and len(saida) > 1 and saida[-1]["t"] == "," and saida[-1]["colado"]
                and saida[-2]["k"] == "numero"):
            virgula, inteiro = saida.pop(), saida.pop()
            t = {"t": inteiro["t"] + virgula["t"] + t["t"], "k": "numero", "colado": inteiro["colado"]}
        saida.append(t)
    return saida


def tokens(codigo, lingua):
    return [(t["t"], t["k"]) for t in _lex(codigo, lingua)]


def _arvore(lista, lingua):
    """Agrupa por parênteses; grupo é dict com os itens separados por vírgula.

    A vírgula entre let e in separa passos, não argumentos."""
    separador = _separador(lista) if lingua == "dax" else ","
    raiz = {"itens": [[]], "lets": 0}
    pilha = [raiz]
    for t in lista:
        if t["k"] == "sinal" and t["t"] in "([{":
            grupo = {"k": "grupo", "t": t["t"], "colado": t["colado"], "itens": [[]], "fim": "", "lets": 0}
            pilha[-1]["itens"][-1].append(grupo)
            pilha.append(grupo)
        elif t["k"] == "sinal" and t["t"] in ")]}" and len(pilha) > 1:
            pilha.pop()["fim"] = t["t"]
        elif t["t"] == separador and len(pilha) > 1 and not pilha[-1]["lets"]:
            pilha[-1]["itens"].append([])
        else:
            if lingua == "m" and t["k"] == "nome" and t["t"] in ("let", "in"):
                pilha[-1]["lets"] += 1 if t["t"] == "let" else -1
            pilha[-1]["itens"][-1].append(t)
    return raiz["itens"][0]


class _Formatador:
    def __init__(self, lingua, separador=","):
        self.lingua = lingua
        self.separador = separador

    def palavra(self, no, *quais):
        if no["k"] != "nome":
            return False
        valor = no["t"].upper() if self.lingua == "dax" else no["t"]
        return valor in (quais or PALAVRAS[self.lingua])

    def chamada(self, antes, grupo):
        return (grupo["t"] == "(" and antes is not None and antes["k"] in ("nome", "citado")
                and (not self.palavra(antes) or self.lingua == "dax" and self.palavra(antes, "AND", "OR", "NOT", "TRUE", "FALSE")))

    def unario(self, nos, i):
        if nos[i]["t"] not in ("-", "+"):
            return False
        antes = nos[i - 1] if i else None
        return antes is None or antes["t"] in BINARIOS or antes["t"] in (",", ";") or self.palavra(antes)

    def espaco(self, nos, i):
        a, b = nos[i - 1], nos[i]
        if b["t"] in (",", ";", "?"):
            return ""
        if self.unario(nos, i - 1) and not (a["t"] == "-" and b["t"].startswith("-")):  # "--" é comentário
            return ""
        indexa = a["k"] in ("nome", "tabela", "citado", "campo", "grupo") and not self.palavra(a)
        if b["k"] == "campo" and indexa and (b["colado"] or self.lingua == "dax"):
            return ""
        if b["k"] == "grupo" and b["t"] != "(" and indexa and b["colado"]:
            return ""
        return " "

    def linha(self, nos):
        """O trecho em uma linha, ou None se as regras obrigam a quebrar."""
        saida = ""
        for i, no in enumerate(nos):
            if no["k"] == "linha" and i < len(nos) - 1:
                return None
            if self.palavra(no, "VAR", "RETURN", "let"):
                return None
            if no["k"] == "grupo":
                texto = self.grupo_linha(no, nos[i - 1] if i else None)
                if texto is None:
                    return None
            else:
                texto = no["t"]
                if "\n" in texto:
                    return None
            saida += (self.espaco(nos, i) if i else "") + texto
        return saida

    def grupo_linha(self, grupo, antes):
        if self.lingua == "dax" and self.chamada(antes, grupo):
            if len(grupo["itens"]) > 1 or self.tem_chamada(grupo["itens"][0]):
                return None
        partes = [self.linha(item) for item in grupo["itens"]]
        if None in partes or any(item and item[-1]["k"] == "linha" for item in grupo["itens"]):
            return None
        miolo = (self.separador + " ").join(partes)
        return grupo["t"] + (f" {miolo} " if miolo else "") + grupo["fim"]

    def tem_chamada(self, nos):
        return any(n["k"] == "grupo" and (self.chamada(nos[i - 1] if i else None, n)
                                          or any(self.tem_chamada(item) for item in n["itens"]))
                   for i, n in enumerate(nos))

    def bloco(self, nos, nivel, resto=0):
        """O trecho formatado, sem o recuo da primeira linha; resto é o que ainda virá na mesma linha."""
        texto = self.linha(nos)
        if texto is not None and len(RECUO) * nivel + len(texto) + resto <= LARGURA:
            return texto
        if self.lingua == "dax" and any(self.palavra(n, "VAR", "RETURN") for n in nos):
            return self.variaveis(nos, nivel)
        inicio = next((i for i, n in enumerate(nos) if self.palavra(n, "let")), None) if self.lingua == "m" else None
        if inicio == 0:
            return self.let(nos, nivel)
        if inicio:  # (x) => let, each let: o let desce uma linha e recua
            return (self.bloco(nos[:inicio], nivel) + "\n" + RECUO * (nivel + 1)
                    + self.let(nos[inicio:], nivel + 1))
        return self.operadores(nos, nivel, resto)

    def atribuicao(self, nos, nivel, resto=0):
        """'nome = expressão': na mesma linha se couber, senão a expressão desce recuada."""
        if nos and self.palavra(nos[0], "VAR"):
            return nos[0]["t"] + " " + self.atribuicao(nos[1:], nivel, resto)
        texto = self.linha(nos)
        if texto is not None and len(RECUO) * nivel + len(texto) + resto <= LARGURA:
            return texto
        antes_do_let = next((i for i, n in enumerate(nos) if self.palavra(n, "let")), len(nos))
        igual = next((i for i, n in enumerate(nos[:antes_do_let]) if n["t"] == "="), None)
        if igual is None or igual == len(nos) - 1:
            return self.bloco(nos, nivel, resto)
        return (self.linha(nos[:igual + 1]) or self.operadores(nos[:igual + 1], nivel)) + "\n" \
            + RECUO * (nivel + 1) + self.bloco(nos[igual + 1:], nivel + 1, resto)

    def variaveis(self, nos, nivel):
        for i in range(len(nos) - 1):  # RETURN VAR ...: o bloco de dentro desce inteiro
            if self.palavra(nos[i], "RETURN") and self.palavra(nos[i + 1], "VAR"):
                antes = self.variaveis(nos[:i], nivel) + "\n" + RECUO * nivel if i else ""
                return antes + nos[i]["t"] + "\n" + RECUO * (nivel + 1) + self.bloco(nos[i + 1:], nivel + 1)
        partes = [[]]
        for no in nos:
            if self.palavra(no, "VAR", "RETURN") and partes[-1]:
                partes.append([])
            partes[-1].append(no)
        saida = []
        for parte in partes:
            if self.palavra(parte[0], "RETURN") and len(parte) > 1:
                saida.append(parte[0]["t"] + "\n" + RECUO * (nivel + 1) + self.bloco(parte[1:], nivel + 1))
            elif self.palavra(parte[0], "VAR"):
                saida.append(self.atribuicao(parte, nivel))
            else:
                saida.append(self.bloco(parte, nivel))
        return ("\n" + RECUO * nivel).join(saida)

    def let(self, nos, nivel):
        abertos, fim = 0, len(nos)
        for i, no in enumerate(nos):
            abertos += self.palavra(no, "let") - self.palavra(no, "in")
            if not abertos:
                fim = i
                break
        passos, dentro_de_let = [[]], 0
        for no in nos[1:fim]:
            passos[-1].append(no)
            dentro_de_let += self.palavra(no, "let") - self.palavra(no, "in")
            if no["t"] == "," and not dentro_de_let:
                passos.append([])
        dentro = "\n" + RECUO * (nivel + 1)
        linhas = []
        for passo in passos:
            comentarios = []
            while passo and passo[0]["k"] in ("linha", "bloco"):
                comentarios.append(passo.pop(0)["t"])
            virgula = ""
            if passo and passo[-1]["t"] == ",":
                virgula, passo = ",", passo[:-1]
            if virgula and passo and passo[-1]["k"] == "linha":  # a vírgula não pode cair dentro do comentário
                virgula = dentro + ","
            linhas += comentarios + ([self.atribuicao(passo, nivel + 1, len(virgula)) + virgula] if passo or virgula else [])
        saida = nos[0]["t"] + "".join(dentro + linha for linha in linhas)
        if fim < len(nos):
            saida += "\n" + RECUO * nivel + nos[fim]["t"] + dentro + self.bloco(nos[fim + 1:], nivel + 1)
        return saida

    def operadores(self, nos, nivel, resto=0):
        """Quebra antes dos operadores que ligam menos; comentário de linha encerra a linha."""
        binarios = {i: no["t"] for i, no in enumerate(nos) if not self.unario(nos, i)}
        cortes = next((nivel_op for nivel_op in OPERADORES[self.lingua] if set(nivel_op) & set(binarios.values())), ())
        partes = [[]]
        for i, no in enumerate(nos):
            corta = binarios.get(i) in cortes
            if partes[-1] and (corta or partes[-1][-1]["k"] == "linha"):
                partes.append([])
            partes[-1].append(no)
        if len(partes) > 1:
            # o operador que abre a linha continua binário: leva espaço
            return ("\n" + RECUO * nivel).join(
                p[0]["t"] + " " + self.bloco(p[1:], nivel) if n and len(p) > 1 and p[0]["t"] in cortes
                else self.bloco(p, nivel, resto if n == len(partes) - 1 else 0) for n, p in enumerate(partes))
        # largura do que vem depois de cada posição, somada de trás para a frente uma vez só
        depois = [0] * (len(nos) + 1)
        for j in range(len(nos) - 1, 0, -1):
            depois[j] = depois[j + 1] + len(self.espaco(nos, j)) + len(self.linha([nos[j]]) or "")
        saida = ""
        for i, no in enumerate(nos):
            if i:
                saida += self.espaco(nos, i)
            coluna = len(saida.rsplit("\n", 1)[-1])
            if no["k"] == "grupo":
                saida += self.grupo(no, nos[i - 1] if i else None, nivel, coluna, depois[i + 1] + resto)
            else:
                saida += no["t"]
        return saida

    def grupo(self, grupo, antes, nivel, coluna, resto=0):
        texto = self.grupo_linha(grupo, antes)
        if texto is not None and len(RECUO) * nivel + coluna + len(texto) + resto <= LARGURA:
            return texto
        dentro = "\n" + RECUO * (nivel + 1)
        saida = grupo["t"]
        for n, item in enumerate(grupo["itens"]):
            virgula = self.separador if n < len(grupo["itens"]) - 1 else ""
            if item and item[-1]["k"] == "linha":  # a vírgula não pode cair dentro do comentário
                virgula, item_texto = "", self.bloco(item, nivel + 1) + ("\n" + RECUO * (nivel + 1) + self.separador if virgula else "")
            else:
                item_texto = self.bloco(item, nivel + 1, len(virgula))
            saida += dentro + item_texto + virgula
        return saida + ("\n" + RECUO * nivel + grupo["fim"] if grupo["fim"] else "")


def formatar(codigo, lingua):
    """Código reformatado; devolve o original se algum símbolo fosse mudar."""
    codigo = codigo.replace("\r\n", "\n")
    try:
        lista = _lex(codigo, lingua)
        separador = _separador(lista) if lingua == "dax" else ","
        saida = _Formatador(lingua, separador).bloco(_arvore(lista, lingua), 0)
    except (RecursionError, IndexError):
        return codigo
    return saida if tokens(saida, lingua) == tokens(codigo, lingua) else codigo


def colorir(codigo, lingua):
    """[(trecho, categoria)] cobrindo o código inteiro; categoria None é texto comum."""
    saida, fim = [], 0
    achados = list(LEXICO[lingua].finditer(codigo))
    variaveis = {b[0].upper() for a, b in zip(achados, achados[1:]) if a[0].upper() == "VAR"} if lingua == "dax" else set()
    for i, m in enumerate(achados):
        if m.start() > fim:
            saida.append((codigo[fim:m.start()], None))
        tipo, texto, fim = m.lastgroup, m[0], m.end()
        categoria = {"linha": "comentario", "bloco": "comentario", "texto": "texto", "numero": "numero",
                     "data": "texto", "verbatim": "texto"}.get(tipo)
        if tipo in ("nome", "citado"):
            chave = texto.upper() if lingua == "dax" else texto
            chama = i + 1 < len(achados) and achados[i + 1][0] == "("
            if chave in PALAVRAS[lingua] and not (chama and lingua == "dax" and chave in ("AND", "OR", "NOT", "TRUE", "FALSE")):
                if chave not in variaveis or (i + 1 < len(achados) and achados[i + 1][0].upper() == "BY"):
                    categoria = "palavra"
            elif chama:
                categoria = "funcao"
        saida.append((texto, categoria))
    if fim < len(codigo):
        saida.append((codigo[fim:], None))
    return saida
