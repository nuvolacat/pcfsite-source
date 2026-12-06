/* source.pcfsite.com — lo que el Admin cambia sin republicar la web (/estado.json, servicio/partidas.py):
   el aviso de la portada y, en las tarjetas de juegos, el nombre visible, las etiquetas «Nuevo» y «Arreglado»,
   el orden y los ocultos. Sin respuesta, la página se queda como está (lo generó build.py). */
(function () {
  "use strict";
  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function aviso(a) {
    if (!a || !a.texto) return;
    var main = document.getElementById("contenido");
    if (!main) return;
    var box = document.createElement("div");
    box.className = "aviso-site blueprint";
    box.setAttribute("role", "status");
    box.innerHTML = '<i class="corner tl"></i><i class="corner tr"></i><i class="corner bl"></i><i class="corner br"></i>'
      + (a.enlace ? '<a href="' + esc(a.enlace) + '">' + esc(a.texto) + "</a>" : esc(a.texto));
    main.insertBefore(box, main.firstChild);
  }
  // cada apartado de la portada (PC Basket, España, Selección Española, Internacional, Clubes): sus tarjetas, ordenadas y contadas por separado
  function catalogo(c) {
    if (!c) return;
    Array.prototype.forEach.call(document.querySelectorAll(".cat-juegos"), function (sec) { apartado(sec, c); });
  }
  function apartado(sec, c) {
    var grid = sec.querySelector(".grid");
    if (!grid) return;
    var cards = Array.prototype.slice.call(grid.querySelectorAll(".card-g[href]"));
    var visibles = 0;
    cards.forEach(function (card, i) {
      var id = card.getAttribute("href").replace(/^\//, "");
      var v = c[id];
      card.dataset.orden = (v && v.orden) ? v.orden : 999;
      card.dataset.pos = i;
      if (!v) { visibles++; return; }
      if (v.oculto) { card.hidden = true; return; }
      visibles++;
      if (v.nombre) { var n = card.querySelector(".name"); if (n) n.textContent = v.nombre; }
      var tags = card.querySelector(".tags");
      if (tags) {
        if (v.nuevo) tags.insertAdjacentHTML("afterbegin", '<span class="tag tag-new">Nuevo</span>');
        if (v.arreglado) tags.insertAdjacentHTML("beforeend", '<span class="tag tag-fix">Arreglado</span>');
      }
    });
    cards.sort(function (a, b) { return (+a.dataset.orden - +b.dataset.orden) || (+a.dataset.pos - +b.dataset.pos); })
      .forEach(function (card) { grid.appendChild(card); });
    var cnt = sec.querySelector(".cat-head .cnt");
    if (cnt && visibles !== cards.length) cnt.textContent = visibles + " en el proyecto";
    if (!visibles) sec.hidden = true;
  }
  // las cifras vivas de la portada (data-vivo="jugando": jugadores en línea ahora), al día cada medio minuto
  function vivas(e) {
    Array.prototype.forEach.call(document.querySelectorAll("[data-vivo]"), function (n) {
      var v = e[n.getAttribute("data-vivo")];
      if (typeof v === "number") n.textContent = v;
    });
    // el contador de cada tarjeta: los de todas las versiones del juego (data-ids)
    var por = e.jugando_por || {};
    Array.prototype.forEach.call(document.querySelectorAll(".card-g[data-ids] .enlinea"), function (n) {
      var t = 0;
      n.closest(".card-g").getAttribute("data-ids").split(" ").forEach(function (id) { t += +por[id] || 0; });
      n.querySelector("b").textContent = t;
      n.classList.toggle("hay", t > 0);
    });
  }
  function pide() { return fetch("/estado.json", { credentials: "same-origin" }).then(function (r) { return r.ok ? r.json() : null; }); }
  pide().then(function (e) { if (e) { aviso(e.aviso); catalogo(e.catalogo); vivas(e); } }).catch(function () {});
  if (document.querySelector("[data-vivo], .enlinea"))
    setInterval(function () { if (!document.hidden) pide().then(function (e) { if (e) vivas(e); }).catch(function () {}); }, 30000);
})();
