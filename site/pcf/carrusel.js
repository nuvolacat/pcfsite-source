/* source.pcfsite.com — el carrusel de la cabecera de la portada (diseño Coleccionista, build.py → portada_col):
   pasa solo cada 6 s mientras se ve (no con «reducir movimiento», ni con el ratón o el foco encima, ni con la pestaña
   oculta o al bajar por la página); solo se pintan la imagen actual y la que se va;
   flechas, un botón por juego y las flechas del teclado dentro del carrusel. */
(function () {
  "use strict";
  var raiz = document.querySelector("[data-carrusel]");
  if (!raiz) return;
  var fotos = raiz.querySelectorAll(".sl-img"), textos = raiz.querySelectorAll(".sl-txt"), puntos = raiz.querySelectorAll(".sl-punto");
  var cuenta = raiz.querySelector(".sl-cuenta"), n = textos.length, i = 0, quieto = false;
  if (n < 2) return;
  if (fotos[1]) fotos[1].loading = "eager";   // la siguiente, ya cargada (las ocultas no se descargan solas)
  function ir(k) {
    var antes = i;
    i = (k + n) % n;
    for (var a = 0; a < n; a++) {
      var on = a === i;
      if (fotos[a]) { fotos[a].classList.toggle("on", on); fotos[a].classList.toggle("sale", !on && a === antes); if (on) fotos[a].loading = "eager"; }
      textos[a].classList.toggle("on", on); textos[a].hidden = !on;
      if (puntos[a]) puntos[a].setAttribute("aria-selected", on ? "true" : "false");
    }
    if (fotos[(i + 1) % n]) fotos[(i + 1) % n].loading = "eager";   // la siguiente, ya cargada
    if (cuenta) cuenta.textContent = (i + 1) + " / " + n;
  }
  Array.prototype.forEach.call(puntos, function (p, k) { p.addEventListener("click", function () { ir(k); }); });
  Array.prototype.forEach.call(raiz.querySelectorAll(".sl-flecha"), function (b) {
    b.addEventListener("click", function () { ir(i + (+b.getAttribute("data-paso"))); });
  });
  raiz.addEventListener("keydown", function (ev) {
    if (ev.key === "ArrowLeft") { ir(i - 1); ev.preventDefault(); }
    else if (ev.key === "ArrowRight") { ir(i + 1); ev.preventDefault(); }
  });
  raiz.addEventListener("mouseenter", function () { quieto = true; });
  raiz.addEventListener("mouseleave", function () { quieto = false; });
  raiz.addEventListener("focusin", function () { quieto = true; });
  raiz.addEventListener("focusout", function () { quieto = false; });
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  // solo mientras se ve: al bajar por la página se queda quieto (y el navegador no repinta nada ahí arriba)
  var visible = true;
  if ("IntersectionObserver" in window)
    new IntersectionObserver(function (es) { visible = es[0].isIntersecting; }, { threshold: 0.25 }).observe(raiz);
  setInterval(function () { if (visible && !quieto && !document.hidden && raiz.offsetParent !== null) ir(i + 1); }, 6000);
})();
