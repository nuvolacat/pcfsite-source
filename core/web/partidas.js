// PCF7 en el navegador: partidas guardadas, en tres capas.
//  1. Navegador: cada fichero que escribe el juego (lo manda platform/src/web.cpp) se guarda en IndexedDB.
//  2. Cuenta de pcfsite.com: si hay sesión, también en el servidor (/partidas/pcf7/, servicio/partidas.py de
//     pcfsite-source), comprimido. Al arrancar se juntan las dos copias: gana la más nueva de cada fichero.
//  3. Copia manual: exportar() / importar() (botones de la ficha del juego en source.pcfsite.com). importar() admite
//     también la partida de juegos.pcfsite.com (<juego>.pcfsave), que convierte el servidor, y la carpeta de partidas de
//     un juego instalado comprimida en .zip (desdeZip, sin pasar por el servidor).
// Antes de sustituir o borrar una copia local, la anterior va a «respaldo» (las 5 últimas de cada fichero).
(function () {
  "use strict";
  // el juego: el de la página (<html data-juego>) o el que diga quien carga este script (data-juego en <script>)
  const yo = document.currentScript;
  const JUEGO = (yo && yo.dataset.juego) || document.documentElement.dataset.juego || "pcf7";
  const API = "/partidas/" + JUEGO + "/";
  // ficheros de partida (PCF7 y 2001: save\…; Extensión del 2000: saveext\…; PCF 5 y 6: TACTICS\MANAGER.000,
  // PROMANAG.000, MANAG022.000, PROMA003.000…; PCF4: TACTICS\LIGA.N, PROLIGA.N; EuroTour Cycling: savegame\…;
  // PC Atletismo 2000: sav\…)
  const ES_PARTIDA = /\/sav(e(ext|game)?)?\/|\/tactics\/(manager|promanag|manag\d+|proma\d+|liga|proliga)\.\d/i;
  const BD = JUEGO + "-partidas";
  let bd = null, cola = [], subiendo = false, sesion = null;   // sesion: null = no se sabe, true / false
  const P = (window.PCF7Partidas = { estado: () => {} });

  function abrir() {
    if (bd) return bd;
    bd = new Promise((ok, mal) => {
      const r = indexedDB.open(BD, 1);
      r.onupgradeneeded = () => {
        r.result.createObjectStore("ficheros", { keyPath: "ruta" });
        r.result.createObjectStore("respaldo", { keyPath: "clave" });
      };
      r.onsuccess = () => ok(r.result);
      r.onerror = () => mal(r.error);
    });
    return bd;
  }
  async function tx(almacen, modo, fn) {
    const db = await abrir();
    return new Promise((ok, mal) => {
      const t = db.transaction(almacen, modo);
      let res;
      Promise.resolve(fn(t.objectStore(almacen), t)).then((v) => (res = v));
      t.oncomplete = () => ok(res);
      t.onerror = () => mal(t.error);
      t.onabort = () => mal(t.error);
    });
  }
  const pide = (req) => new Promise((ok, mal) => { req.onsuccess = () => ok(req.result); req.onerror = () => mal(req.error); });
  const todas = () => tx("ficheros", "readonly", (s) => pide(s.getAll()));
  const una = (ruta) => tx("ficheros", "readonly", (s) => pide(s.get(ruta)));

  // escribe un fichero (o su borrado: datos = null); la versión anterior, si tenía datos, pasa a «respaldo»
  async function pon(reg) {
    const db = await abrir();
    await new Promise((ok, mal) => {
      const t = db.transaction(["ficheros", "respaldo"], "readwrite");
      const f = t.objectStore("ficheros"), r = t.objectStore("respaldo");
      const g = f.get(reg.ruta);
      g.onsuccess = () => {
        const ant = g.result;
        if (ant && ant.datos && ant.fecha !== reg.fecha) {
          r.put({ clave: ant.ruta + "@" + ant.fecha, ruta: ant.ruta, fecha: ant.fecha, datos: ant.datos });
          const c = r.getAllKeys(IDBKeyRange.bound(ant.ruta + "@", ant.ruta + "@￿"));
          c.onsuccess = () => {
            const viejas = c.result.sort((a, b) => +a.split("@").pop() - +b.split("@").pop()).slice(0, -5);
            for (const k of viejas) r.delete(k);
          };
        }
        f.put(reg);
      };
      t.oncomplete = ok;
      t.onerror = () => mal(t.error);
    });
  }

  async function comprime(datos) {
    if (!window.CompressionStream) return datos;
    return new Uint8Array(await new Response(new Blob([datos]).stream().pipeThrough(new CompressionStream("gzip"))).arrayBuffer());
  }
  async function descomprime(datos) {
    if (datos[0] !== 0x1f || datos[1] !== 0x8b) return datos;
    return new Uint8Array(await new Response(new Blob([datos]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
  }
  async function conTiempo(promesa, ms) {
    let t;
    try { return await Promise.race([promesa, new Promise((_, mal) => (t = setTimeout(() => mal(new Error("tiempo")), ms)))]); }
    finally { clearTimeout(t); }
  }

  // Al arrancar: junta navegador y cuenta. Devuelve los ficheros que hay que poner en el disco del juego.
  P.cargar = async function () {
    const local = new Map((await todas()).map((r) => [r.ruta, r]));
    try {
      const r = await conTiempo(fetch(API, { cache: "no-store" }), 8000);
      sesion = r.status === 401 || r.status === 404 ? false : r.ok ? true : null;   // 404: sin servicio de cuentas (pruebas)
      if (r.ok) {
        const servidor = (await r.json()).ficheros;
        const enServidor = new Set();
        const traer = [];   // los de la cuenta más nuevos que los del navegador (otro ordenador)
        for (const s of servidor) {
          enServidor.add(s.ruta);
          const l = local.get(s.ruta);
          if (!l || s.fecha > l.fecha) traer.push(s);
          else if (l.fecha > s.fecha && !l.subido) cola.push(l.ruta);
          else if (l.fecha === s.fecha && !l.subido) { l.subido = true; await pon(l); }
        }
        // De cuatro en cuatro y avisando del avance: el juego espera a que acaben antes de arrancar (web.cpp), y una
        // carrera larga del 7 Plus son ~30 ficheros y 20 MB (foro t/706: de uno en uno, desde Argentina no llegaba).
        // Un fichero que no se puede traer se deja como esté en el navegador (sin cortar los demás).
        try { if (P.alListado) P.alListado(traer.length); } catch (e) {}
        let hechos = 0;
        const avisa = () => { try { if (P.alProgreso) P.alProgreso(hechos, traer.length); } catch (e) {} };
        avisa();
        const uno = async (s) => {
          try {
            const reg = { ruta: s.ruta, fecha: s.fecha, datos: null, subido: true };
            if (!s.borrado) {
              const f = await conTiempo(fetch(API + "f/" + encodeURI(s.ruta), { cache: "no-store" }), 60000);
              if (!f.ok) return;
              reg.datos = await descomprime(new Uint8Array(await f.arrayBuffer()));
            }
            await pon(reg);
            local.set(s.ruta, reg);
          } catch (e) { /* se queda la del navegador; se vuelve a intentar al abrir otra vez */ }
          finally { hechos++; avisa(); }
        };
        const pendientes = traer.slice();
        await Promise.all([0, 1, 2, 3].map(async () => { while (pendientes.length) await uno(pendientes.shift()); }));
        for (const l of local.values()) if (!enServidor.has(l.ruta) && l.datos) { l.subido = false; cola.push(l.ruta); }
      }
    } catch (e) {
      sesion = null;   // sin servidor: se juega con lo del navegador y se sube más tarde
      for (const l of local.values()) if (!l.subido) cola.push(l.ruta);
    }
    if (sesion !== false) setTimeout(sube, 3000);
    return [...local.values()].filter((r) => r.datos).map((r) => ({ ruta: r.ruta, datos: r.datos }));
  };

  // escrituras en curso (el lanzador espera a que acaben antes de cambiar de programa)
  const enCurso = new Set();
  const sigue = (pr) => { enCurso.add(pr); pr.finally(() => enCurso.delete(pr)); return pr; };
  P.pendientes = () => { for (const ruta of [...borrados.keys()]) ejecutaBorrado(ruta); return Promise.allSettled([...enCurso]); };

  // Para grabar, el juego borra antes la partida entera y la vuelve a escribir. Si el borrado se aplicase en el acto y el
  // navegador se cerrase a medio grabar (Safari del iPad mata la pestaña cuando se queda sin memoria), en la cuenta
  // quedaría la partida sin alguno de sus ficheros y ya no cargaría (foro #573). Por eso el borrado de una partida
  // espera: si el fichero vuelve, no se borra; si la pestaña muere, sigue la partida anterior entera.
  const ESPERA_BORRADO = 20000;
  const borrados = new Map();   // ruta → temporizador
  function ejecutaBorrado(ruta) {
    clearTimeout(borrados.get(ruta));
    borrados.delete(ruta);
    sigue(borrar(ruta));
  }

  // El juego ha escrito (o borrado) un fichero
  P.guardar = (ruta, datos) => {
    clearTimeout(borrados.get(ruta));
    borrados.delete(ruta);
    return sigue(guardar(ruta, datos));
  };
  P.borrar = (ruta) => {
    if (!ES_PARTIDA.test(ruta)) return sigue(borrar(ruta));
    clearTimeout(borrados.get(ruta));
    borrados.set(ruta, setTimeout(() => ejecutaBorrado(ruta), ESPERA_BORRADO));
    return Promise.resolve();
  };
  async function guardar(ruta, datos) {
    await pon({ ruta, fecha: Date.now(), datos, subido: false });
    if (ES_PARTIDA.test(ruta)) P.estado(sesion === false ? "navegador" : "guardando");
    encola(ruta);
  }
  async function borrar(ruta) {
    const fecha = Date.now();
    for (const r of await todas()) {
      // sin cambiar lo que se haya escrito mientras se leía todo: el borrado no puede pisar un fichero más nuevo
      if ((r.ruta === ruta || r.ruta.startsWith(ruta + "/")) && r.datos && (await una(r.ruta))?.fecha < fecha) {
        await pon({ ruta: r.ruta, fecha, datos: null, subido: false });
        encola(r.ruta);
      }
    }
  }


  function encola(ruta) {
    if (!cola.includes(ruta)) cola.push(ruta);
    if (sesion !== false) sube();
  }
  async function sube() {
    if (subiendo) return;
    subiendo = true;
    let fallos = 0, guardoPartida = false;
    try {
      while (cola.length) {
        const ruta = cola[0];
        const reg = await una(ruta);
        if (!reg || reg.subido) { cola.shift(); continue; }
        let r;
        try {
          const url = API + "f/" + encodeURI(ruta) + "?fecha=" + reg.fecha;
          r = reg.datos ? await conTiempo(fetch(url, { method: "PUT", body: await comprime(reg.datos) }), 60000)
                        : await conTiempo(fetch(url, { method: "DELETE" }), 30000);
        } catch (e) { r = null; }
        if (r && (r.status === 401 || r.status === 404)) { sesion = false; if (guardoPartida || ES_PARTIDA.test(ruta)) P.estado("navegador"); return; }
        if (r && (r.ok || r.status === 409)) {
          // 409: en la cuenta hay una más nueva (de otro ordenador); la de aquí queda en el navegador y en su respaldo
          sesion = true;
          const ahora = await una(ruta);
          if (ahora && ahora.fecha === reg.fecha) { ahora.subido = true; await pon(ahora); }
          if (ES_PARTIDA.test(ruta)) guardoPartida = true;
          cola.shift();
          fallos = 0;
          continue;
        }
        // red o servidor: se reintenta (cada vez más despacio); mientras, la partida está a salvo en el navegador
        if (++fallos === 2 && ES_PARTIDA.test(ruta)) P.estado("pendiente");
        await new Promise((ok) => setTimeout(ok, Math.min(60000, 2000 * 2 ** fallos)));
      }
      if (guardoPartida) P.estado("cuenta");
    } finally {
      subiendo = false;
    }
  }

  // ---- copia manual (fichero .json con los ficheros comprimidos en base64)
  const b64 = (u8) => { let s = ""; for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(s); };
  const deB64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
  P.exportar = async function () {
    const ficheros = [];
    for (const r of await todas()) if (r.datos) ficheros.push({ ruta: r.ruta, fecha: r.fecha, gz: b64(await comprime(r.datos)) });
    return { n: ficheros.length, blob: new Blob([JSON.stringify({ formato: JUEGO + "-partidas", version: 1, fecha: new Date().toISOString(), ficheros })], { type: "application/json" }) };
  };
  P.importar = async function (fichero) {
    const cab = new Uint8Array(await fichero.slice(0, 4).arrayBuffer());
    const d = cab[0] === 0x7b ? JSON.parse(await fichero.text())
      : cab[0] === 0x50 && cab[1] === 0x4b && cab[2] === 3 && cab[3] === 4 ? await desdeZip(fichero)
      : await convierte(fichero);
    if (d.formato !== JUEGO + "-partidas" || !Array.isArray(d.ficheros)) throw new Error("no es una copia de partidas de este juego");
    const ahora = Date.now();
    // con las mayúsculas de lo que ya hay: el juego no las distingue, pero aquí «SAVE/x» y «save/x» serían dos ficheros
    // (y dos carpetas en el disco del juego, de las que solo se vería una)
    const canon = new Map();
    for (const r of await todas()) {
      const p = r.ruta.split("/");
      for (let i = 1; i <= p.length; i++) { const k = p.slice(0, i).join("/"); if (!canon.has(k.toLowerCase())) canon.set(k.toLowerCase(), k); }
    }
    const ajusta = (ruta) => ruta.split("/").reduce((pre, c) => {
      const k = pre ? pre + "/" + c : c;
      if (!canon.has(k.toLowerCase())) canon.set(k.toLowerCase(), k);
      return canon.get(k.toLowerCase());
    }, "");
    let n = 0;
    for (const f of d.ficheros) {
      if (typeof f.ruta !== "string" || f.ruta.includes("..")) continue;
      const datos = f.datos || await descomprime(deB64(f.gz));
      await pon({ ruta: ajusta(f.ruta), fecha: ahora, datos, subido: false });   // lo importado gana
      n++;
    }
    return n;
  };
  // ---- la carpeta de partidas de un juego instalado (Windows, la app…), comprimida en .zip (foro t/461)
  // Vale el .zip de la carpeta del juego, el de SAVE (o SAVEEXT, TACTICS…) o el de una sola ranura (022-0): cada fichero se
  // coloca donde lo busca el juego. Lo que no es una partida se ignora. Se lee aquí mismo, sin pasar por el servidor.
  const CARPETA = { igor: "IGOR", runaway: "RUNAWAY", hollywoodmonsters: "MONSTERS", eurotour: "EUROTOUR", pcatletismo2000: "PCA2000", pcatletismo2000ext: "PCA2000", justicieros: "JUSTIC", pcf2000: "PCF2000", pcf2001: "PCF2001", pcf2001act: "PCF2001", pcf2001fran: "PCF2001", pcf4: "FUTBOL4", pccalcio4: "CALCIO4", pccalcio5: "CALCIO5", pccalcio6: "CALCIO6", pcarg5: "APERTURA97", pcpremier5: "PCPREMIER", premiermanager97: "PM97", premiermanager98: "PM98", premiermanager99: "PM99", pcpremier6: "PREMIER6", pcfrance: "PCFRANCE", pcriver: "PCRIVER", pcf4arg: "FUTBOL4A", pccalcio4it: "CALCIO4", pccalcio5it: "CALCIO5", pccalcio6it: "CALCIO6", pccalcio6plusit: "CALCIO6", pccalcio7it: "CALCIO7", pccalcio7plusit: "CALCIO7", pccalcio2000it: "PCC2000", pccalcio2000plusit: "PCC2000", pccalcio2000eurit: "PCSE2000", pccalcio2001it: "PCC2001", elf: "ELF", elf2000: "ELF2000", pcbasket45: "BASKET4", pcbasket6: "PCB6", pcbasket65: "PCB6", pcsel96: "PCSEL96", pcsel98: "PCSEL98", pcsel98act: "PCSEL98", pcbarca: "PCFCB", pcbarcacat: "PCFCB", pcbarca99: "PCBAR", pcrm: "PCRM99", pcrmbasket99: "PCRMB99", pcrm2000: "PCRM2000", pcatm2000: "PCATMA", pcbarcabasket99: "PCBB99", pcbarcabasket99cat: "PCBB99", pcbarca99cat: "PCBAR", pcsel2000: "PCSE2000", pcf5: "FUTBOL5",
    pcf5arg: "APERTURA97", pcf5oro: "FUTBOL5", pcf6: "FUTBOL6", pcf6arg: "APERTURA98", pcf6oro: "FUTBOL6", pcf7: "FUTBOL7",
    pcf7plus: "FUTBOL7" };
  const SAVE = JUEGO === "pcf2000" ? "saveext" : "save";   // la Extensión del 2000 guarda en SAVEEXT
  function rutaDeZip(nombre, carpeta) {
    const p = nombre.replace(/\\/g, "/").split("/").filter((c) => c && c !== "." && c !== "..");
    if (!p.length) return null;
    const l = p.map((c) => c.toLowerCase());
    let rel = null, i;
    if ((i = l.findIndex((c) => c === "save" || c === "saveext" || c === "tactics")) >= 0) rel = p.slice(i);
    else if ((i = l.findIndex((c) => c === "manager" || c === "promanag")) >= 0) rel = [SAVE].concat(p.slice(i));
    else if (/^(manager|promanag|manag\d+|proma\d+|liga|proliga)\.\d+$/i.test(p[p.length - 1])) rel = ["TACTICS", p[p.length - 1]];
    else if ((i = l.map((c) => /^e?\d{3}-\d+$/.test(c)).lastIndexOf(true)) >= 0) rel = [SAVE, "manager"].concat(p.slice(i));   // una ranura suelta (la más interior: 022-0/022-0/main.dat)
    if (!rel) return null;
    const ruta = "game/" + carpeta + "/" + rel.join("/");
    return ES_PARTIDA.test(ruta) ? ruta : null;
  }
  async function desdeZip(fichero) {
    const b = new Uint8Array(await fichero.arrayBuffer()), v = new DataView(b.buffer);
    let fin = -1;
    for (let o = b.length - 22; o >= Math.max(0, b.length - 65557); o--) if (v.getUint32(o, true) === 0x06054b50) { fin = o; break; }
    if (fin < 0) throw new Error("el .zip está dañado o incompleto");
    const total = v.getUint16(fin + 10, true);
    let o = v.getUint32(fin + 16, true);
    // la carpeta del juego: la de las partidas que ya hay (si hay) o la de su instalación
    const ya = (await todas()).find((r) => /^game\/[^/]+\//.test(r.ruta));
    const carpeta = ya ? ya.ruta.split("/")[1] : CARPETA[JUEGO] || "FUTBOL7";
    const ficheros = [];
    for (let k = 0; k < total; k++) {
      if (v.getUint32(o, true) !== 0x02014b50) throw new Error("el .zip está dañado");
      const flags = v.getUint16(o + 8, true), metodo = v.getUint16(o + 10, true), tam = v.getUint32(o + 20, true);
      const ln = v.getUint16(o + 28, true), le = v.getUint16(o + 30, true), lc = v.getUint16(o + 32, true), loc = v.getUint32(o + 42, true);
      const nombre = new TextDecoder(flags & 0x800 ? "utf-8" : "latin1").decode(b.subarray(o + 46, o + 46 + ln));
      o += 46 + ln + le + lc;
      if (nombre.endsWith("/") || flags & 1) continue;   // carpetas y cifrados, fuera
      const ruta = rutaDeZip(nombre, carpeta);
      if (!ruta) continue;
      const ini = loc + 30 + v.getUint16(loc + 26, true) + v.getUint16(loc + 28, true);
      const crudo = b.subarray(ini, ini + tam);
      let datos;
      if (metodo === 0) datos = crudo.slice();
      else if (metodo === 8) datos = new Uint8Array(await new Response(new Blob([crudo]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).arrayBuffer());
      else throw new Error("el .zip usa un tipo de compresión que el navegador no sabe abrir: vuelve a comprimirlo con el normal (Deflate)");
      ficheros.push({ ruta, datos });
    }
    if (!ficheros.length) throw new Error("en el .zip no hay partidas de este juego (busca la carpeta SAVE o la de la ranura, p. ej. 022-0)");
    return { formato: JUEGO + "-partidas", ficheros };
  }
  // la partida de juegos.pcfsite.com («Mis partidas» → <clave>.pcfsave: lo que el juego escribió en el disco del Windows 98
  // o el MS-DOS emulado) la convierte el servidor (servicio/pcfsave.py), que es quien puede leer el disco original
  async function convierte(fichero) {
    let r;
    // el nombre dice de qué juego de juegos.pcfsite.com es (v86_pcf7.pcfsave…): con él, el servidor avisa si es de otra ficha
    const cab = { "Content-Type": "application/octet-stream", "X-Pcfsave-Nombre": encodeURIComponent(fichero.name || "") };
    try { r = await fetch(API + "convertir", { method: "POST", body: fichero, headers: cab }); }
    catch (e) { throw new Error("no se ha podido enviar la partida al servidor para convertirla"); }
    if (r.status === 401) throw new Error("para cargar una partida de juegos.pcfsite.com tienes que entrar con tu cuenta de pcfsite");
    if (r.status === 413) throw new Error("el fichero es demasiado grande");
    if (!r.ok) {
      let m = "";
      try { m = (await r.json()).error; } catch (e) {}
      throw new Error(m || "el servidor no ha podido convertir la partida (" + r.status + ")");
    }
    return r.json();
  }
  P.hay = async () => (await todas()).some((r) => r.datos && ES_PARTIDA.test(r.ruta));
})();
