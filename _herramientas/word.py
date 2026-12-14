"""Crea los Word del proyecto a partir de los textos de _herramientas/textos.

  python word.py             crea o actualiza los Word que hayan cambiado
  python word.py brief       solo los que contengan «brief» en el nombre
  python word.py --cambios   enseña lo que se ha tocado a mano en los Word (texto y comentarios)
  python word.py --pisar     rehace también los Word tocados a mano (pierde esos cambios)
  python word.py --todo      rehace todos, aunque el texto no haya cambiado

Un Word tocado a mano nunca se rehace sin --pisar.
Hace falta: python -m pip install python-docx
Si hay Word en el ordenador, el índice lleva números de página.
"""
import sys, os, re, json, glob, hashlib, math, tempfile, zipfile, difflib, unicodedata, subprocess
import urllib.parse as U
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import qn, nsdecls

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
TEXTOS = os.path.join(AQUI, 'textos')
ESTADO = os.path.join(TEXTOS, 'estado.json')
AZUL, GRIS = '1F3FAE', '666666'
FUENTE, MONO = 'Calibri', 'Consolas'


def slug(h):
    h = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', h.strip().lower())
    return re.sub(r'[^\w\s-]', '', h).replace(' ', '-')


def marca(s):
    """Nombre de marcador válido en Word: sin acentos, 40 caracteres como mucho."""
    b = re.sub(r'\W', '_', unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode())
    return 'm_' + b[:30] + '_' + hashlib.md5(s.encode()).hexdigest()[:5]


def el(tag, **kw):
    e = OxmlElement(tag)
    for k, v in kw.items():
        e.set(qn('w:' + k), str(v))
    return e


class Doc:
    def __init__(s, md, paginas=None):
        s.md = md
        s.out = os.path.join(RAIZ, os.path.relpath(md, TEXTOS))[:-3] + '.docx'
        s.paginas = paginas or {}
        s.lineas = open(md, encoding='utf8').read().split('\n')
        s.d = Document()
        s.n = 0
        s.titulos = []
        s.estilos()
        s.cuerpo()

    # --- aspecto
    def estilos(s):
        d = s.d
        sec = d.sections[0]
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        sec.left_margin = sec.right_margin = Cm(2.2)
        sec.top_margin, sec.bottom_margin = Cm(2), Cm(2)

        def st(n, size, color=None, bold=None, antes=0, desp=0, linea=None, keep=False):
            e = d.styles[n]
            e.font.name, e.font.size = FUENTE, Pt(size)
            rf = e.element.get_or_add_rPr().get_or_add_rFonts()
            for a in list(rf.attrib):
                if 'heme' in a:
                    del rf.attrib[a]
            for a in ('ascii', 'hAnsi', 'cs', 'eastAsia'):
                rf.set(qn('w:' + a), FUENTE)
            if color: e.font.color.rgb = RGBColor.from_string(color)
            if bold is not None: e.font.bold = bold
            p = e.paragraph_format
            p.space_before, p.space_after = Pt(antes), Pt(desp)
            if linea: p.line_spacing = linea
            p.keep_with_next = keep
            return e
        st('Normal', 11, desp=7, linea=1.15)
        t = st('Title', 26, AZUL, True, desp=10, linea=1.0, keep=True)
        b = t.element.pPr.find(qn('w:pBdr'))
        if b is not None: t.element.pPr.remove(b)
        st('Heading 1', 17, AZUL, True, 22, 7, 1.05, True)
        st('Heading 2', 13, '1B1B1B', True, 14, 4, 1.05, True)
        st('Heading 3', 11, AZUL, True, 10, 3, 1.05, True)
        from docx.enum.style import WD_STYLE_TYPE
        toc = d.styles.add_style('toc 1', WD_STYLE_TYPE.PARAGRAPH)
        toc.base_style = d.styles['Normal']
        toc.paragraph_format.space_after = Pt(2)
        ancho = Cm(21 - 4.4)
        from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
        toc.paragraph_format.tab_stops.add_tab_stop(ancho, WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        rpr = d.styles.element.find('.//' + qn('w:rPrDefault') + '/' + qn('w:rPr'))
        l = rpr.find(qn('w:lang'))
        if l is None:
            l = el('w:lang'); rpr.append(l)
        l.set(qn('w:val'), 'es-ES'); l.set(qn('w:eastAsia'), 'es-ES')
        # listas
        num = d.part.numbering_part.element
        s.num = num

        def abst(i, fmt):
            nv = ''
            for k in range(3):
                txt = {'bullet': '•–•'[k], 'decimal': f'%{k+1}.'}[fmt]
                nv += (f'<w:lvl w:ilvl="{k}"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="{txt}"/><w:lvlJc w:val="left"/>'
                       f'<w:pPr><w:ind w:left="{400+k*400}" w:hanging="400"/></w:pPr><w:rPr><w:rFonts w:ascii="{FUENTE}" w:hAnsi="{FUENTE}"/><w:color w:val="{AZUL}"/></w:rPr></w:lvl>')
            a = parse_xml(f'<w:abstractNum {nsdecls("w")} w:abstractNumId="{i}"><w:multiLevelType w:val="hybridMultilevel"/>{nv}</w:abstractNum>')
            num.insert(0, a)
        abst(90, 'bullet'); abst(91, 'decimal')

    def lista(s, fmt, ini=1):
        i = max([int(x.get(qn('w:numId'))) for x in s.num.findall(qn('w:num'))] + [0]) + 1
        o = f'<w:lvlOverride w:ilvl="0"><w:startOverride w:val="{ini}"/></w:lvlOverride>' if fmt == 'decimal' else ''
        s.num.append(parse_xml(f'<w:num {nsdecls("w")} w:numId="{i}"><w:abstractNumId w:val="{90 if fmt=="bullet" else 91}"/>{o}</w:num>'))
        return i

    def pon_num(s, p, i, lvl):
        pr = p._p.get_or_add_pPr().get_or_add_numPr()
        pr.get_or_add_ilvl().val = lvl
        pr.get_or_add_numId().val = i

    # --- texto con negrita, cursiva, código y enlaces
    RX = re.compile(r'`([^`]+)`|\[((?:[^\[\]]|\[[^\]]*\])+)\]\((<[^>]+>|[^)\s]+)\)|(https?://[^\s<>|]*[^\s<>|.,;:)»])|\*\*\*(.+?)\*\*\*|\*\*(.+?)\*\*(?!\*)|\*([^\s*](?:[^*]*[^\s*])?)\*')

    def texto(s, p, t, b=False, i=False, size=None, dest=None):
        pos = 0
        for m in s.RX.finditer(t):
            s.run(p, t[pos:m.start()], b, i, size, dest)
            pos = m.end()
            c, lt, lu, url, bi, bo, it = m.groups()
            if c is not None: s.run(p, c, b, i, size, dest, mono=True)
            elif lt is not None: s.enlace(p, lt, lu.strip('<>'), b, i, size)
            elif url is not None: s.enlace(p, url, url, b, i, size)
            elif bi is not None: s.texto(p, bi, True, True, size, dest)
            elif bo is not None: s.texto(p, bo, True, i, size, dest)
            else: s.texto(p, it, b, True, size, dest)
        s.run(p, t[pos:], b, i, size, dest)

    def run(s, p, t, b, i, size, dest, mono=False):
        if not t: return
        r = p.add_run(t)
        r.bold, r.italic = b or None, i or None
        if size: r.font.size = Pt(size)
        if mono:
            r.font.name = MONO
            r.font.size = Pt((size or 11) - 1)
        if dest is not None:
            r.font.color.rgb = RGBColor.from_string(AZUL)
            r.font.underline = True
            dest.append(r._r)

    def enlace(s, p, t, u, b, i, size):
        h = OxmlElement('w:hyperlink')
        p._p.append(h)
        if u.startswith('#'):
            h.set(qn('w:anchor'), marca(U.unquote(u[1:])))
        elif u.startswith(('http', 'mailto')):
            h.set(qn('r:id'), p.part.relate_to(u, RT.HYPERLINK, is_external=True))
        else:
            ruta, _, an = u.partition('#')
            q = os.path.normpath(os.path.join(os.path.dirname(s.md), U.unquote(ruta)))
            if not os.path.exists(q): raise SystemExit(f'Enlace roto en {s.md}: {u}')
            if q.startswith(TEXTOS + os.sep): q = os.path.join(RAIZ, os.path.relpath(q, TEXTOS))[:-3] + '.docx'
            rel = os.path.relpath(q, os.path.dirname(s.out)).replace('\\', '/')
            h.set(qn('r:id'), p.part.relate_to(U.quote(rel, safe="/(),"), RT.HYPERLINK, is_external=True))
            if an: h.set(qn('w:anchor'), marca(U.unquote(an)))
        h.set(qn('w:history'), '1')
        if 'http' in t: s.run(p, t, b, i, size, h)
        else: s.texto(p, t, b, i, size, h)

    def lineas_en(s, p, ls, **k):
        for j, l in enumerate(ls):
            if j: p.add_run().add_break()
            s.texto(p, l.strip(), **k)

    def sombra(s, p, fill, borde=None):
        pPr = p._p.get_or_add_pPr()
        if borde:
            pPr.insert_element_before(parse_xml(f'<w:pBdr {nsdecls("w")}><w:left w:val="single" w:sz="18" w:space="10" w:color="{borde}"/></w:pBdr>'),
                                      'w:shd', 'w:tabs', 'w:spacing', 'w:ind', 'w:jc', 'w:rPr')
        if fill:
            pPr.insert_element_before(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="{fill}"/>'),
                                      'w:tabs', 'w:spacing', 'w:ind', 'w:jc', 'w:rPr')

    # --- bloques
    def titulo(s, nivel, t):
        if nivel == 1:
            p = s.d.add_paragraph(style='Title')
            s.nombre = re.sub(r'[*`]', '', t)
        else:
            p = s.d.add_paragraph(style=f'Heading {nivel-1}')
        m = marca(slug(t))
        s.n += 1
        p._p.append(el('w:bookmarkStart', id=s.n, name=m))
        s.texto(p, t)
        p._p.append(el('w:bookmarkEnd', id=s.n))
        if nivel == 2: s.titulos.append((m, re.sub(r'[*`]', '', re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t))))

    def tabla(s, filas):
        def celdas(l):
            return [c.strip() for c in re.split(r'(?<!\\)\|', l.strip().strip('|'))]
        cab, cuerpo = celdas(filas[0]), [celdas(f) for f in filas[2:]]
        n = len(cab)
        cuerpo = [(f + [''] * n)[:n] for f in cuerpo]
        ancha = n >= 6
        if ancha: s.gira(True)
        total = 29.7 - 4.4 if ancha else 21 - 4.4
        size = 8.5 if n >= 7 else 9.5 if n >= 4 else 10
        car = size * 0.0192          # ancho medio de un carácter, en cm
        limpio = lambda t: re.sub(r'\[([^\]]*)\]\((?:<[^>]+>|[^)\s]+)\)', r'\1', t).replace('**', '').replace('`', '').replace('*', '')
        minimo, peso = [], []
        for k in range(n):
            col = [limpio(f[k]) for f in cuerpo] + [limpio(cab[k])]
            pal = max((len(w) for t in col for w in re.split(r'[\s/]', t)), default=1)
            minimo.append(min(pal, 24) * car * 1.12 + 0.42)
            largo = max(len(t) for t in col)
            peso.append(math.sqrt(sum(map(len, col)) / len(col) * largo) + 1)
        if sum(minimo) > total: minimo = [x * total / sum(minimo) for x in minimo]
        resto = total - sum(minimo)
        an = [a + resto * w / sum(peso) for a, w in zip(minimo, peso)]
        tb = s.d.add_table(rows=0, cols=n)
        tb.autofit = False
        pr = tb._tbl.tblPr
        for x in pr.findall(qn('w:tblW')): pr.remove(x)
        pr.insert_element_before(el('w:tblW', w=round(total * 567), type='dxa'), 'w:jc', 'w:tblBorders', 'w:tblLayout', 'w:tblCellMar', 'w:tblLook')
        pr.insert_element_before(parse_xml(f'<w:tblBorders {nsdecls("w")}><w:top w:val="single" w:sz="8" w:color="{AZUL}"/><w:bottom w:val="single" w:sz="4" w:color="BFBFBF"/><w:insideH w:val="single" w:sz="4" w:color="D9D9D9"/></w:tblBorders>'),
                                 'w:shd', 'w:tblLayout', 'w:tblCellMar', 'w:tblLook')
        pr.insert_element_before(parse_xml(f'<w:tblCellMar {nsdecls("w")}><w:top w:w="60" w:type="dxa"/><w:left w:w="85" w:type="dxa"/><w:bottom w:w="60" w:type="dxa"/><w:right w:w="85" w:type="dxa"/></w:tblCellMar>'), 'w:tblLook')
        for g, a in zip(tb._tbl.tblGrid.findall(qn('w:gridCol')), an): g.set(qn('w:w'), str(round(a * 567)))
        for j, f in enumerate([cab] + cuerpo):
            r = tb.add_row()
            trp = r._tr.get_or_add_trPr()
            trp.append(el('w:cantSplit'))
            if j == 0: trp.append(el('w:tblHeader'))
            for k, c in enumerate(r.cells):
                c.width = Cm(an[k])
                p = c.paragraphs[0]
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.05
                if j == 0:
                    c._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="E9EDF8"/>'))
                    p.paragraph_format.keep_with_next = True
                s.texto(p, f[k].replace('\\|', '|'), b=j == 0, size=size)
        if ancha: s.girar_luego = True
        else:
            p = s.d.add_paragraph()
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = Pt(8)

    apaisada = False
    girar_luego = False

    def gira(s, ap):
        s.girar_luego = False
        if s.apaisada == ap: return
        # el título que precede a la tabla se va con ella a la página apaisada
        cuerpo = s.d.element.body
        mover = []
        if ap:
            hijos = [x for x in cuerpo if x.tag != qn('w:sectPr')]
            while hijos and hijos[-1].tag == qn('w:p'):
                st = hijos[-1].find(qn('w:pPr') + '/' + qn('w:pStyle'))
                if st is None or not st.get(qn('w:val')).startswith('Heading'): break
                mover.insert(0, hijos.pop())
            for x in mover: cuerpo.remove(x)
        sec = s.d.add_section(WD_SECTION.NEW_PAGE)
        for x in mover: cuerpo.insert(len(cuerpo) - 1, x)
        sec.orientation = WD_ORIENT.LANDSCAPE if ap else WD_ORIENT.PORTRAIT
        sec.page_width, sec.page_height = (Cm(29.7), Cm(21)) if ap else (Cm(21), Cm(29.7))
        s.apaisada = ap

    def cuerpo(s):
        L, k = s.lineas, 0
        especial = re.compile(r'^(#{1,4} |```|\||>|---+\s*$|\s*- |\s*\d+\. )')
        listas = {}
        while k < len(L):
            l = L[k].rstrip('\r')
            if not l.strip(): k += 1; continue
            es_tabla = l.startswith('|')
            if s.girar_luego and not es_tabla and not re.match(r'^---+\s*$', l):
                # una tabla ancha muy seguida no obliga a volver a vertical
                prox = next((x for x in L[k:k + 8] if x.startswith('|')), None)
                if not (prox and prox.count('|') >= 7): s.gira(False)
                else: s.girar_luego = False
            m = re.match(r'^(\s*)(-|\d+\.) (.*)$', l)
            if not m: listas = {}
            if h := re.match(r'^(#{1,4}) (.*)$', l):
                s.titulo(len(h[1]), h[2].strip()); k += 1
            elif l.startswith('```'):
                b = []; k += 1
                while not L[k].startswith('```'): b.append(L[k].rstrip('\r')); k += 1
                k += 1
                p = s.d.add_paragraph()
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.keep_together = True
                s.sombra(p, 'F4F4F1')
                for j, x in enumerate(b):
                    r = p.add_run(x)
                    r.font.name, r.font.size = MONO, Pt(8.5)
                    r._r.rPr.rFonts.set(qn('w:cs'), MONO)
                    if j < len(b) - 1: r.add_break()
            elif es_tabla:
                b = []
                while k < len(L) and L[k].startswith('|'): b.append(L[k].rstrip('\r')); k += 1
                s.tabla(b)
            elif re.match(r'^---+\s*$', l): k += 1
            elif l.startswith('>'):
                b = []
                while k < len(L) and L[k].startswith('>'): b.append(L[k].rstrip('\r')[1:].strip()); k += 1
                for par in re.split(r'\n\n+', '\n'.join(b)):
                    p = s.d.add_paragraph()
                    p.paragraph_format.left_indent = Cm(.5)
                    s.sombra(p, None, AZUL)
                    s.lineas_en(p, par.split('\n'))
                    p.paragraph_format.space_after = Pt(10)
            elif m:
                niv = min(len(m[1]) // 2, 2)
                fmt = 'bullet' if m[2] == '-' else 'decimal'
                for x in [x for x in listas if x > niv]: del listas[x]
                if listas.get(niv, ('', 0))[0] != fmt:
                    listas[niv] = (fmt, s.lista(fmt, int(m[2][:-1]) if fmt == 'decimal' else 1))
                p = s.d.add_paragraph()
                p.paragraph_format.space_after = Pt(3)
                s.pon_num(p, listas[niv][1], niv)
                s.texto(p, m[3]); k += 1
                if k < len(L) and not L[k].strip(): p.paragraph_format.space_after = Pt(7)
            else:
                b = []
                while k < len(L) and L[k].strip() and not (b and especial.match(L[k])): b.append(L[k].rstrip('\r')); k += 1
                s.lineas_en(s.d.add_paragraph(), b)
        if len(s.titulos) >= 7: s.indice()
        s.pie()
        cp = s.d.core_properties
        cp.title, cp.author, cp.comments, cp.language = s.nombre, 'Letras de Toledo', '', 'es-ES'

    def indice(s):
        """Índice de Word con los apartados, justo antes del primero."""
        primero = next(p for p in s.d.paragraphs if p.style.name == 'Heading 1')
        c = lambda t: el('w:fldChar', fldCharType=t)
        cab = primero.insert_paragraph_before()
        r = cab.add_run('Índice'); r.bold = True; r.font.size = Pt(13)
        cab.paragraph_format.space_before, cab.paragraph_format.space_after = Pt(10), Pt(4)
        cab.paragraph_format.keep_with_next = True
        for j, (m, t) in enumerate(s.titulos):
            p = primero.insert_paragraph_before(style='toc 1')
            if j == 0:
                p.add_run()._r.append(c('begin'))
                x = el('w:instrText'); x.text = ' TOC \\o "1-1" \\h \\z \\u '; x.set(qn('xml:space'), 'preserve')
                p.add_run()._r.append(x)
                p.add_run()._r.append(c('separate'))
            h = el('w:hyperlink', anchor=m, history=1); p._p.append(h)
            r = p.add_run(t + ('\t' + str(s.paginas[m]) if m in s.paginas else '')); h.append(r._r)
            if j == len(s.titulos) - 1: p.add_run()._r.append(c('end'))

    def pie(s):
        f = s.d.sections[0].footer
        p = f.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        def r(t=None, x=None):
            q = p.add_run(t or ''); q.font.size = Pt(8.5); q.font.color.rgb = RGBColor.from_string(GRIS)
            if x is not None: q._r.append(x)
        n = s.nombre
        r(('Letras de Toledo · ' + n if n != 'Letras de Toledo' else n) + ' · ')
        r(x=el('w:fldChar', fldCharType='begin'))
        i = el('w:instrText'); i.text = 'PAGE'; r(x=i)
        r(x=el('w:fldChar', fldCharType='separate')); r('1'); r(x=el('w:fldChar', fldCharType='end'))


# --- cambios hechos a mano
def parrafos(f):
    from lxml import etree
    z = zipfile.ZipFile(f)
    ps = []
    for p in etree.fromstring(z.read('word/document.xml')).iter(qn('w:p')):
        t = ''.join(x.text or '' if x.tag == qn('w:t') else ' ' for x in p.iter(qn('w:t'), qn('w:br'), qn('w:tab')) if x.getparent().tag == qn('w:r'))
        if t.strip(): ps.append(re.sub(r'\s+', ' ', t).strip())
    co = []
    if 'word/comments.xml' in z.namelist():
        for c in etree.fromstring(z.read('word/comments.xml')).iter(qn('w:comment')):
            co.append(''.join(x.text or '' for x in c.iter(qn('w:t'))))
    return ps, co


def huella(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()


def paginas(f, m, pdf=None):
    """Pregunta a Word en qué página cae cada apartado. Sin Word, índice sin números."""
    ps = """$ErrorActionPreference='Stop'; $w=New-Object -ComObject Word.Application; $w.Visible=$false; $w.DisplayAlerts=0
try { $d=$w.Documents.Open('%s',$false,$true,$false)
foreach($b in '%s'.Split(',')) { if($b -and $d.Bookmarks.Exists($b)) { "$b=$($d.Bookmarks.Item($b).Range.Information(1))" } }
if('%s') { $d.ExportAsFixedFormat('%s',17) }
$d.Close(0) } finally { $w.Quit() }""" % (os.path.abspath(f).replace("'", "''"), ','.join(m), pdf or '', os.path.abspath(pdf).replace("'", "''") if pdf else '')
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    if r.returncode: print('aviso: Word no ha respondido;', r.stderr[:200])
    return {a: int(b) for a, b in re.findall(r'(m_\w+)=(\d+)', r.stdout)}


def main():
    a = sys.argv[1:]
    op = {x for x in a if x.startswith('--')}; filtro = [x for x in a if not x.startswith('--')]
    est = json.load(open(ESTADO, encoding='utf8')) if os.path.exists(ESTADO) else {}
    motor = huella(os.path.abspath(__file__))
    tmp = tempfile.mkdtemp()
    for md in sorted(glob.glob(os.path.join(TEXTOS, '**', '*.md'), recursive=True)):
        if filtro and not any(x in md for x in filtro): continue
        k = os.path.relpath(md, TEXTOS).replace('\\', '/')
        out = os.path.join(RAIZ, k)[:-3] + '.docx'
        e = est.get(k, {})
        tocado = os.path.exists(out) and huella(out) != e.get('word')
        if '--cambios' in op:
            if tocado:
                prueba = os.path.join(tmp, 'x.docx'); Doc(md, e.get('paginas')).d.save(prueba)
                v, _ = parrafos(prueba); n, co = parrafos(out)
                print(f'== {k}')
                for l in difflib.unified_diff(v, n, 'texto', 'word', lineterm='', n=0):
                    if l[:2] not in ('--', '++', '@@'): print('  ', l)
                for c in co: print('   comentario:', c)
            continue
        if tocado and '--pisar' not in op:
            print('TOCADO A MANO, no se rehace:', k, '(ver con --cambios)'); continue
        if os.path.exists(out) and e.get('texto') == huella(md) and e.get('motor') == motor and not op & {'--todo', '--pisar'}:
            continue
        doc = Doc(md)
        pag = {}
        if len(doc.titulos) >= 7:
            # la primera pasada lleva un número provisional para que el índice ocupe lo mismo
            doc = Doc(md, {m: 1 for m, _ in doc.titulos})
            prueba = os.path.join(tmp, 'p.docx'); doc.d.save(prueba)
            pag = paginas(prueba, [m for m, _ in doc.titulos])
            doc = Doc(md, pag)
        try: doc.d.save(out)
        except PermissionError:
            print('ABIERTO EN WORD, ciérralo y repite:', k); continue
        est[k] = {'texto': huella(md), 'word': huella(out), 'motor': motor, 'paginas': pag}
        json.dump(est, open(ESTADO, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
        print('hecho:', os.path.relpath(out, RAIZ))


if __name__ == '__main__': main()
