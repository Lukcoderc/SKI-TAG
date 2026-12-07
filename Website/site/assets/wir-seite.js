/* SkiTag · Das sind wir (Feedback 106/109/152), nur auf wir.html.
   Klick auf die Adresse kopiert sie in die Zwischenablage, die Zeile darunter sagt kurz „Adresse kopiert“.
   Kopiert wird zuerst über eine versteckte Textfläche (braucht keine Erlaubnis), sonst über die Zwischenablage
   des Browsers. Klappt beides nicht, wird die Adresse markiert und die Zeile sagt, wie man sie kopiert.
   Die Auswahl bei „E-Mail schreiben“ schließt sich bei Klick daneben, mit Escape und nach einer Wahl. */
(function () {
  "use strict";
  var mail = document.querySelector(".wk__mail");
  var tipp = document.querySelector(".wk__tipp");
  var tippText = tipp && tipp.querySelector(".wk__tipp-text");

  var perTextflaeche = function (text) {
    var t = document.createElement("textarea");
    t.value = text; t.setAttribute("readonly", "");
    t.style.cssText = "position:fixed;top:0;left:0;width:1px;height:1px;opacity:0;pointer-events:none";
    document.body.appendChild(t);
    t.select(); t.setSelectionRange(0, text.length);
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(t);
    return ok;
  };

  if (mail && tipp) {
    // 2026-12-06 (Handy): ohne Maus heißt es „Tipp“ statt „Klick“
    if (window.matchMedia && !window.matchMedia("(hover: hover) and (pointer: fine)").matches) tippText.textContent = "Tipp auf die Adresse, dann ist sie kopiert.";
    var grund = tippText.textContent, zurueck = 0;
    var zeige = function (text, klasse) {
      tippText.textContent = text;
      tipp.classList.toggle("ist-kopiert", klasse === "ok");
      clearTimeout(zurueck);
      zurueck = setTimeout(function () { tippText.textContent = grund; tipp.classList.remove("ist-kopiert"); }, 2600);
    };
    var markieren = function () {
      var r = document.createRange(); r.selectNodeContents(mail);
      var s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
      zeige("Adresse markiert, mit Strg+C kopieren");
    };
    mail.setAttribute("title", "Adresse kopieren");
    mail.addEventListener("click", function (e) {
      e.preventDefault();
      var text = mail.getAttribute("data-mail");
      if (perTextflaeche(text)) { zeige("Adresse kopiert", "ok"); return; }
      if (navigator.clipboard && window.isSecureContext) {
        var fertig = false;
        navigator.clipboard.writeText(text).then(function () { fertig = true; zeige("Adresse kopiert", "ok"); }, function () { fertig = true; markieren(); });
        setTimeout(function () { if (!fertig) markieren(); }, 1200);
      } else {
        markieren();
      }
    });
  }

  /* Runde 167: mehrere Auswahlen (allgemein und je Anliegen). Es ist immer nur eine offen; Klick daneben, Escape oder
     eine Wahl schließt sie. */
  var wahlen = Array.prototype.slice.call(document.querySelectorAll(".wk__schreiben"));
  wahlen.forEach(function (wahl) {
    wahl.addEventListener("toggle", function () { if (wahl.open) wahlen.forEach(function (w) { if (w !== wahl) w.open = false; }); });
    wahl.querySelectorAll(".wk__wahl a").forEach(function (a) { a.addEventListener("click", function () { wahl.open = false; }); });
  });
  document.addEventListener("click", function (e) { wahlen.forEach(function (w) { if (w.open && !w.contains(e.target)) w.open = false; }); });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    wahlen.forEach(function (w) { if (w.open) { w.open = false; w.querySelector("summary").focus(); } });
  });
  /* Feedback 152: Klick (am Handy Antippen) auf eine Person zeigt ihre Adresse und kopiert sie gleich. Am PC zeigt
     schon das Drüberfahren die Adresse. Der Hinweis wird kurz zu „Kopiert“; geht Kopieren nicht, öffnet sich die Mail-App. */
  var leute = Array.prototype.slice.call(document.querySelectorAll(".wir2__person"));
  var zeigerFein = window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  var schliessen = function () { leute.forEach(function (x) { x.classList.remove("ist-auf"); }); };
  leute.forEach(function (li) {
    var knopf = li.querySelector(".wir2__mail");
    if (!knopf) return;
    var hinweis = knopf.querySelector(".wir2__mail-hinweis");
    var grundtext = zeigerFein ? "Klicken zum Kopieren" : "Tippen zum Kopieren";
    var zurueck = 0;
    hinweis.textContent = grundtext;
    var melden = function (text, ok) {
      hinweis.textContent = text;
      knopf.classList.toggle("ist-kopiert", !!ok);
      clearTimeout(zurueck);
      zurueck = setTimeout(function () {
        hinweis.textContent = grundtext; knopf.classList.remove("ist-kopiert");
        if (!zeigerFein) li.classList.remove("ist-auf");
      }, 2400);
    };
    var kopieren = function () {
      var text = knopf.getAttribute("data-mail");
      if (perTextflaeche(text)) { melden("Kopiert", true); return; }
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(function () { melden("Kopiert", true); }, function () { location.href = "mailto:" + text; });
      } else {
        location.href = "mailto:" + text;
      }
    };
    li.addEventListener("click", function (e) {
      e.stopPropagation();
      leute.forEach(function (x) { if (x !== li) x.classList.remove("ist-auf"); });
      li.classList.add("ist-auf");
      kopieren();
    });
  });
  document.addEventListener("click", schliessen);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") schliessen(); });
})();

/* Feedback 158: das Punktraster hinter „Schreib uns.“ steckt jetzt in assets/punktraster.js (Funkwellen statt Bergkette). */

/* Runde 167, überarbeitet in Runde 4 · Auftritte auf „Das sind wir“ (GSAP). Kopf: die Wörter des Titels steigen aus
   einer Maske, Text, Knöpfe und Zahlen folgen; der Fotostapel kommt per CSS. Team: jede Fläche geht von der Mitte nach
   oben und unten auf. Idee: Zeilen und Schritte nacheinander. Kontakt: ruhig einblenden. Ohne GSAP oder bei weniger
   Bewegung steht alles einfach da. */
(function () {
  "use strict";
  if (!window.gsap || !window.ScrollTrigger || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  gsap.registerPlugin(ScrollTrigger);
  if (window.SplitText) gsap.registerPlugin(SplitText);
  var eins = function (s, w) { return (w || document).querySelector(s); };
  var alle = function (s, w) { return Array.prototype.slice.call((w || document).querySelectorAll(s)); };
  var schonDa = function (el) { return el.getBoundingClientRect().top < innerHeight * 0.8; };
  var einmal = function (el, tl, start) { ScrollTrigger.create({ trigger: el, start: start || "top 75%", once: true, onEnter: function () { tl.play(); } }); };

  var held = eins(".wir3-held");
  if (held) {
    document.documentElement.classList.add("js-wir3");
    var titel = eins(".wir3-titel", held);
    var rest = alle(".wir3-held__text > .auge, .wir3-held__lead, .wir3-held__knoepfe, .wir3-zahlen > div", held);
    var tl = gsap.timeline({ defaults: { ease: "expo.out" }, delay: 0.1 });
    var zeilen = window.SplitText ? SplitText.create(titel, { type: "words", mask: "words" }) : null;
    if (zeilen) tl.from(zeilen.words, { yPercent: 115, duration: 1.3, stagger: 0.09, onComplete: function () { zeilen.revert(); } }, 0.05);
    tl.from(rest, { y: 22, opacity: 0, duration: 1, stagger: 0.07, clearProps: "transform,opacity" }, 0.35);
  }

  var liste = eins(".wir2__leute[data-oeffnen]");
  if (liste && !schonDa(liste)) {
    var flaechen = alle(".wir2__portrait", liste), innen = alle(".wir2__foto, .wir2__initial", liste), texte = alle(".titel-3, .wir2__rolle", liste);
    // 2026-12-04: statt Aufziehen steigen die Karten weich und leicht gekippt nacheinander auf, das Bild zoomt zurück
    var personen = alle(".wir2__person", liste);
    gsap.set(personen, { y: 90, opacity: 0, rotateX: 14, scale: 0.94, transformPerspective: 900, transformOrigin: "50% 100%" });
    gsap.set(innen, { scale: 1.25 });
    gsap.set(texte, { y: 14, opacity: 0 });
    var tlt = gsap.timeline({ paused: true });
    tlt.to(personen, { y: 0, opacity: 1, rotateX: 0, scale: 1, duration: 1.4, ease: "expo.out", stagger: 0.14, clearProps: "transform,opacity" }, 0)
       .to(innen, { scale: 1, duration: 1.9, ease: "expo.out", stagger: 0.14, clearProps: "transform" }, 0.05)
       .to(texte, { y: 0, opacity: 1, duration: 0.8, ease: "expo.out", stagger: 0.06, clearProps: "transform,opacity" }, 0.55);
    einmal(liste, tlt, "top 78%");
  }

  /* Runde 4 · Unsere Idee: die zwei Zeilen steigen aus einer Maske, danach Text und die drei Schritte nacheinander */
  var idee = eins(".wir5-idee");
  if (idee && !schonDa(idee)) {
    var iZeilen = alle(".wir4-zeile", idee), iRest = alle(".wir5-idee .auge, .wir8-idee__bild, .wir8-idee__lead, .wir8-idee__punkte li, .wir8-idee__text .k-voll", idee);
    gsap.set(iZeilen, { yPercent: 60, opacity: 0 });
    gsap.set(iRest, { y: 26, opacity: 0 });
    var tli = gsap.timeline({ paused: true });
    tli.to(iZeilen, { yPercent: 0, opacity: 1, duration: 1.2, ease: "expo.out", stagger: 0.12, clearProps: "transform,opacity" }, 0)
       .to(iRest, { y: 0, opacity: 1, duration: 1, ease: "expo.out", stagger: 0.07, clearProps: "transform,opacity" }, 0.3);
    einmal(idee, tli, "top 65%");
  }

  var kontakt = eins(".wir3-kontakt");
  if (kontakt && !schonDa(kontakt)) {
    var kTeile = alle(".wir3-kontakt__links > *, .wir3-kontakt__rechts > *", kontakt);
    gsap.set(kTeile, { y: 18, opacity: 0 });
    var tlk = gsap.timeline({ paused: true });
    tlk.to(kTeile, { y: 0, opacity: 1, duration: 0.9, ease: "power3.out", stagger: 0.06, clearProps: "transform,opacity" });
    einmal(kontakt, tlk, "top 72%");
  }
})();

/* Runde 4 · Fotostapel und Fotolauf laufen nur, solange sie im Bild sind (spart Akku und Ruckler am Handy). */
(function () {
  "use strict";
  if (!("IntersectionObserver" in window)) return;
  var io = new IntersectionObserver(function (eintraege) {
    eintraege.forEach(function (e) { e.target.classList.toggle("ruht", !e.isIntersecting); });
  }, { rootMargin: "80px 0px" });
  Array.prototype.forEach.call(document.querySelectorAll(".wir9-collage, .wir5-band, .wir5-idee"), function (el) { io.observe(el); });
})();

/* 2026-12-04 · Linien im Team zeichnen sich einmal hinein, sobald der Teil ins Bild kommt */
(function () {
  "use strict";
  var team = document.querySelector(".wir3-team"), linien = team && team.querySelector(".wir15-linien");
  if (!linien || !("IntersectionObserver" in window)) return;
  if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  team.classList.add("linien-warten");
  var io = new IntersectionObserver(function (e) {
    if (!e[0].isIntersecting) return;
    io.disconnect();
    requestAnimationFrame(function () { team.classList.add("linien-an"); });
  }, { threshold: 0.15 });
  io.observe(team);
})();
