// Partes pesadas do modo guiado: leitura de .xlsx e CSV e interpretacao de textos.
// Compilado na hora pelo Windows PowerShell 5.1 (Add-Type): so C# 5 e arquivo em ASCII.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Xml;

namespace Guiado
{
    public sealed class Celula
    {
        public string Tipo { get; private set; }
        public object Valor { get; private set; }
        public string Bruto { get; private set; }
        public Celula(string tipo, object valor, string bruto) { Tipo = tipo; Valor = valor; Bruto = bruto ?? ""; }
        public static readonly Celula Vazia = new Celula("vazio", null, "");
    }

    public sealed class Linha
    {
        public int Numero { get; private set; }
        public bool Oculta { get; private set; }
        public Celula[] Celulas { get; private set; }
        public Linha(int numero, bool oculta, Celula[] celulas) { Numero = numero; Oculta = oculta; Celulas = celulas; }
    }

    // ---------- textos ----------

    public sealed class Leitura
    {
        public string Digitos;      // numero sem simbolos; null quando o texto nao e numero
        public bool Negativo;
        public string Indicio;      // ',', '.', 'ambiguo-ponto', 'ambiguo-virgula', 'inteiro', 'codigo' ou null
        public string IndicioData;  // 'dia-mes', 'mes-dia', 'ambigua', 'iso' ou null
        public object Virgula;      // decimal quando o texto e numero com virgula decimal
        public object Ponto;        // decimal quando o texto e numero com ponto decimal
    }

    public static class Texto
    {
        private const RegexOptions Opcoes = RegexOptions.CultureInvariant | RegexOptions.Compiled;
        private static readonly Regex Moeda = new Regex(@"R\$", Opcoes | RegexOptions.IgnoreCase);
        private static readonly Regex Espacos = new Regex("[\\s\u00A0]", Opcoes);
        private static readonly Regex SoDigitos = new Regex(@"^[0-9][0-9.,]*$", Opcoes);
        private static readonly Regex ComVirgula = new Regex(@"^([1-9][0-9]{0,2}(\.[0-9]{3})+|[0-9]+)(,[0-9]+)?$", Opcoes);
        private static readonly Regex ComPonto = new Regex(@"^([1-9][0-9]{0,2}(,[0-9]{3})+|[0-9]+)(\.[0-9]+)?$", Opcoes);
        private static readonly Regex ZeroAEsquerda = new Regex(@"^0[0-9]", Opcoes);
        private static readonly Regex Inteiro = new Regex(@"^[0-9]+$", Opcoes);
        private static readonly Regex DuvidaPonto = new Regex(@"^[1-9][0-9]{0,2}\.[0-9]{3}$", Opcoes);
        private static readonly Regex DuvidaVirgula = new Regex(@"^[1-9][0-9]{0,2},[0-9]{3}$", Opcoes);
        private static readonly Regex Iso = new Regex(@"^[0-9]{4}-[0-9]{2}-[0-9]{2}([ T][0-9:.]+)?$", Opcoes | RegexOptions.IgnoreCase);
        private static readonly Regex Data = new Regex(@"^([0-9]{1,2})[/\-.]([0-9]{1,2})[/\-.]([0-9]{4}|[0-9]{2})( [0-9:]+)?$", Opcoes);
        private static readonly Regex PareceMilhar = new Regex(@"^[0-9]{1,3}\.[0-9]{3}", Opcoes);
        private static readonly Dictionary<string, Leitura> Lidos = new Dictionary<string, Leitura>(StringComparer.Ordinal);

        // Cada texto diferente e interpretado uma vez so.
        public static Leitura Ler(string texto)
        {
            Leitura l;
            if (Lidos.TryGetValue(texto, out l)) return l;
            l = new Leitura();
            LerNumero(texto, l);
            l.IndicioData = LerData(texto);
            Lidos[texto] = l;
            return l;
        }

        private static void LerNumero(string texto, Leitura l)
        {
            string s = Espacos.Replace(Moeda.Replace(texto, ""), "");
            if (s.Length == 0 || s.IndexOf('%') >= 0) return;
            bool negativo = false;
            if (s.Length > 2 && s[0] == '(' && s[s.Length - 1] == ')') { negativo = true; s = s.Substring(1, s.Length - 2); }
            else if (s[0] == '-') { negativo = true; s = s.Substring(1); }
            else if (s[s.Length - 1] == '-') { negativo = true; s = s.Substring(0, s.Length - 1); }
            else if (s[0] == '+') s = s.Substring(1);
            if (!SoDigitos.IsMatch(s)) return;
            l.Digitos = s;
            l.Negativo = negativo;
            l.Virgula = Converter(s, negativo, ComVirgula, ".", ',');
            l.Ponto = Converter(s, negativo, ComPonto, ",", '.');
            if (ZeroAEsquerda.IsMatch(s)) l.Indicio = "codigo";
            else if (Inteiro.IsMatch(s)) l.Indicio = "inteiro";
            else if (DuvidaPonto.IsMatch(s)) l.Indicio = "ambiguo-ponto";
            else if (DuvidaVirgula.IsMatch(s)) l.Indicio = "ambiguo-virgula";
            else if (l.Virgula != null && l.Ponto == null) l.Indicio = ",";
            else if (l.Ponto != null && l.Virgula == null) l.Indicio = ".";
        }

        private static object Converter(string digitos, bool negativo, Regex forma, string milhar, char separador)
        {
            if (!forma.IsMatch(digitos)) return null;
            string limpo = digitos.Replace(milhar, "").Replace(separador, '.');
            decimal n;
            if (!decimal.TryParse(limpo, NumberStyles.AllowDecimalPoint, CultureInfo.InvariantCulture, out n)) return null;
            return negativo ? -n : n;
        }

        private static string LerData(string texto)
        {
            string s = texto.Trim();
            if (Iso.IsMatch(s)) return "iso";
            Match m = Data.Match(s);
            if (!m.Success || PareceMilhar.IsMatch(m.Value)) return null;
            int a = int.Parse(m.Groups[1].Value, CultureInfo.InvariantCulture);
            int b = int.Parse(m.Groups[2].Value, CultureInfo.InvariantCulture);
            if (a < 1 || b < 1 || a > 31 || b > 31 || (a > 12 && b > 12)) return null;
            if (a > 12) return "dia-mes";
            if (b > 12) return "mes-dia";
            return "ambigua";
        }
    }

    // ---------- xlsx ----------

    public sealed class Folha
    {
        private sealed class LinhaLida
        {
            public bool Oculta;
            public readonly Dictionary<int, Celula> Celulas = new Dictionary<int, Celula>();
        }

        private readonly Dictionary<int, LinhaLida> linhas = new Dictionary<int, LinhaLida>();
        public readonly List<string> Mescladas = new List<string>();
        private readonly HashSet<int> colunasOcultas = new HashSet<int>();

        public bool ColunaOculta(int coluna) { return colunasOcultas.Contains(coluna); }

        // numeros das linhas com algum valor, em ordem
        public int[] LinhasUsadas()
        {
            var usadas = new List<int>();
            foreach (var par in linhas) if (par.Value.Celulas.Count > 0) usadas.Add(par.Key);
            usadas.Sort();
            return usadas.ToArray();
        }

        public int[] ColunasUsadas()
        {
            var usadas = new HashSet<int>();
            foreach (var linha in linhas.Values) foreach (int c in linha.Celulas.Keys) usadas.Add(c);
            var ordem = new List<int>(usadas);
            ordem.Sort();
            return ordem.ToArray();
        }

        public int TextosNaLinha(int numero)
        {
            LinhaLida linha;
            int n = 0;
            if (linhas.TryGetValue(numero, out linha)) foreach (var c in linha.Celulas.Values) if (c.Tipo == "texto") n++;
            return n;
        }

        public Celula Obter(int numero, int coluna)
        {
            LinhaLida linha;
            Celula c;
            if (linhas.TryGetValue(numero, out linha) && linha.Celulas.TryGetValue(coluna, out c)) return c;
            return Celula.Vazia;
        }

        // todas as linhas do intervalo, inclusive as em branco, com uma celula por coluna pedida
        public Linha[] Montar(int primeira, int ultima, int[] colunas)
        {
            var saida = new List<Linha>();
            for (int n = primeira; n <= ultima; n++)
            {
                LinhaLida linha;
                linhas.TryGetValue(n, out linha);
                var celulas = new Celula[colunas.Length];
                for (int k = 0; k < colunas.Length; k++)
                {
                    Celula c = null;
                    if (linha != null) linha.Celulas.TryGetValue(colunas[k], out c);
                    celulas[k] = c ?? Celula.Vazia;
                }
                saida.Add(new Linha(n, linha != null && linha.Oculta, celulas));
            }
            return saida.ToArray();
        }

        private static bool Sim(string atributo) { return atributo == "1" || atributo == "true"; }

        private static bool EhTexto(XmlNodeType tipo)
        {
            return tipo == XmlNodeType.Text || tipo == XmlNodeType.CDATA
                || tipo == XmlNodeType.Whitespace || tipo == XmlNodeType.SignificantWhitespace;
        }

        // tabela de textos compartilhados, sem as anotacoes foneticas (rPh)
        public static string[] LerTextos(Stream fluxo)
        {
            var textos = new List<string>();
            using (XmlReader r = XmlReader.Create(fluxo))
            {
                StringBuilder texto = null;
                bool dentro = false;
                int fonetica = 0;
                while (r.Read())
                {
                    if (r.NodeType == XmlNodeType.Element)
                    {
                        if (r.LocalName == "si") { texto = new StringBuilder(); if (r.IsEmptyElement) textos.Add(""); }
                        else if (r.LocalName == "rPh" && !r.IsEmptyElement) fonetica++;
                        else if (r.LocalName == "t") dentro = !r.IsEmptyElement;
                    }
                    else if (r.NodeType == XmlNodeType.EndElement)
                    {
                        if (r.LocalName == "si") textos.Add(texto.ToString());
                        else if (r.LocalName == "rPh") fonetica--;
                        else if (r.LocalName == "t") dentro = false;
                    }
                    else if (EhTexto(r.NodeType) && dentro && fonetica == 0) texto.Append(r.Value);
                }
            }
            return textos.ToArray();
        }

        public static Folha Ler(Stream fluxo, string[] textos, int[] formatos, bool data1904)
        {
            var folha = new Folha();
            DateTime dia0 = data1904 ? new DateTime(1904, 1, 1) : new DateTime(1899, 12, 30);
            using (XmlReader r = XmlReader.Create(fluxo))
            {
                int numero = 0, coluna = 0, estilo = 0, fonetica = 0;
                LinhaLida linha = null;
                char dentro = ' ';
                string tipo = "";
                StringBuilder valor = null, embutido = null;
                bool formula = false;
                while (r.Read())
                {
                    if (r.NodeType == XmlNodeType.Element)
                    {
                        switch (r.LocalName)
                        {
                            case "row":
                                string n = r.GetAttribute("r");
                                numero = string.IsNullOrEmpty(n) ? numero + 1 : int.Parse(n, CultureInfo.InvariantCulture);
                                coluna = 0;
                                linha = new LinhaLida { Oculta = Sim(r.GetAttribute("hidden")) };
                                folha.linhas[numero] = linha;
                                break;
                            case "c":
                                string referencia = r.GetAttribute("r");
                                coluna = string.IsNullOrEmpty(referencia) ? coluna + 1 : IndiceColuna(referencia);
                                tipo = r.GetAttribute("t") ?? "";
                                string s = r.GetAttribute("s");
                                estilo = string.IsNullOrEmpty(s) ? 0 : int.Parse(s, CultureInfo.InvariantCulture);
                                valor = null; embutido = null; formula = false;
                                break;
                            case "v": if (!r.IsEmptyElement) { dentro = 'v'; valor = new StringBuilder(); } break;
                            case "f": formula = true; break;
                            case "is": embutido = new StringBuilder(); break;
                            case "t": if (!r.IsEmptyElement && fonetica == 0) dentro = 't'; break;
                            case "rPh": if (!r.IsEmptyElement) fonetica++; break;
                            case "mergeCell": folha.Mescladas.Add(r.GetAttribute("ref")); break;
                            case "col":
                                if (Sim(r.GetAttribute("hidden")))
                                {
                                    int ate = Math.Min(int.Parse(r.GetAttribute("max"), CultureInfo.InvariantCulture), 16384);
                                    for (int i = int.Parse(r.GetAttribute("min"), CultureInfo.InvariantCulture); i <= ate; i++) folha.colunasOcultas.Add(i);
                                }
                                break;
                        }
                    }
                    else if (r.NodeType == XmlNodeType.EndElement)
                    {
                        if (r.LocalName == "c")
                        {
                            Celula c = Converter(tipo, estilo, valor == null ? null : valor.ToString(), formula,
                                embutido == null ? "" : embutido.ToString(), textos, formatos, dia0);
                            if (c.Tipo != "vazio") linha.Celulas[coluna] = c;
                        }
                        else if (r.LocalName == "v" || r.LocalName == "t") dentro = ' ';
                        else if (r.LocalName == "rPh") fonetica--;
                    }
                    else if (EhTexto(r.NodeType))
                    {
                        if (dentro == 'v') valor.Append(r.Value);
                        else if (dentro == 't')
                        {
                            if (embutido == null) embutido = new StringBuilder();
                            embutido.Append(r.Value);
                        }
                    }
                }
            }
            return folha;
        }

        private static int IndiceColuna(string referencia)
        {
            int n = 0;
            foreach (char bruta in referencia)
            {
                char letra = char.ToUpperInvariant(bruta);
                if (letra < 'A' || letra > 'Z') break;
                n = n * 26 + (letra - 64);
            }
            return n;
        }

        private static Celula Converter(string tipo, int estilo, string valor, bool formula, string embutido,
            string[] textos, int[] formatos, DateTime dia0)
        {
            if (tipo == "inlineStr") valor = embutido;
            if (valor == null) return formula ? new Celula("sem-valor", null, "") : Celula.Vazia;
            if (tipo == "e") return new Celula("erro", valor, valor);
            if (tipo == "b") return new Celula("booleano", valor == "1", valor);
            if (tipo == "s")
            {
                if (valor.Length == 0) return Celula.Vazia;
                int i = int.Parse(valor, CultureInfo.InvariantCulture);
                if (i < 0 || i >= textos.Length) throw new InvalidDataException("referencia a um texto que nao existe no arquivo");
                valor = textos[i];
                tipo = "str";
            }
            if (tipo == "d") return new Celula("data", DateTime.Parse(valor, CultureInfo.InvariantCulture), valor);
            if (tipo == "str" || tipo == "inlineStr")
                return new Celula(valor.Trim().Length == 0 ? "vazio" : "texto", valor.Trim().Length == 0 ? null : valor, valor);
            if (valor.Length == 0) return Celula.Vazia;
            double real = double.Parse(valor, NumberStyles.Float, CultureInfo.InvariantCulture);
            int formato = estilo < formatos.Length ? formatos[estilo] : 0;
            if (formato != 0 && real >= 0 && real < 2958466)
                return formato == 1 ? new Celula("data", dia0.AddDays(real), valor) : new Celula("hora", TimeSpan.FromDays(real), valor);
            // 15 digitos significativos, como o Excel mostra: tira o residuo do ponto flutuante
            decimal exato;
            if (decimal.TryParse(real.ToString("G15", CultureInfo.InvariantCulture), NumberStyles.Float, CultureInfo.InvariantCulture, out exato))
                return new Celula("numero", exato, valor);
            return new Celula("texto", valor, valor);
        }
    }

    // ---------- CSV ----------

    public static class Csv
    {
        // Uma passada (RFC 4180): aspas so abrem no comeco do campo. maximo limita os registros lidos.
        // Aspas sem fechamento: devolve null e informa o registro em linhaComAspa.
        public static List<string[]> Dividir(string texto, char separador, int maximo, out int linhaComAspa)
        {
            linhaComAspa = 0;
            var registros = new List<string[]>();
            var campos = new List<string>();
            char[] parar = new char[] { separador, '\r', '\n' };
            int i = 0, n = texto.Length;
            while (i < n)
            {
                int fim;
                if (texto[i] == '"')
                {
                    var campo = new StringBuilder();
                    i++;
                    while (true)
                    {
                        int aspa = texto.IndexOf('"', i);
                        if (aspa < 0) { linhaComAspa = registros.Count + 1; return null; }
                        campo.Append(texto, i, aspa - i);
                        if (aspa + 1 < n && texto[aspa + 1] == '"') { campo.Append('"'); i = aspa + 2; continue; }
                        i = aspa + 1;
                        break;
                    }
                    fim = texto.IndexOfAny(parar, i);
                    if (fim < 0) fim = n;
                    campo.Append(texto, i, fim - i);
                    campos.Add(campo.ToString());
                }
                else
                {
                    fim = texto.IndexOfAny(parar, i);
                    if (fim < 0) fim = n;
                    campos.Add(texto.Substring(i, fim - i));
                }
                i = fim;
                if (i < n && texto[i] == separador)
                {
                    i++;
                    if (i < n) continue;
                    campos.Add("");
                }
                if (i < n && texto[i] == '\r') i++;
                if (i < n && texto[i] == '\n') i++;
                registros.Add(campos.ToArray());
                campos.Clear();
                if (maximo > 0 && registros.Count >= maximo) break;
            }
            return registros;
        }

        // linhas de dados abaixo do cabecalho. Linha com informacao sobrando: devolve null e informa qual.
        public static Linha[] Montar(List<string[]> registros, int cabecalho, int ultimo, int total, out int linhaSobrando)
        {
            linhaSobrando = 0;
            var saida = new List<Linha>();
            for (int r = cabecalho; r < ultimo; r++)
            {
                string[] campos = registros[r];
                for (int k = total; k < campos.Length; k++)
                    if (campos[k].Trim().Length > 0) { linhaSobrando = r + 1; return null; }
                var celulas = new Celula[total];
                for (int k = 0; k < total; k++)
                    celulas[k] = k < campos.Length && campos[k].Trim().Length > 0 ? new Celula("texto", campos[k], campos[k]) : Celula.Vazia;
                saida.Add(new Linha(r + 1, false, celulas));
            }
            return saida.ToArray();
        }
    }
}
