/* SkiTag · Startseite, „Für deinen Skitag.“ (Feedback 131): großer Auftritt mit GSAP (ScrollTrigger, SplitText).
   1. Die dunkle Fläche wächst beim Hereinscrollen aus einer abgerundeten Karte auf volle Breite (an den Scroll gebunden).
   2. Einmal, wenn die Oberkante des Abschnitts knapp über der Mitte des Fensters ist (vorher sähe man es kaum): die Augenbraue gleitet herein, die Überschrift klappt
      Buchstabe für Buchstabe in 3D von unten herein, der Satz steigt Zeile für Zeile aus einer Maske, die Linien der vier
      Aussagen zeichnen sich von links und der Text steigt darüber auf, die drei Fotokarten fliegen gekippt aus der Tiefe herein und das Foto darin zoomt auf.
   3. Danach bewegen sich die Karten beim Weiterscrollen unterschiedlich schnell (Tiefe).
   Bewegt werden nur transform, opacity und clip-path. Ohne GSAP oder bei „weniger Bewegung“ steht alles einfach da. */
/* Runde 165: Höhe des aufklappenden Teils jeder Karte messen (--mehr-h), damit der Text ohne Abschneiden hereingleitet */
(function () {
  var karten = document.querySelectorAll(".am-berg__karte");
  if (!karten.length) return;
  var messen = function () {
    for (var i = 0; i < karten.length; i++) {
      var mehr = karten[i].querySelector(".am-berg__mehr"), inhalt = karten[i].querySelector(".am-berg__inhalt");
      if (mehr && inhalt) inhalt.style.setProperty("--mehr-h", mehr.offsetHeight + "px");
    }
  };
  messen();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(messen);
  if ("ResizeObserver" in window) { var ro = new ResizeObserver(messen); for (var i = 0; i < karten.length; i++) ro.observe(karten[i]); }
  else window.addEventListener("resize", messen);
})();

(function () {
  "use strict";
  var akt = document.getElementById("am-berg");
  if (!akt || !window.gsap || !window.ScrollTrigger || !window.SplitText) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  gsap.registerPlugin(ScrollTrigger, SplitText);
  var handy = window.matchMedia("(max-width: 860px)").matches;

  var $ = function (s) { return akt.querySelector(s); }, $$ = function (s) { return Array.prototype.slice.call(akt.querySelectorAll(s)); };
  var auge = $(".augenbraue"), titel = $("#am-berg-titel"), satz = $(".am-berg__satz");
  var liste = $(".am-berg__punkte"), punkte = $$(".am-berg__punkte li"), punktText = $$(".am-berg__punkte li span"), karten = $$(".am-berg__karte");
  var bilder = karten.map(function (k) { return k.querySelector("img"); }), texte = karten.map(function (k) { return k.querySelector(".am-berg__kopfzeile"); });

  // 1 · (2026-12-04) Der mitlaufende Beschnitt der ganzen Fläche beim Scrollen ist raus: er musste die große Fläche in
  //     jedem Bild neu zeichnen und hat auf vielen Rechnern geruckelt.

  // 2 · Auftritt
  var buchstaben = SplitText.create(titel, { type: "words,chars", wordsClass: "ab-wort", charsClass: "ab-zeichen" }).chars;
  var zeilen = satz ? SplitText.create(satz, { type: "lines", mask: "lines", linesClass: "ab-zeile" }).lines : [];   // seit Feedback 156 ohne Satz
  gsap.set(titel, { perspective: 700 });
  gsap.set(buchstaben, { yPercent: 115, rotateX: -95, opacity: 0, transformOrigin: "50% 100% -20px" });
  gsap.set(auge, { x: -24, opacity: 0 });
  if (zeilen.length) gsap.set(zeilen, { yPercent: 105 });
  if (liste) { gsap.set([liste].concat(punkte), { "--linie": 0 }); gsap.set(punkte, { "--strich": 0 }); gsap.set(punktText, { y: 22, opacity: 0 }); }
  // Karten: nur Verschieben und Einblenden (kein 3D, kein Vergrößern der großen Fotos)
  gsap.set(karten, { y: handy ? 50 : 70, opacity: 0 });
  gsap.set(texte, { y: 26, opacity: 0 });

  var tl = gsap.timeline({ paused: true, defaults: { ease: "expo.out" } });
  tl.to(auge, { x: 0, opacity: 1, duration: 0.9 }, 0)
    .to(buchstaben, { yPercent: 0, rotateX: 0, opacity: 1, duration: 1.15, stagger: 0.028 }, 0.05)
    ;
  if (liste) tl.to([liste].concat(punkte), { "--linie": 1, duration: 1.1, ease: "power3.inOut", stagger: 0.1 }, 0.35)
    .to(punkte, { "--strich": 1, duration: 0.7, ease: "power3.out", stagger: 0.1 }, 0.55)
    .to(punktText, { y: 0, opacity: 1, duration: 0.9, stagger: 0.1 }, 0.6);
  ScrollTrigger.create({ trigger: akt, start: "top 42%", once: true, onEnter: function () { tl.play(); } });
  // die Karten liegen weiter unten: eigener Auslöser, sobald sie selbst gut im Bild sind
  var tlk = gsap.timeline({ paused: true, defaults: { ease: "expo.out" } });
  tlk.to(karten, { y: 0, opacity: 1, duration: 1.1, stagger: 0.1, clearProps: "transform,opacity" }, 0)
    .to(texte, { y: 0, opacity: 1, duration: 0.8, stagger: 0.1, clearProps: "transform,opacity" }, 0.4);
  ScrollTrigger.create({ trigger: $(".am-berg__karten"), start: "top 78%", once: true, onEnter: function () { tlk.play(); } });

  // 3 · (2026-12-04) Die Karten verschieben sich beim Scrollen nicht mehr gegeneinander: sie stehen ruhig in einer Reihe.
})();

/* Runde 161: Am Handy (ohne Hover) öffnet ein Antippen die Karte, ein zweites schließt sie; es ist immer nur eine offen. */
(function () {
  "use strict";
  var karten = Array.prototype.slice.call(document.querySelectorAll(".am-berg__karte"));
  if (!karten.length || window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;
  karten.forEach(function (k) {
    k.addEventListener("click", function () {
      var auf = !k.classList.contains("ist-offen");
      karten.forEach(function (x) { x.classList.remove("ist-offen"); });
      k.classList.toggle("ist-offen", auf);
    });
  });
})();
