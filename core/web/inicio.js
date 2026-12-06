// Los PC Fútbol en el navegador (Emscripten): configuración del módulo antes de cargar juego.js.
// El juego pide los datos por trozos a la URL de pcf7Datos (ver platform/src/web.cpp). Con ?log se ve el registro.
(function () {
  const q = new URLSearchParams(location.search);
  const JUEGO = document.documentElement.dataset.juego || "pcf7";   // el juego de esta página (juegos/<id>)
  document.getElementById("carga-texto").textContent = "Cargando " + document.title + "…";
  const conLog = q.has("log");
  const registro = document.getElementById("registro");
  const carga = document.getElementById("carga");
  const aviso = document.getElementById("aviso");
  const lineas = [];
  if (conLog) registro.style.display = "block";
  function log(t) {
    console.log(t);
    if (!conLog) return;
    lineas.push(t);
    if (lineas.length > 200) lineas.shift();
    registro.textContent = lineas.slice(-12).join("\n");
  }
  function fallo(t) {
    aviso.textContent = t;
    aviso.style.display = "block";
    document.querySelector("#carga .barra").style.display = "none";
  }
  if (!window.crossOriginIsolated) fallo("Este navegador no permite ejecutar el juego en esta página (falta el aislamiento entre orígenes).");
  const canvas = document.getElementById("canvas");
  canvas.addEventListener("contextmenu", (e) => e.preventDefault());
  canvas.addEventListener("click", () => canvas.focus());
  // programa del CD que toca (el lanzador navega con ?p=<programa>&a=<argumento>; sin p, el principal)
  // Solo el lanzador pone ?p= (deja una marca en la sesión al navegar): al recargar la página (F5) o al abrir un enlace
  // con ?p= no hay marca y se arranca por el principio, como al encender el juego.
  let encadenado = false;
  try { encadenado = sessionStorage.getItem("pcf7-lanzado") === "1"; sessionStorage.removeItem("pcf7-lanzado"); } catch (e) {}
  if (q.get("p") && !encadenado) {
    q.delete("p"); q.delete("a");
    const s0 = q.toString();
    location.replace(location.pathname + (s0 ? "?" + s0 : ""));
    return;
  }
  const PROG = (q.get("p") || "").replace(/[^a-z0-9]/g, "");
  // versión de la compilación (la pone el despliegue): juego.js y su .wasm se piden con ?v=, así el navegador
  // nunca junta un juego.js guardado de antes con un .wasm nuevo (no casan y el juego se detiene)
  const VER = document.documentElement.dataset.version || "";
  const conVer = (u) => (VER ? u + "?v=" + VER : u);
  window.Module = {
    canvas,
    locateFile: (f, pre) => (f.endsWith(".wasm") ? conVer(pre + f) : pre + f),
    arguments: q.get("a") ? [q.get("a")] : [],
    print: log,
    printErr: log,
    setStatus: (t) => { if (t) log(t); },
    pcf7Encadenado: encadenado,        // viene del lanzador (otro programa acaba de terminar): no es un arranque
    pcf7Datos: document.documentElement.dataset.datos || q.get("datos") || "datos",
    pcf7Traza: q.get("traza") || "",   // diagnóstico: ver platform/src/core.cpp
    pcf7Reloj: q.has("reloj"),         // diagnóstico: reloj virtual (kernel32.cpp)
    pcf7Listo: () => { carga.classList.add("fuera"); canvas.focus(); },
    // el programa termina y el lanzador pide otro: se guardan las partidas y se carga (vuelve al principal con "")
    pcf7Lanzar: (prog, arg) => {
      carga.classList.remove("fuera");
      document.getElementById("carga-texto").textContent = "Cargando…";
      const sigue = () => {
        const u = new URLSearchParams(location.search);
        u.delete("p"); u.delete("a");
        if (prog && prog !== principal) u.set("p", prog);
        if (prog && prog !== principal && arg) u.set("a", arg);
        const s = u.toString();
        try { sessionStorage.setItem("pcf7-lanzado", "1"); } catch (e) {}
        location.replace(location.pathname + (s ? "?" + s : ""));
      };
      window.PCF7Partidas.pendientes().then(sigue, sigue);
    },
    // Páginas HTML del juego (la «Historia» de PC Real Madrid 2000 y PC Atlético de Madrid 2000): el juego las enseña
    // con el control WebBrowser del sistema, y aquí las pinta el propio navegador, en un marco encima de la zona del
    // control (platform/src/webbrowser.cpp). Las páginas están en paginas/ (tools/web_paginas.py). x, y, w, h en
    // píxeles de la pantalla del juego (sw × sh); el marco se escala con el lienzo.
    pcfNavegador: (() => {
      let marco = null, caja = null, reloj = 0;
      // historial propio (Atrás / Adelante del visor): fotos de qué página tiene cada marco. No se usa el del
      // navegador, que es común con la página del juego y podría salirse de ella.
      let pila = [], pos = -1, objetivo = null;
      const coloca = () => {
        if (!marco) return;
        const c = canvas.getBoundingClientRect(), p = marco.parentNode.getBoundingClientRect();
        const ex = c.width / caja.sw, ey = c.height / caja.sh;
        marco.style.left = (c.left - p.left + caja.x * ex) + "px";
        marco.style.top = (c.top - p.top + caja.y * ey) + "px";
        marco.style.transform = "scale(" + ex + "," + ey + ")";
      };
      window.addEventListener("resize", coloca);
      const foto = (v, clave, f) => {   // null si algún marco está a medio cargar
        if (v.document.readyState !== "complete" || v.location.href === "about:blank") return null;
        f[clave] = v.location.href;
        for (let i = 0; i < v.frames.length; i++) if (!foto(v.frames[i], clave + "/" + i, f)) return null;
        return f;
      };
      const ventana = (clave) => clave.split("/").slice(1).reduce((v, i) => v && v.frames[+i], marco.contentWindow);
      const vigila = () => {
        if (!marco) return;
        let f = null;
        try { f = foto(marco.contentWindow, "", {}); } catch (e) {}
        if (!f) return;
        if (objetivo) {   // volviendo a una foto: de fuera adentro, lo que aún no coincide
          const mal = Object.keys(objetivo).sort().filter((k) => f[k] !== objetivo[k]);
          const fuera = mal.filter((k) => !mal.some((o) => o !== k && k.startsWith(o + "/")));
          if (!fuera.length || !fuera.some((k) => ventana(k))) { objetivo = null; return; }
          fuera.forEach((k) => { const v = ventana(k); if (v) v.location.replace(objetivo[k]); });
          return;
        }
        const t = JSON.stringify(f);
        if (pos < 0 || JSON.stringify(pila[pos]) !== t) { pila = pila.slice(0, pos + 1); pila.push(f); pos = pila.length - 1; }
      };
      const ir = (n) => { if (pos + n >= 0 && pos + n < pila.length) { pos += n; objetivo = pila[pos]; vigila(); } };
      return {
        abrir(rel, x, y, w, h, sw, sh) {
          const x0 = Math.max(0, x), y0 = Math.max(0, y), x1 = Math.min(sw, x + w), y1 = Math.min(sh, y + h);
          if (x1 <= x0 || y1 <= y0 || /[^a-z0-9_.\/ -]|\.\./.test(rel)) return 0;
          caja = { x: x0, y: y0, w: x1 - x0, h: y1 - y0, sw, sh };
          const url = new URL("paginas/" + rel.split("/").map(encodeURIComponent).join("/"), location.href).href;
          if (!marco) {
            marco = document.createElement("iframe");
            marco.id = "navegador";
            marco.style.cssText = "position:absolute;border:0;background:#fff;transform-origin:0 0;";
            document.getElementById("pantalla").appendChild(marco);
            pila = []; pos = -1; objetivo = null;
            reloj = setInterval(vigila, 250);
            marco.src = url;
          } else if (!(pos >= 0 && Object.keys(pila[pos]).length === 1 && pila[pos][""] === url)) {
            objetivo = null;
            marco.contentWindow.location.replace(url);   // (el botón Inicio del visor)
          }
          marco.style.width = caja.w + "px";
          marco.style.height = caja.h + "px";
          coloca();
          return 1;
        },
        orden(que) {
          if (!marco) return;
          if (que === "cerrar") { clearInterval(reloj); marco.remove(); marco = null; canvas.focus(); }
          else if (que === "atras") ir(-1);
          else if (que === "adelante") ir(1);
          else if (que === "recargar") { try { marco.contentWindow.location.reload(); } catch (e) {} }
          else if (que === "imprimir") { try { const v = marco.contentWindow; (v.frames.main || v).focus(); (v.frames.main || v).print(); } catch (e) {} }
        },
      };
    })(),
    pcf7Terminado: (codigo) => {
      // 0 o 1 = salir del juego (los apartados del menú van por pcf7Lanzar)
      { carga.classList.remove("fuera"); document.getElementById("carga-texto").textContent = "Has salido de " + document.title + "."; document.querySelector("#carga .barra").style.display = "none"; }
    },
    onAbort: () => fallo("El juego se ha detenido por un error."),
    // partidas (web/partidas.js): web.cpp manda lo que escribe el juego y, al arrancar, espera a pcf7PartidasListas
    pcf7Guardar: (ruta, datos) => window.PCF7Partidas.guardar(ruta, datos).catch((e) => avisoPartida("error", e)),
    pcf7Borrar: (ruta) => window.PCF7Partidas.borrar(ruta).catch((e) => avisoPartida("error", e)),
    pcf7Restaurar: [],
    pcf7PartidasListas: false,
  };
  const TEXTOS = {
    guardando: "Guardando partida…",
    cuenta: "Partida guardada en tu cuenta de pcfsite ✓",
    navegador: "Partida guardada en este navegador. Entra con tu cuenta de pcfsite para guardarla también en el servidor.",
    pendiente: "Partida guardada en este navegador; se subirá a tu cuenta en cuanto haya conexión.",
    error: "¡No se ha podido guardar la partida en este navegador! Descarga una copia desde la ficha del juego.",
  };
  let tAviso = 0;
  function avisoPartida(que, e) {
    if (e) log("partidas: " + e);
    const el = document.getElementById("partida");
    el.textContent = TEXTOS[que] || que;
    el.classList.add("ver");
    clearTimeout(tAviso);
    if (que !== "error") tAviso = setTimeout(() => el.classList.remove("ver"), que === "guardando" ? 15000 : 6000);
  }
  window.PCF7Partidas.estado = avisoPartida;
  // avance de la bajada de partidas de la cuenta: web.cpp sigue esperando mientras avance
  window.PCF7Partidas.alProgreso = (hechos, total) => {
    window.Module.pcf7PartidasAvance = hechos;
    if (total > 3 && hechos < total) document.getElementById("carga-texto").textContent = "Trayendo tus partidas de la cuenta: " + hechos + " de " + total + "…";
    else if (total > 3) document.getElementById("carga-texto").textContent = "Cargando " + document.title + "…";
  };
  // El programa del juego espera a las partidas como mucho 30 s (web.cpp, en los .wasm ya publicados): si hay muchas que
  // traer de la cuenta, no se arranca hasta tenerlas (si son pocas, se arranca ya y llegan a tiempo)
  let partidasListas;
  const esperaPartidas = new Promise((ok) => { partidasListas = ok; });
  window.PCF7Partidas.alListado = (n) => { if (n <= 3) partidasListas(); };
  window.PCF7Partidas.cargar()
    .then((lista) => { window.Module.pcf7Restaurar = lista; if (lista.length) log("partidas: " + lista.length + " ficheros guardados"); })
    .catch((e) => avisoPartida("error", e))
    .finally(() => { window.Module.pcf7PartidasListas = true; partidasListas(); });
  const principal = document.documentElement.dataset.principal || "manager";
  // estadísticas de source (Admin › Source): un aviso al arrancar el programa principal y un latido por minuto
  // mientras se juega (servicio/partidas.py: /partidas/hit y /partidas/beat; sin datos personales, solo juego e id
  // aleatorio de este navegador para no contar dos veces)
  const SID = (() => {
    try {
      let s = localStorage.getItem("pcf-sid");
      if (!s) { s = Math.random().toString(36).slice(2) + Date.now().toString(36); localStorage.setItem("pcf-sid", s); }
      return s;
    } catch (e) { return ""; }
  })();
  const marca = (que) => { try { navigator.sendBeacon("/partidas/" + que, new Blob([JUEGO + " " + SID], { type: "text/plain" })); } catch (e) {} };
  if (!PROG) marca("hit");
  setInterval(() => { if (!document.hidden) marca("beat"); }, 60000);
  // el juego se compila con llamadas de cola de WebAssembly (los jmp entre funciones, ver web/README.md): sin ellas el
  // .wasm no compila y solo saldría «se ha detenido por un error». Les pasa a Chrome 109, el último de Windows 7 y 8.1
  const colas = new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0, 1, 4, 1, 96, 0, 0, 3, 2, 1, 0, 10, 6, 1, 4, 0, 18, 0, 11]);
  if (!window.WebAssembly || !WebAssembly.validate(colas)) {
    document.getElementById("carga-texto").textContent = "No se puede jugar en este navegador";
    fallo("Este navegador es demasiado antiguo para los PC Fútbol: hace falta Chrome o Edge 112, Firefox 121 o Safari 18.2 " +
          "(iPhone o iPad con iOS 18.2), o una versión posterior. En Windows 7 y 8.1, Chrome ya no se actualiza (se queda en la 109).");
    return;
  }
  const js = document.createElement("script");
  js.src = conVer(PROG ? "juego-" + PROG + ".js" : "juego.js");
  esperaPartidas.then(() => document.body.appendChild(js));
  precargar(window.Module.pcf7Datos);
  tactil();

  // Pantallas táctiles (móvil, tableta): los toques ya llegan como ratón (SDL), pero no hay teclado. Una barra con las
  // teclas que no tiene el teclado del móvil (Esc, Intro, flechas, F1-F10…) y un botón ⌨ que abre el del sistema.
  // Todo se manda como eventos de teclado a window, que es donde los escucha SDL: el texto le llega por keypress
  // (charCode) y las teclas por keydown/keyup (code). Con ?tactil se ve también en el ordenador.
  function tactil() {
    const tactilQ = q.has("tactil");
    if (!tactilQ && !(window.matchMedia && matchMedia("(pointer: coarse)").matches)) return;
    document.documentElement.classList.add("tactil");
    const barra = document.getElementById("tactil");
    const texto = document.getElementById("tactil-texto");
    const mas = document.getElementById("tactil-mas");
    const CODIGOS = { Escape: 27, Enter: 13, Backspace: 8, Tab: 9, Delete: 46, Space: 32, ArrowLeft: 37, ArrowUp: 38,
                      ArrowRight: 39, ArrowDown: 40, Home: 36, End: 35, PageUp: 33, PageDown: 34 };
    for (let i = 1; i <= 10; i++) CODIGOS["F" + i] = 111 + i;
    const enviar = (tipo, o) => window.dispatchEvent(new KeyboardEvent(tipo, Object.assign({ bubbles: true, cancelable: true }, o)));
    function tecla(code) {   // una tecla sin texto (Esc, Intro, flechas…)
      const k = CODIGOS[code] || 0, o = { code, key: code === "Space" ? " " : code, keyCode: k, which: k };
      enviar("keydown", o);
      enviar("keyup", o);
    }
    function caracter(c) {   // una letra: como en un teclado, keydown + keypress (el texto) + keyup
      const cp = c.codePointAt(0);
      if (c === "\n") return tecla("Enter");
      const may = c.toUpperCase();
      const code = /^[A-Z]$/.test(may) ? "Key" + may : /^[0-9]$/.test(c) ? "Digit" + c : c === " " ? "Space" : "";
      const k = code ? (code === "Space" ? 32 : may.charCodeAt(0)) : 0;
      enviar("keydown", { code, key: c, keyCode: k, which: k });
      enviar("keypress", { code, key: c, charCode: cp, keyCode: cp, which: cp });
      enviar("keyup", { code, key: c, keyCode: k, which: k });
    }

    barra.addEventListener("pointerdown", (e) => {
      const b = e.target.closest("button");
      // pantalla completa y ocultar van por click (más abajo): la primera solo se permite desde un gesto completo, y al
      // ocultar en pointerdown el clic de ese mismo toque caía en el botón ⌨ que aparece en su sitio y la volvía a abrir
      if (!b || e.target === texto || b.id === "tactil-completa" || b.id === "tactil-ocultar") return;
      e.preventDefault();   // que el botón no se quede el foco (ni cierre el teclado del sistema)
      if (b.dataset.tecla) tecla(b.dataset.tecla);
      else if (b.id === "tactil-f") mas.hidden = !mas.hidden;
    });
    // SDL solo vuelve a medir el lienzo (y a dibujar el juego en 4:3 con bandas) cuando la ventana cambia de tamaño, y
    // con el teclado de iOS o al ocultar la barra la ventana no cambia: se le avisa con un resize en cuanto se recoloca
    let medir = 0;
    const remide = () => {
      cancelAnimationFrame(medir);
      medir = requestAnimationFrame(() => window.dispatchEvent(new Event("resize")));
    };
    // con el teclado del sistema abierto, el juego se encaja en lo que queda visible (en iOS el teclado no achica la
    // página, solo lo visible; en Android lo hace interactive-widget=resizes-content, y esto no estorba)
    const vv = window.visualViewport;
    if (vv) {
      const encaja = () => {
        const s = document.documentElement.style;
        s.setProperty("--vv-alto", Math.round(vv.height) + "px");
        s.setProperty("--vv-arriba", Math.round(vv.offsetTop) + "px");
        remide();
      };
      vv.addEventListener("resize", encaja);
      vv.addEventListener("scroll", encaja);
      encaja();
    }
    // Pantalla completa (y en horizontal, donde se deja). Con el clic y no con pointerdown: en pantallas táctiles el
    // navegador solo la permite desde un gesto «completo». En el iPhone Safari no la tiene para páginas (solo vídeo):
    // se explica cómo abrirlo como app desde la pantalla de inicio, que sí va a toda pantalla. Ya abierto así, sobra.
    const raiz = document.documentElement;
    const pedir = raiz.requestFullscreen || raiz.webkitRequestFullscreen;
    const salir = document.exitFullscreen || document.webkitExitFullscreen;
    const completa = () => document.fullscreenElement || document.webkitFullscreenElement;
    const comoApp = navigator.standalone || (window.matchMedia && matchMedia("(display-mode: standalone), (display-mode: fullscreen)").matches);
    const bCompleta = document.getElementById("tactil-completa"), ios = document.getElementById("tactil-ios");
    if (comoApp) bCompleta.hidden = true;
    const horizontal = () => Promise.resolve(pedir.call(raiz)).then(() => {
      if (screen.orientation && screen.orientation.lock) return screen.orientation.lock("landscape");
    }).catch(() => {});
    bCompleta.addEventListener("click", () => {
      if (completa()) { if (salir) salir.call(document); return; }
      if (!pedir) { ios.hidden = false; return; }
      horizontal();
    });
    // Siempre en horizontal: en vertical el juego se tapa y se pide girar el móvil (en el iPhone no hay forma de
    // bloquear la orientación; en Android solo a pantalla completa o instalado, y el botón hace las dos cosas)
    const girarYa = document.getElementById("girar-ya");
    if (pedir && screen.orientation && screen.orientation.lock) girarYa.hidden = false;
    girarYa.addEventListener("click", horizontal);
    const vertical = window.matchMedia("(orientation: portrait)");
    const alGirar = () => { if (vertical.matches) texto.blur(); else remide(); };
    if (vertical.addEventListener) vertical.addEventListener("change", alGirar);
    document.getElementById("tactil-ios-vale").addEventListener("click", () => { ios.hidden = true; });
    document.getElementById("tactil-ocultar").addEventListener("click", () => {
      document.documentElement.classList.add("tactil-oculta");
      texto.blur();
      remide();
    });
    document.getElementById("tactil-ver").addEventListener("click", () => { document.documentElement.classList.remove("tactil-oculta"); remide(); });

    // El teclado del sistema: un campo invisible encima del botón ⌨ (iOS solo lo abre si el toque cae en el campo).
    // Lo escrito se saca comparando el contenido antes y después: así valen también el autocorrector y las
    // sugerencias de Android, que no mandan teclas sino palabras (keydown con keyCode 229). Siempre lleva un carácter
    // de relleno delante para que el borrado se note aunque no haya nada escrito.
    const RELLENO = " ";
    let antes = RELLENO, componiendo = false;
    const vacia = () => { texto.value = antes = RELLENO; texto.setSelectionRange(1, 1); };
    texto.addEventListener("pointerdown", (e) => {
      if (document.activeElement === texto) { e.preventDefault(); texto.blur(); }   // segundo toque: se cierra
    });
    texto.addEventListener("focus", () => { barra.classList.add("escribiendo"); vacia(); });
    texto.addEventListener("blur", () => { barra.classList.remove("escribiendo"); canvas.focus({ preventScroll: true }); });
    texto.addEventListener("compositionstart", () => { componiendo = true; });
    texto.addEventListener("compositionend", () => { componiendo = false; vacia(); });
    texto.addEventListener("input", () => {
      const ahora = texto.value;
      let i = 0;
      while (i < antes.length && i < ahora.length && antes[i] === ahora[i]) i++;
      for (let n = antes.length - i; n > 0; n--) tecla("Backspace");
      for (const c of ahora.slice(i)) caracter(c);
      antes = ahora;
      if (!componiendo && ahora !== RELLENO) vacia();
    });
    // las teclas del propio campo no llegan al juego tal cual (irían repetidas con lo de input); Intro sí, que no
    // escribe nada en el campo
    for (const t of ["keydown", "keypress", "keyup"]) texto.addEventListener(t, (e) => {
      if (e.isTrusted) e.stopPropagation();
      if (t === "keydown" && e.key === "Enter") { e.preventDefault(); tecla("Enter"); }
    });
  }

  // Precarga: los datos que usa el juego se descargan enteros, en segundo plano, a la caché del navegador
  // («<juego>-datos-<versión del índice>»); el juego (web/libwasmfs_fetch.js) los lee de allí en vez de esperar a la red.
  // La lista y su orden salen de datos/precarga.txt (tools/web_datos.py). Lo ya descargado sirve en las siguientes visitas.
  async function precargar(base) {
    const aviso = document.getElementById("precarga");
    try {
      if (!("caches" in window) || !crypto.subtle) return;
      base = new URL(base.replace(/\/+$/, "") + "/", location.href).href;
      const indice = await (await fetch(base + "indice.txt", { cache: "no-cache" })).text();
      const huella = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-1", new TextEncoder().encode(indice))))
        .slice(0, 6).map((b) => b.toString(16).padStart(2, "0")).join("");
      const nombre = JUEGO + "-datos-" + huella;   // una caché por juego y versión de sus datos
      for (const k of await caches.keys()) if (k.startsWith(JUEGO + "-datos-") && k !== nombre) await caches.delete(k);
      const cache = await caches.open(nombre);
      const lista = (await (await fetch(base + "precarga.txt", { cache: "no-cache" })).text())
        .split("\n").filter(Boolean).map((l) => { const [r, n] = l.split("\t"); return { url: base + r, n: +n || 0 }; });
      const total = lista.reduce((a, f) => a + f.n, 0);
      let hecho = 0, i = 0, mostrado = false;
      const ya = new Set((await cache.keys()).map((r) => r.url));
      for (const f of lista) if (ya.has(f.url)) hecho += f.n;
      if (hecho >= total) return;
      if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
      const pinta = () => {
        if (!aviso) return;
        if (!mostrado) { aviso.style.display = "block"; mostrado = true; }
        aviso.textContent = "Descargando datos del juego: " + Math.floor(100 * hecho / total) + " %";
      };
      pinta();
      const trabajador = async () => {
        while (i < lista.length) {
          const f = lista[i++];
          if (ya.has(f.url)) continue;
          for (let intento = 0; intento < 3; intento++) {
            try {
              const r = await fetch(f.url);
              if (!r.ok) throw new Error(r.status);
              await cache.put(f.url, r);
              break;
            } catch (e) {
              if (e && e.name === "QuotaExceededError") throw e;   // sin sitio: se deja como está
              await new Promise((ok) => setTimeout(ok, 2000 * (intento + 1)));
            }
          }
          hecho += f.n;
          pinta();
        }
      };
      await Promise.all([trabajador(), trabajador(), trabajador()]);
      if (aviso) { aviso.textContent = "Datos descargados: el juego ya no tendrá esperas."; setTimeout(() => aviso.classList.add("fuera"), 4000); }
    } catch (e) {
      log("precarga: " + e);
      if (aviso) aviso.style.display = "none";
    }
  }
})();
