/* Conmutador de idioma para la documentación bilingüe (contenedores .lang-en / .lang-es).
   Prioridad: ?lang= en la URL, preferencia fijada desde los widgets (lang_pref.js), última elección en la página, inglés. */
(function () {
  function current() {
    var m = window.location.search.match(/[?&]lang=(es|en)/);
    if (m) { return m[1]; }
    var pref = window.ORANGE_GUALBE_GREEN_LANG;   /* escrito por los widgets en _static/lang_pref.js */
    if (pref === "es" || pref === "en") { return pref; }
    try { var s = window.localStorage.getItem("orange_gualbe_green_lang"); if (s === "es" || s === "en") { return s; } } catch (e) {}
    return "en";
  }
  function apply(lang) {
    document.querySelectorAll(".lang-en, .lang-es").forEach(function (el) {
      var mine = el.classList.contains("lang-" + lang);
      el.classList.toggle("lang-hidden", !mine);
    });
    document.querySelectorAll(".lang-switch button").forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-lang") === lang);
    });
    try { window.localStorage.setItem("orange_gualbe_green_lang", lang); } catch (e) {}
  }
  document.addEventListener("DOMContentLoaded", function () {
    var lang = current();
    var body = document.querySelector(".body") || document.body;
    var sw = document.createElement("div");
    sw.className = "lang-switch";
    [["en", "English"], ["es", "Español"]].forEach(function (p) {
      var b = document.createElement("button");
      b.textContent = p[1]; b.setAttribute("data-lang", p[0]);
      b.addEventListener("click", function () { apply(p[0]); });
      sw.appendChild(b);
    });
    body.insertBefore(sw, body.firstChild);
    apply(lang);
  });
})();
