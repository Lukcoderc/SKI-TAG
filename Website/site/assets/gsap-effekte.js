/* SkiTag · GSAP-Effekte für alle Seiten (Feedback 121).
   GSAP und SplitText liegen selbst ausgeliefert unter assets/vendor/ (GreenSock „Standard no-charge“-Lizenz, kostenlos,
   https://gsap.com/standard-license); die Seite lädt nichts von fremden Servern.
   Überschriften: Jede große Überschrift wird in Wörter geteilt, jedes Wort steckt in einer Maske und steigt von unten
   hinein, sobald die Überschrift ins Bild kommt (einmal). Steht sie beim Laden schon im Bild, bleibt sie, wie sie ist.
   Der Satz im Bildfenster der Startseite wird seit der Runde nach Feedback 151 wie „Unser Ziel“ bei Das sind wir
   Wort für Wort hell, während man scrollt (braucht ScrollTrigger, sonst steht er einfach da).
   Ohne GSAP oder bei „weniger Bewegung“ passiert nichts. */
(function () {
  "use strict";
  if (!window.gsap || !window.SplitText || !("IntersectionObserver" in window)) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  gsap.registerPlugin(SplitText);

  var titel = Array.prototype.slice.call(document.querySelectorAll("h2.sc-display, h2.szene__titel, h2.wir-h2"));
  var vh = window.innerHeight;
  titel = titel.filter(function (h) {
    var r = h.getBoundingClientRect();
    return r.width > 0 && !(r.top < vh && r.bottom > 0) && !h.closest("#am-berg") && !h.hasAttribute("data-eigener-auftritt");   // schon sichtbar: nicht anfassen; „Für deinen Skitag“ macht am-berg.js
  });
  var beob = new IntersectionObserver(function (eintraege) {
    eintraege.forEach(function (e) {
      if (!e.isIntersecting) return;
      beob.unobserve(e.target);
      var w = e.target._gsWoerter;
      if (w) gsap.to(w, { yPercent: 0, duration: 0.9, ease: "expo.out", stagger: 0.06, overwrite: true });
    });
  }, { threshold: 0.35 });

  if (titel.length) titel.forEach(function (h) {
    var teil = SplitText.create(h, { type: "words", mask: "words", wordsClass: "gs-wort" });
    h._gsWoerter = teil.words;
    gsap.set(teil.words, { yPercent: 110 });
    beob.observe(h);
  });

  /* Wort im Fotostreifen: gleitet Wort für Wort von links herein, im Takt des Scrollens */
  if (window.ScrollTrigger) {
    gsap.registerPlugin(ScrollTrigger);
    Array.prototype.slice.call(document.querySelectorAll("p.streifen-wort")).forEach(function (p) {
      var w = p.querySelectorAll(".sw");
      if (!w.length) w = SplitText.create(p, { type: "words", mask: "words", wordsClass: "gs-wort" }).words;
      var spur = p.querySelector(".sw-spur path");
      var tl = gsap.timeline({ scrollTrigger: { trigger: p.parentNode, start: "top 92%", end: "center 50%", scrub: 0.6 } });
      tl.fromTo(w, { xPercent: -120, opacity: 0 }, { xPercent: 0, opacity: 1, ease: "power3.out", stagger: 0.18, duration: 1 });
      /* 2026-12-05 (Tobias: Linie „spawnt“): pathLength + non-scaling-stroke misst den Strich in Pixeln, darum wird die Linie
         jetzt mit einem Ausschnitt von links nach rechts aufgezogen, weich und mit dem Scrollen */
      if (spur) {
        var svg = spur.ownerSVGElement;
        gsap.set(spur, { strokeDasharray: "none", strokeDashoffset: 0 });
        tl.fromTo(svg, { clipPath: "inset(-50% 100% -50% 0%)" }, { clipPath: "inset(-50% 0% -50% 0%)", ease: "power2.inOut", duration: 1.1 }, ">-0.3");
      }
    });
  }

  /* Bildfenster-Satz: Wörter starten blass und werden mit dem Scrollen nacheinander voll weiß (wie .wir2__satz) */
  if (window.ScrollTrigger) {
    gsap.registerPlugin(ScrollTrigger);
    Array.prototype.slice.call(document.querySelectorAll("p.fenster__satz:not(.druck-satz)")).forEach(function (satz) {
      var w = SplitText.create(satz, { type: "words", wordsClass: "ziel-wort" }).words;
      gsap.set(w, { opacity: 0.16 });
      gsap.to(w, { opacity: 1, ease: "none", stagger: 0.1,
        scrollTrigger: { trigger: satz, start: "top 85%", end: "bottom 58%", scrub: 0.5 } });
    });
  }

  /* Kennzahlen (data-hoch="Zielwert", Feedback 131): zählen einmal ruhig von 0 hoch, sobald sie im Bild sind,
     unabhängig vom Scrollen. Im HTML steht schon der Endwert (ohne JavaScript bleibt er einfach stehen). */
  var zahlen = document.querySelectorAll("[data-hoch]");
  if (zahlen.length) {
    var setzen = function (el, v) { el.textContent = (v < 0 ? "\u2212" : "") + Math.abs(Math.round(v)); };
    zahlen.forEach(function (el) { setzen(el, 0); });
    var zb = new IntersectionObserver(function (e) {
      e.forEach(function (x) {
        if (!x.isIntersecting) return;
        zb.unobserve(x.target);
        var el = x.target, o = { v: 0 }, ziel = parseFloat(el.getAttribute("data-hoch"));
        gsap.to(o, { v: ziel, duration: 1.6, ease: "power3.out", delay: 0.15, onUpdate: function () { setzen(el, o.v); } });
      });
    }, { threshold: 0.6 });
    zahlen.forEach(function (el) { zb.observe(el); });
  }
})();
