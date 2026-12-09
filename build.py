#!/usr/bin/env python3
"""Genera source.pcfsite.com en dist/ a partir de data/juegos.json y site/ (sin dependencias).

  python3 build.py            → dist/ listo para publicar
  python3 -m http.server -d dist 8000   → vista previa en http://localhost:8000/

Páginas: portada (/), ficha de cada juego (/<id>), /como-funciona, /diario y /condiciones. La barra, las secciones y el pie los
pinta site/topbar.js (generado aquí desde topbar.src.js), igual que en las demás zonas de pcfsite.com.
"""
import datetime
import hashlib
import html
import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "site")
DIST = os.path.join(HERE, "dist")
BASE_URL = "https://source.pcfsite.com"

e = html.escape
CORNERS = '<i class="corner tl"></i><i class="corner tr"></i><i class="corner bl"></i><i class="corner br"></i>'


def version():
    """v1.AA.MMDD.HHMM, como el resto de zonas de pcfsite.com."""
    n = datetime.datetime.now()
    return f"1.{n:%y}.{n:%m%d}.{n:%H%M}"


def pagina(ruta, titulo, descripcion, cuerpo, imagen=None, v="", app=None):
    """Documento completo: cabecera con Open Graph, estilos del diseño y la barra común. Con app=(id, nombre), la ficha
    de un juego: «Añadir a pantalla de inicio» lo llama solo por su nombre y con el icono de su MANAGER.EXE
    (site/pcf/pwa, tools/iconos_pwa.py)."""
    url = BASE_URL + ruta
    og = BASE_URL + (imagen or "/pcf/img/og.jpg")
    ruta_og = os.path.join(SITE, (imagen or "/pcf/img/og.jpg").lstrip("/"))
    with open(ruta_og, "rb") as f:   # las redes guardan cada imagen por su URL
        og += "?v=" + hashlib.sha256(f.read()).hexdigest()[:10]
    css = "".join(f'<link rel="stylesheet" href="/pcf/{n}?v={v}">' for n in ("fonts.css", "ds.css", "comun.css", "source.css"))
    toque = "/pcf/img/apple-touch-icon.png?v=20261207"
    if app and os.path.exists(os.path.join(SITE, "pcf", "pwa", f"{app[0]}-180.png")):
        toque = f"/pcf/pwa/{app[0]}-180.png?v={v}"
    inicio = f'<link rel="apple-touch-icon" href="{toque}">'
    if app:
        inicio += f'\n<meta name="apple-mobile-web-app-title" content="{e(app[1])}">'
        if os.path.exists(os.path.join(SITE, "pcf", "pwa", f"{app[0]}.webmanifest")):   # en Android abre el juego
            inicio += f'\n<link rel="manifest" href="/pcf/pwa/{app[0]}.webmanifest?v={v}">'

    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="PCFSITE.COM">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descripcion)}">
<meta property="og:image" content="{og}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:image" content="{og}">
<meta property="og:locale" content="es_ES">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#5980a6">
<link rel="icon" href="/pcf/img/favicon.svg?v=20261207" type="image/svg+xml">
<link rel="icon" href="/favicon.ico?v=20261207" sizes="48x48">
{inicio}
{css}
<script src="/pcf/tema.js?v={v}"></script>
</head>
<body>
<div class="wrap">
<main id="contenido">
{cuerpo}
</main>
</div>
<div class="visor" id="visor"><img alt=""></div>
<script src="/topbar.js?v={v}"></script>
<script src="/pcf/visor.js?v={v}"></script>
<script src="/pcf/juego.js?v={v}"></script>
<script src="/pcf/estado.js?v={v}"></script>
<script src="/pcf/carrusel.js?v={v}"></script>
</body>
</html>
"""


def captura(juego, cid):
    # con la huella del fichero: las imágenes se guardan 30 días (navegador y Cloudflare) y, si una captura cambia,
    # con la misma dirección se seguiría viendo la antigua
    ruta = f"/pcf/img/capturas/{juego}/{cid}.jpg"
    try:
        with open(os.path.join(SITE, ruta.lstrip("/")), "rb") as f:
            return ruta + "?h=" + hashlib.sha256(f.read()).hexdigest()[:10]
    except OSError:
        return ruta


# estado del juego → etiqueta (los «proximamente» salen atenuados)
ETIQUETAS = {"completado": ("tag-ok", "Completado"), "en-curso": ("tag-curso", "En curso"),
             "proximamente": ("tag-prox", "Próximamente")}


def etiqueta(j):
    if j["estado"] == "completado":   # lo normal: sin etiqueta (solo se marcan «En curso» y «Próximamente»)
        return ""
    clase, texto = ETIQUETAS[j["estado"]]
    return f'<span class="tag {clase}">{texto}</span>'


def jugable(j):
    return any(x.get("jugar") for x in j.get("versiones", []))


# Diseño Coleccionista (9-dic-2026): cada juego lleva bajo la captura el «lomo» del color de su temporada
LOMOS = {1994: "#2d3c48", 1995: "#8a6a35", 1996: "#4a5c43", 1997: "#5a55a0", 1998: "#405b72", 1999: "#1f4a5a",
         2000: "#4f7d1f", 2001: "#1d324f"}


def tarjeta(j):
    prox = j["estado"] == "proximamente"
    if j.get("portada"):
        cover = f'<img class="shot" src="{captura(j["id"], j["portada"])}" alt="" loading="lazy">'
    else:
        cover = f'<span class="ver">{e(j["nombre"].split()[-1])}</span>'
    tag = etiqueta(j)
    # jugadores en línea de este juego (todas sus versiones): lo rellena site/pcf/estado.js con /estado.json
    ids = " ".join(dict.fromkeys([j["id"]] + [v["id"] for v in j.get("versiones", []) if v.get("id")]))
    enlinea = "" if prox else '<span class="enlinea" title="Jugadores en línea ahora"><i></i><b>0</b></span>'
    return (f'<a class="card-g blueprint{" prox" if prox else ""}" href="/{j["id"]}" data-ids="{e(ids)}" style="--lomo:{LOMOS.get(j["anio"], "#5d6166")}">{CORNERS}'
            f'<div class="cover">{cover}<div class="tags">{tag}</div>{enlinea}</div><span class="lomo" aria-hidden="true"></span>'
            f'<div class="body"><span class="name">{e(j["nombre"])}</span><span class="anio">{j["anio"]}</span>'
            f'<span class="meta">{temporada(j)}{j["anio"]}</span>'
            f'<p class="meta resumen">{e(j["resumen"])}</p></div></a>')


def temporada(j):
    """«Temporada 98/99 · » delante del año; los juegos que no son de una temporada (Catálogo) no la llevan."""
    return f'Temporada {e(j["temporada"])} · ' if j.get("temporada") else ""


# los apartados de la portada («grupo» en data/juegos.json; sin él, España)
GRUPOS = [("pcbasket", "PC Basket"), ("espana", "PC Fútbol (Dinamic Multimedia)"), ("seleccion", "Selección Española"), ("internacional", "Internacional"), ("clubes", "Clubes"), ("catalogo", "Catálogo")]


def grupo(titulo, juegos, gid=""):
    if not juegos:
        return ""
    return (f'<section class="cat cat-juegos" id="g-{gid}">\n  <div class="cat-head"><h2>{titulo}</h2><span class="cnt">{len(juegos)} en el proyecto</span></div>\n'
            f'  <div class="grid">{"".join(tarjeta(j) for j in juegos)}</div>\n</section>\n')


def collage(juegos):
    """La placa de la portada: todas las capturas de todos los juegos, entrelazadas (una de cada juego por turno) y
    enlazadas a su ficha; cada séptima a doble tamaño para dar ritmo. El pie dice cuántas son."""
    colas = [[(j, c) for c in j.get("capturas", [])] for j in juegos if j.get("capturas")]
    orden = []
    while any(colas):
        for q in colas:
            if q: orden.append(q.pop(0))
    tiles = "".join(f'<a class="c" href="/{j["id"]}" title="{e(j["nombre"])}: {e(c["texto"])}">'
                    f'<img src="{captura(j["id"], c["id"])}" alt="{e(j["nombre"])}: {e(c["texto"])}" loading="lazy"></a>' for j, c in orden)
    return (f'<div class="hero-collage" aria-label="Capturas de los juegos">{tiles}'
            f'<span class="hero-collage-pie"><span>{len(colas)} juegos · {len(orden)} capturas</span><span>reales, de la versión traducida</span></span></div>')


APP_URL = "https://github.com/nuvolacat/pcfsite-source/releases/latest"
# El carrusel de la cabecera (diseño Coleccionista): juego, captura de fondo, lo de encima del nombre y el texto (sacado
# de su ficha, más corto). Un juego que no esté en data/juegos.json o no tenga esa captura se salta.
CARRUSEL = [
    ("pcf7", "partido-3d", "Temporada 98/99 · 1998", "PC Fútbol 7 completo, traducido desde el programa original de 1998: el manager, el simulador 3D, la base de datos, InfoFútbol y los vídeos."),
    ("pcf6", "partido-3d", "Temporada 97/98 · 1997", "Completo, en su edición base y en la Edición de Oro: Liga Manager, Promanager, partidos en 3D, base de datos e historia."),
    ("pcf5", "partido-3d", "Temporada 96/97 · 1996", "Completo, en su edición base y en la Edición de Oro: Liga Manager, Promanager, partidos en 3D, base de datos e historia, con las partidas guardadas en tu cuenta."),
    ("pcf2001", "partido-3d", "Temporada 01/02 · 2001", "Con las 13 actualizaciones oficiales (versión 3.6), traducido desde el programa original y sus seis DLL propias: Euromanager, oficina y partidos en modo resultado y en 3D."),
    ("pcbasket6", "partido", "Temporada 97/98 · 1998", "PC Basket 6.0 y su ampliación, PC Basket 6.5, traducidos desde el programa original de Windows: base de datos, partido amistoso con el simulador en 3D y Liga Manager."),
    ("hollywoodmonsters", "mansion", "Aventura gráfica · 1997", "La aventura de Péndulo Studios: los periodistas Sue Bergman y Ron Ashman, de The Quill, cubren la fiesta anual de los monstruos del cine, y Sue desaparece esa misma noche."),
    ("runaway", "callejon", "Aventura gráfica · 2001", "Brian Basco, un estudiante camino de Berkeley, atropella a Gina y acaba huyendo con ella de la mafia por medio Estados Unidos."),
]


def carrusel_diapo(juegos, jid, cap, kick, texto):
    j = next((x for x in juegos if x["id"] == jid), None)
    c = j and next((x for x in j.get("capturas", []) if x["id"] == cap), None)
    if not c:
        return None
    nombre = j["nombre"].split(":")[0]
    return {"id": jid, "nombre": nombre, "kick": kick, "texto": texto, "img": captura(jid, cap), "alt": f'{j["nombre"]}: {c["texto"]}'}
# las cifras de la cabecera, con el texto corto (caben las tres en una fila)
CORTO = {"versiones jugables en el navegador": "versiones jugables", "jugadores en línea ahora": "jugando ahora"}


def portada_col(juegos, datos):
    """Portada del diseño Coleccionista (el de por defecto desde el 9-dic-2026): la cabecera es un carrusel de juegos
    (CARRUSEL; lo mueve site/pcf/carrusel.js), y debajo las cifras y los botones de cada apartado. Va siempre en la página; la enseña la hoja del tema (/_tema) y la esconde source.css
    con el diseño original. Las tarjetas son las mismas de siempre (estado.js las ordena, oculta y cuenta)."""
    cifras = "".join(
        f'<div><b{" data-vivo=" + chr(34) + e(c["vivo"]) + chr(34) + " class=" + chr(34) + "rojo" + chr(34) if c.get("vivo") else ""}>'
        f'{e(c["valor"])}</b><span>{e(CORTO.get(c["texto"], c["texto"]))}</span></div>' for c in datos["cifras"])
    nombres = dict(GRUPOS)
    cuenta = [(g, sum(1 for x in juegos if x.get("grupo", "espana") == g)) for g, _ in GRUPOS]
    chips = "".join(f'<a href="#g-{g}">{e(nombres[g].split(" (")[0])} · {n}</a>' for g, n in cuenta if n)
    diapos = [x for x in (carrusel_diapo(juegos, *d) for d in CARRUSEL) if x]
    fotos = "".join(f'<img class="sl-img{" on" if n == 0 else ""}" src="{d["img"]}" alt="{e(d["alt"])}"{"" if n == 0 else " loading=" + chr(34) + "lazy" + chr(34)}>'
                    for n, d in enumerate(diapos))
    textos = "".join(f'''<div class="sl-txt{" on" if n == 0 else ""}" id="sl-{n}" role="tabpanel" aria-roledescription="diapositiva" aria-label="{n + 1} de {len(diapos)}: {e(d["nombre"])}"{"" if n == 0 else " hidden"}>
      <span class="sl-kick">{e(d["kick"])}</span>
      <h2 class="sl-nombre">{e(d["nombre"])}</h2>
      <p>{e(d["texto"])}</p>
      <div class="sl-acts"><a class="sl-jugar" href="/{d["id"]}#jugar">▶ Jugar en el navegador</a><a class="sl-ficha" href="/{d["id"]}">Ver la ficha</a></div>
    </div>''' for n, d in enumerate(diapos))
    puntos = "".join(f'<button type="button" role="tab" class="sl-punto" aria-controls="sl-{n}" aria-label="{e(d["nombre"])}" aria-selected="{"true" if n == 0 else "false"}"><span></span></button>'
                     for n, d in enumerate(diapos))
    return f"""<section class="sl solo-col" data-carrusel aria-roledescription="carrusel" aria-label="Juegos destacados">
  <div class="sl-fotos" aria-hidden="true">{fotos}</div>
  <div class="sl-in">
    <h1 class="sl-h1">Los clásicos, traducidos desde su propio código</h1>
    <div class="sl-textos" aria-live="polite">{textos}</div>
    <div class="sl-mandos">
      <button type="button" class="sl-flecha" data-paso="-1" aria-label="Juego anterior"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M15 5l-7 7 7 7"/></svg></button>
      <div class="sl-puntos" role="tablist" aria-label="Elegir juego">{puntos}</div>
      <button type="button" class="sl-flecha" data-paso="1" aria-label="Juego siguiente"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M9 5l7 7-7 7"/></svg></button>
      <span class="sl-cuenta">1 / {len(diapos)}</span>
    </div>
  </div>
</section>
<div class="sc-cifras solo-col">{cifras}<a class="sc-btn2" href="{APP_URL}">Descargar la app</a></div>
<nav class="sc-chips solo-col" aria-label="Apartados"><a href="#g-{GRUPOS[0][0]}" aria-current="true">Todos · {len(juegos)}</a>{chips}</nav>
"""


def como_col():
    return """<section class="sc-como solo-col">
  <div><p>Cómo se hace</p><h2>Nada se reescribe a mano</h2><a href="/como-funciona">Leer más →</a></div>
  <div><b>01 · Traducir</b><span>Cada función del programa original se traduce a C: las mismas operaciones, en el mismo orden.</span></div>
  <div><b>02 · Reconstruir Windows</b><span>Lo que el juego le pedía a Windows 98 (ventanas, DirectX, sonido, vídeo) se hace de nuevo sobre SDL.</span></div>
  <div><b>03 · Comprobar</b><span>Guiones automáticos y capturas, comparando con el original, hasta que todo funciona igual.</span></div>
</section>
"""


def portada(datos, v):
    juegos = datos["juegos"]
    destacado = next((j for j in juegos if j.get("destacado")), next(j for j in juegos if j["estado"] != "proximamente"))
    # «vivo»: la cifra la pone site/pcf/estado.js con lo que diga /estado.json (jugando = jugadores en línea ahora)
    cifras = "".join(f'<div><span class="big num"{" data-vivo=" + chr(34) + e(c["vivo"]) + chr(34) if c.get("vivo") else ""}>{e(c["valor"])}</span><span class="label">{e(c["texto"])}</span></div>'
                     for c in datos["cifras"])
    cuerpo = f"""
<section class="hero blueprint solo-orig">{CORNERS}
  <div class="hero-txt">
    <span class="kicker">El código de los PC Fútbol</span>
    <h1>Los clásicos, traducidos desde su propio código</h1>
    <p>Recuperamos el programa original de cada PC Fútbol, instrucción a instrucción, y lo convertimos en código
       fuente moderno. El resultado es el mismo juego, sin emuladores, funcionando en los ordenadores de hoy.</p>
    <div class="acts">
      <a class="btn btn-primary blueprint" href="/como-funciona">{CORNERS}Cómo funciona</a>
    </div>
  </div>
  {collage(juegos)}
</section>

<div class="cifras solo-orig">{cifras}</div>

{portada_col(juegos, datos)}
{"".join(grupo(t, [j for j in juegos if j.get("grupo", "espana") == g], g) for g, t in GRUPOS)}
<section class="cat solo-orig">
  <div class="cat-head"><h2>Cómo se hace</h2><a class="cnt lnk" href="/como-funciona">Leer más →</a></div>
  <div class="pasos">
    <div class="paso blueprint">{CORNERS}<span class="n">01</span><h3>Traducir</h3>
      <p>Cada función del programa original se traduce a C: las mismas operaciones, en el mismo orden. Nada se
         reescribe a mano ni se inventa.</p></div>
    <div class="paso blueprint">{CORNERS}<span class="n">02</span><h3>Reconstruir Windows</h3>
      <p>Lo que el juego le pedía a Windows 98 (ventanas, DirectX, sonido, vídeo) se vuelve a hacer desde cero
         sobre SDL, para que funcione en cualquier sistema.</p></div>
    <div class="paso blueprint">{CORNERS}<span class="n">03</span><h3>Comprobar</h3>
      <p>Recorremos el juego con guiones automáticos y capturas, comparando con el original, hasta que todo
         funciona igual.</p></div>
  </div>
</section>

{como_col()}
<p class="aviso-cd">Los juegos ya traducidos se pueden jugar aquí mismo, en el navegador: el mismo programa de 1998,
sin emuladores ni instalaciones.</p>
"""
    return pagina("/", "source.pcfsite.com · El código de los PC Fútbol",
                  "Los PC Fútbol clásicos traducidos desde su propio código a aplicaciones modernas, sin emuladores.",
                  cuerpo, None, v)



# partidas de juegos.pcfsite.com («Mis partidas» → <clave>.pcfsave) que Source convierte (servicio/pcfsave.py): la
# versión de Source → el fichero que se descarga allí (el 7 de allí es el 7 Plus; el 5.0 y el 6.0, las Ediciones de Oro)
PCFSAVE = {"pcf7plus": "v86_pcf7", "pcf5oro": "v86_pcf5", "pcf6oro": "v86_pcf6", "pcf6arg": "v86_pcf6arg",
           "pcf5arg": "v86_pcf5arg", "pcf4": "v86_pcf4", "pcf2000": "pcf2000", "pcf2001": "pcf2001"}


def de_juegos(j):
    vs = [x for x in j.get("versiones", []) if x.get("jugar") and x["id"] in PCFSAVE]
    if not vs:
        return ""
    x = vs[0]
    cual = ", elige arriba «" + e(x["nombre"]) + "»" if len([y for y in j["versiones"] if y.get("jugar")]) > 1 else ""
    return (" ¿Vienes de juegos.pcfsite.com? Descarga allí tu partida en «Mis partidas» (el fichero " + PCFSAVE[x["id"]]
            + ".pcfsave)" + cual + " y cárgala aquí con «Cargar partidas». Aviso: allí el juego corría en un Windows"
            " 98 o un MS-DOS emulado, un sistema totalmente distinto, y su partida hay que adaptarla al nuevo lanzador"
            " nativo; no podemos asegurar que todas funcionen.")


def ficha(j, v):
    prox = j["estado"] == "proximamente"
    tag = etiqueta(j)
    fondo = f'<div class="ficha-fondo" style="background-image:url(\'{captura(j["id"], j["fondo"])}?v={v}\')" aria-hidden="true"></div>' if j.get("fondo") else ""
    partes = [f"""{fondo}
<div class="ficha-head"><h1>{e(j["nombre"])}</h1>{tag}<span class="meta">{temporada(j)}{j["anio"]} · Dinamic Multimedia</span></div>
<p class="ficha-intro">{e(j["resumen"])}</p>"""]
    jugables = [x for x in j.get("versiones", []) if x.get("jugar")]
    if jugables:
        # el juego, incrustado (se carga al pulsar: son 9 MB de programa y 2 GB de memoria); encima, un botón por
        # versión solo si hay más de una (las que aún no están, desactivadas); juego.js cambia de versión
        ini = jugables[0]
        vers = "".join(
            f'<button class="ver{" on" if x is ini else ""}" type="button" data-id="{x["id"]}" data-jugar="{x["jugar"]}" '
            f'data-nombre="{e(x["nombre"])}"{" aria-pressed=\"true\"" if x is ini else ""}>{e(x["nombre"])}</button>' if x.get("jugar") else
            f'<button class="ver" type="button" disabled>{e(x["nombre"])}<small>Próximamente</small></button>'
            for x in j["versiones"])
        partes.append(f"""
<section class="juego" id="jugar">
  {f'<div class="juego-versiones" role="group" aria-label="Versión">{vers}</div>' if len(j["versiones"]) > 1 else ""}
  <div class="juego-marco blueprint" data-juego="{ini["jugar"]}" data-partidas="{ini["jugar"]}partidas.js" data-nombre="{ini["id"]}">{CORNERS}
    <img class="juego-poster" src="{captura(j["id"], j["portada"])}" alt="">
    <button class="btn btn-primary blueprint juego-boton" type="button">{CORNERS}Jugar a <span class="juego-nombre">{e(ini["nombre"])}</span></button>
  </div>
  <div class="juego-pie"><span class="meta">Hace falta la cuenta de pcfsite · Ordenador con Chrome, Edge, Firefox o Safari recientes · 2 GB de memoria libre</span>
    <span class="juego-botones">
      <button class="btn btn-secondary juego-exportar" type="button">Descargar mis partidas</button>
      <button class="btn btn-secondary juego-importar" type="button">Cargar partidas</button>
      <input class="juego-fichero" type="file" accept=".json,.pcfsave,.zip,application/json,application/zip" hidden>
      <button class="btn btn-secondary juego-completa" type="button" hidden>Pantalla completa</button>
    </span></div>
  <p class="juego-partidas meta">Las partidas se guardan en este navegador y, si entras con tu cuenta de pcfsite, también
    en el servidor: así las recuperas desde cualquier ordenador. No se garantiza que se conserven: si una partida te
    importa, descarga tu copia (<a href="/condiciones">condiciones</a>).{
    de_juegos(j)}</p>
</section>""")
    if j.get("capturas"):
        figs = "".join(f'<figure><img src="{captura(j["id"], c["id"])}" alt="{e(c["texto"])}" loading="lazy" data-visor>'
                       f'<figcaption>{e(c["texto"])}</figcaption></figure>' for c in j["capturas"])
        partes.append(f'<section class="cat"><div class="cat-head"><h2>Capturas</h2><span class="cnt">reales, de la versión traducida</span></div><div class="galeria">{figs}</div></section>')
    if j.get("funciona") or j.get("pendiente"):
        ok = "".join(f"<li>{e(x)}</li>" for x in j.get("funciona", []))
        pe = "".join(f"<li>{e(x)}</li>" for x in j.get("pendiente", []))
        cajas = f'<div class="lista ok blueprint">{CORNERS}<h2>Funciona</h2><ul>{ok}</ul></div>'
        if pe:
            cajas += f'<div class="lista pend blueprint">{CORNERS}<h2>Pendiente</h2><ul>{pe}</ul></div>'
        partes.append(f'<section class="cat"><div class="cat-head"><h2>Estado</h2></div><div class="{"dos" if pe else "uno"}">{cajas}</div></section>')
    if j.get("plataformas"):
        ps = "".join(f'<span class="p"><b>{e(p["nombre"])}</b>'
                     + ('<span class="tag tag-ok">Funciona</span>' if p["estado"] == "funciona" else '<span class="tag tag-prox">Previsto</span>')
                     + "</span>" for p in j["plataformas"])
        partes.append(f'<section class="cat"><div class="cat-head"><h2>Plataformas</h2></div><div class="plat">{ps}</div></section>')
    if j.get("notas"):
        partes.append('<div class="notas">' + "".join(f"<p>{e(n)}</p>" for n in j["notas"]) + "</div>")
    if j.get("hitos"):
        hs = "".join(f'<li><span class="f">{fecha(h["fecha"])}</span><p>{e(h["texto"])}</p></li>' for h in reversed(j["hitos"]))
        partes.append(f'<section class="cat"><div class="cat-head"><h2>Diario</h2><a class="cnt lnk" href="/diario">Todos los juegos →</a></div><ol class="diario">{hs}</ol></section>')
    if prox:
        partes.append('<p class="aviso-cd">Todavía no hay trabajo publicado de este juego. Sigue el avance en el '
                      '<a href="https://foro.pcfsite.com/">foro</a>.</p>')
    img = f"/pcf/img/og/{j['id']}.jpg"
    return pagina("/" + j["id"], f'{j["nombre"]} · source.pcfsite.com', j["resumen"], "".join(partes), img, v, (j["id"], j["nombre"]))


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def fecha(iso):
    a, m, d = (int(x) for x in iso.split("-"))
    return f"{d} de {MESES[m - 1]} de {a}"


def diario(datos, v):
    todos = [(h["fecha"], j, h) for j in datos["juegos"] for h in j.get("hitos", [])]
    todos.sort(key=lambda t: t[0], reverse=True)
    hs = "".join(f'<li><span class="f">{fecha(f)}</span><span class="j">{e(j["nombre"])}</span><p>{e(h["texto"])}</p></li>'
                 for f, j, h in todos)
    cuerpo = f'<div class="texto"><h1>Diario</h1><p>Los avances de cada juego, del más reciente al más antiguo.</p></div><ol class="diario">{hs}</ol>'
    return pagina("/diario", "Diario · source.pcfsite.com", "Los avances de la traducción de cada PC Fútbol.", cuerpo, "/pcf/img/og/diario.jpg", v)


def como_funciona(v):
    with open(os.path.join(SITE, "como-funciona.frag"), encoding="utf-8") as f:
        cuerpo = f.read()
    return pagina("/como-funciona", "Cómo funciona · source.pcfsite.com",
                  "Cómo se traducen los PC Fútbol desde su código original a aplicaciones modernas.", cuerpo,
                  "/pcf/img/og/como-funciona.jpg", v)


def condiciones(v):
    with open(os.path.join(SITE, "condiciones.frag"), encoding="utf-8") as f:
        cuerpo = f.read()
    return pagina("/condiciones", "Condiciones de uso · source.pcfsite.com",
                  "Condiciones de uso de source.pcfsite.com: sin garantías, y qué pasa con las partidas guardadas.", cuerpo, None, v)


def main():
    with open(os.path.join(HERE, "data", "juegos.json"), encoding="utf-8") as f:
        datos = json.load(f)
    v = version()
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    shutil.copytree(os.path.join(SITE, "pcf"), os.path.join(DIST, "pcf"))
    shutil.copy(os.path.join(SITE, "favicon.ico"), DIST)
    with open(os.path.join(SITE, "topbar.src.js"), encoding="utf-8") as f:
        tb = f.read().replace("__VERSION__", v)
    with open(os.path.join(DIST, "topbar.js"), "w", encoding="utf-8") as f:
        f.write(tb)

    paginas = {"index.html": portada(datos, v), "diario.html": diario(datos, v), "como-funciona.html": como_funciona(v),
               "condiciones.html": condiciones(v)}
    os.makedirs(os.path.join(DIST, "og"), exist_ok=True)
    for j in datos["juegos"]:
        paginas[j["id"] + ".html"] = ficha(j, v)
        for x in j.get("versiones", []):   # /jugar/<id>/ al compartirlo (nginx da esta página a los rastreadores)
            if x.get("jugar"):
                paginas[f'og/{x["id"]}.html'] = pagina(x["jugar"], f'{x["nombre"]} · source.pcfsite.com', j["resumen"], "",
                                                       f'/pcf/img/og/{x["id"]}.jpg', v)
    for nombre, texto in paginas.items():
        with open(os.path.join(DIST, nombre), "w", encoding="utf-8") as f:
            f.write(texto)
    with open(os.path.join(DIST, "_version.txt"), "w") as f:
        f.write(v + "\n")
    print(f"source.pcfsite.com v{v}: {len(paginas)} páginas en dist/")


if __name__ == "__main__":
    main()
