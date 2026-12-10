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
OPERADORES = {"dax": ("&&", "||", "&", "+", "-", "*", "/"), "m": ("&", "+", "-", "*", "/", "and", "or", "then", "else")}
BINARIOS = {"=", "==", "<>", "<", ">", "<=", ">=", "&&", "||", "&", "+", "-", "*", "/", "^", "=>", ":="}
_COMUM = (r'(?P<bloco>/\*.*?(?:\*/|\Z))|(?P<texto>"(?:[^"]|"")*(?:"|\Z))|(?P<numero>\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|'
          r'(?P<op>&&|\|\||<=|>=|<>|==|=>|:=|\.\.\.|\.\.)|')
LEXICO = {
    "dax": re.compile(r"(?P<linha>(?://|--)[^\n]*)|(?P<tabela>'(?:[^']|'')*(?:'|\Z))|(?P<campo>\[(?:[^\]]|\]\])*\])|"
                      + _COMUM + r"(?P<nome>[^\W\d][\w.]*)|(?P<sinal>\S)", re.S),
    "m": re.compile(r'(?P<linha>//[^\n]*)|(?P<citado>#"(?:[^"]|"")*(?:"|\Z))|(?P<campo>\[[^\[\]=,"()]+\])|'
                    + _COMUM + r"(?P<nome>#?[^\W\d][\w.]*)|(?P<sinal>\S)", re.S),
}


def _lex(codigo, lingua):
    anterior = 0
    for m in LEXICO[lingua].finditer(codigo):
        texto = m[0].rstrip() if m.lastgroup == "linha" else m[0]
        yield {"t": texto, "k": m.lastgroup, "colado": m.start() == anterior and m.start() > 0}
        anterior = m.end()


def tokens(codigo, lingua):
    return [(t["t"], t["k"]) for t in _lex(codigo, lingua)]


def _arvore(lista):
    """Agrupa por parênteses; grupo é dict com os itens separados por vírgula."""
    raiz = {"itens": [[]]}
    pilha = [raiz]
    for t in lista:
        if t["k"] == "sinal" and t["t"] in "([{":
            grupo = {"k": "grupo", "t": t["t"], "colado": t["colado"], "itens": [[]], "fim": ""}
            pilha[-1]["itens"][-1].append(grupo)
            pilha.append(grupo)
        elif t["k"] == "sinal" and t["t"] in ")]}" and len(pilha) > 1:
            pilha.pop()["fim"] = t["t"]
        elif t["t"] == "," and len(pilha) > 1:
            pilha[-1]["itens"].append([])
        else:
            pilha[-1]["itens"][-1].append(t)
    return raiz["itens"][0]


class _Formatador:
    def __init__(self, lingua):
        self.lingua = lingua

    def palavra(self, no, *quais):
        if no["k"] != "nome":
            return False
        valor = no["t"].upper() if self.lingua == "dax" else no["t"]
        return valor in (quais or PALAVRAS[self.lingua])

    def chamada(self, antes, grupo):
        return (grupo["t"] == "(" and antes is not None and antes["k"] in ("nome", "citado")
                and not self.palavra(antes))

    def unario(self, nos, i):
        if nos[i]["t"] not in ("-", "+"):
            return False
        antes = nos[i - 1] if i else None
        return antes is None or antes["t"] in BINARIOS or antes["t"] == "," or self.palavra(antes)

    def espaco(self, nos, i):
        a, b = nos[i - 1], nos[i]
        if b["t"] in (",", ";", "?"):
            return ""
        if self.unario(nos, i - 1):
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
        miolo = ", ".join(partes)
        return grupo["t"] + (f" {miolo} " if miolo else "") + grupo["fim"]

    def tem_chamada(self, nos):
        return any(n["k"] == "grupo" and (self.chamada(nos[i - 1] if i else None, n)
                                          or any(self.tem_chamada(item) for item in n["itens"]))
                   for i, n in enumerate(nos))

    def bloco(self, nos, nivel):
        """O trecho formatado, sem o recuo da primeira linha."""
        texto = self.linha(nos)
        if texto is not None and len(RECUO) * nivel + len(texto) <= LARGURA:
            return texto
        if self.lingua == "dax" and any(self.palavra(n, "VAR", "RETURN") for n in nos):
            return self.variaveis(nos, nivel)
        if nos and self.palavra(nos[0], "let"):
            return self.let(nos, nivel)
        return self.operadores(nos, nivel)

    def atribuicao(self, nos, nivel):
        """'nome = expressão': na mesma linha se couber, senão a expressão desce recuada."""
        if nos and self.palavra(nos[0], "VAR"):
            return nos[0]["t"] + " " + self.atribuicao(nos[1:], nivel)
        texto = self.linha(nos)
        if texto is not None and len(RECUO) * nivel + len(texto) <= LARGURA:
            return texto
        igual = next((i for i, n in enumerate(nos) if n["t"] == "="), None)
        if igual is None or igual == len(nos) - 1:
            return self.bloco(nos, nivel)
        return (self.linha(nos[:igual + 1]) or self.operadores(nos[:igual + 1], nivel)) + "\n" \
            + RECUO * (nivel + 1) + self.bloco(nos[igual + 1:], nivel + 1)

    def variaveis(self, nos, nivel):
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
        passos = [[]]
        for no in nos[1:fim]:
            passos[-1].append(no)
            if no["t"] == ",":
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
            linhas += comentarios + ([self.atribuicao(passo, nivel + 1) + virgula] if passo or virgula else [])
        saida = nos[0]["t"] + "".join(dentro + linha for linha in linhas)
        if fim < len(nos):
            saida += "\n" + RECUO * nivel + nos[fim]["t"] + dentro + self.bloco(nos[fim + 1:], nivel + 1)
        return saida

    def operadores(self, nos, nivel):
        """Quebra antes de cada operador binário; comentário de linha encerra a linha."""
        partes = [[]]
        for i, no in enumerate(nos):
            valor = no["t"]
            corta = (valor in OPERADORES[self.lingua] and not self.unario(nos, i)
                     and (no["k"] != "nome" or self.palavra(no, "and", "or", "then", "else")
                          or self.palavra(no, "AND", "OR")))
            if partes[-1] and (corta or partes[-1][-1]["k"] == "linha"):
                partes.append([])
            partes[-1].append(no)
        if len(partes) > 1:
            # o operador que abre a linha continua binário: leva espaço
            return ("\n" + RECUO * nivel).join(
                p[0]["t"] + " " + self.bloco(p[1:], nivel) if n and len(p) > 1 and p[0]["t"] in OPERADORES[self.lingua]
                else self.bloco(p, nivel) for n, p in enumerate(partes))
        saida = ""
        for i, no in enumerate(nos):
            if i:
                saida += self.espaco(nos, i)
            coluna = len(saida.rsplit("\n", 1)[-1])
            saida += self.grupo(no, nos[i - 1] if i else None, nivel, coluna) if no["k"] == "grupo" else no["t"]
        return saida

    def grupo(self, grupo, antes, nivel, coluna):
        texto = self.grupo_linha(grupo, antes)
        if texto is not None and len(RECUO) * nivel + coluna + len(texto) <= LARGURA:
            return texto
        dentro = "\n" + RECUO * (nivel + 1)
        saida = grupo["t"]
        for n, item in enumerate(grupo["itens"]):
            virgula = "," if n < len(grupo["itens"]) - 1 else ""
            if item and item[-1]["k"] == "linha":  # a vírgula não pode cair dentro do comentário
                virgula, item_texto = "", self.bloco(item, nivel + 1) + ("\n" + RECUO * (nivel + 1) + "," if virgula else "")
            else:
                item_texto = self.bloco(item, nivel + 1)
            saida += dentro + item_texto + virgula
        return saida + ("\n" + RECUO * nivel + grupo["fim"] if grupo["fim"] else "")


def formatar(codigo, lingua):
    """Código reformatado; devolve o original se algum símbolo fosse mudar."""
    codigo = codigo.replace("\r\n", "\n")
    try:
        saida = _Formatador(lingua).bloco(_arvore(list(_lex(codigo, lingua))), 0)
    except (RecursionError, IndexError):
        return codigo
    return saida if tokens(saida, lingua) == tokens(codigo, lingua) else codigo


def colorir(codigo, lingua):
    """[(trecho, categoria)] cobrindo o código inteiro; categoria None é texto comum."""
    saida, fim = [], 0
    achados = list(LEXICO[lingua].finditer(codigo))
    for i, m in enumerate(achados):
        if m.start() > fim:
            saida.append((codigo[fim:m.start()], None))
        tipo, texto, fim = m.lastgroup, m[0], m.end()
        categoria = {"linha": "comentario", "bloco": "comentario", "texto": "texto", "numero": "numero"}.get(tipo)
        if tipo == "nome":
            if (texto.upper() if lingua == "dax" else texto) in PALAVRAS[lingua]:
                categoria = "palavra"
            elif i + 1 < len(achados) and achados[i + 1][0] == "(":
                categoria = "funcao"
        saida.append((texto, categoria))
    if fim < len(codigo):
        saida.append((codigo[fim:], None))
    return saida
