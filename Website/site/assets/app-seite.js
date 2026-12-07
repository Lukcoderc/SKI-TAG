/* SkiTag · Seite „Die App“ (seit Feedback 57, Szenen seit Feedback 59), nur auf app.html geladen.
   Jede Szene ([data-szene]) ist ein gepinnter ScrollCraft-Akt; die Engine schreibt den Fortschritt
   als --sc-p (0 bis 1, geglättet) an den Abschnitt. Dieses Skript liest ihn in jedem Bild, solange
   die Szene zu sehen ist, und setzt daraus:
     data-teil         welcher der drei Teile gerade dran ist (Text, Marken, Blatt im iPhone)
     --f an den Marken wie weit der aktuelle Teil ist (Füllbalken)
   und an den Teilen des App-Bilds (alle Zahlen sind Werte von --sc-p):
     data-ab="a [b]"          .ist-an, solange a ≤ p < b
     data-k="a b"             --k läuft von 0 (bei a) bis 1 (bei b)
     data-raus="a b c d"      --w geht von a bis b auf 1 und von c bis d zurück auf 0
     data-zeichne="a b"       der Pfad zeichnet sich von a bis b
     data-folge="pfad a b | …" die Figur fährt den Pfad (id) von a bis b entlang
     data-zahl-p="a b ziel"   die Zahl zählt von 0 bis ziel (mit vier Werten: von … bis …)
   Filme spielen seit Runde 160 nur auf Knopfdruck. Ohne JavaScript stehen alle Texte untereinander. */
(function () {
  "use strict";
  document.documentElement.classList.add("js-app");

  var klemme = function (x) { return x < 0 ? 0 : x > 1 ? 1 : x; };
  var k = function (p, a, b) { return klemme((p - a) / (b - a)); };
  var punkte = function (n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "."); };
  var zahlen = function (s) { return s.trim().split(/\s+/).map(parseFloat); };
  var alle = function (wurzel, sel) { return Array.prototype.slice.call(wurzel.querySelectorAll(sel)); };

  // Login im Überblick: einfach an, die Animation läuft im CSS
  alle(document, ".bs-stapel[data-start] .bs").forEach(function (bs) { bs.classList.add("ist-an"); });

  var szenen = alle(document, "[data-szene]").map(function (el) {
    var svg = el.querySelector(".bs-karte");
    return {
      el: el,
      marken: alle(el, ".szene__marken li"),
      teile: alle(el, ".szene__teil").length || 3,
      ab: alle(el, "[data-ab]").map(function (n) { var z = zahlen(n.getAttribute("data-ab")); return { n: n, a: z[0], b: isNaN(z[1]) ? 2 : z[1], an: null }; }),
      k: alle(el, "[data-k]").map(function (n) { return { n: n, z: zahlen(n.getAttribute("data-k")) }; }),
      raus: alle(el, "[data-raus]").map(function (n) { return { n: n, z: zahlen(n.getAttribute("data-raus")) }; }),
      zeichne: alle(el, "[data-zeichne]").map(function (n) { return { n: n, z: zahlen(n.getAttribute("data-zeichne")) }; }),
      zahl: alle(el, "[data-zahl-p]").map(function (n) { return { n: n, z: zahlen(n.getAttribute("data-zahl-p")), alt: null }; }),
      folge: alle(el, "[data-folge]").map(function (n) {
        return {
          n: n,
          stuecke: n.getAttribute("data-folge").split("|").map(function (s) {
            var t = s.trim().split(/\s+/), pfad = svg && svg.querySelector("#" + t[0]);
            return { pfad: pfad, laenge: pfad ? pfad.getTotalLength() : 0, a: parseFloat(t[1]), b: parseFloat(t[2]) };
          }).filter(function (s) { return s.pfad; })
        };
      }),
      filme: alle(el, ".app-film__clip"),
      teil: -1, zuletzt: -1, sichtbar: true,
      // Handy (Feedback 88): nicht gepinnt, die Marken sind Knöpfe; der gewählte Teil spielt in KLICK_DAUER ab
      klick: el.classList.contains("ist-klick"), wahl: 0, start: 0, zentriert: false
    };
  });
  var ohneBewegungApp = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  // Runde 160: nichts spielt von selbst. Ein Film läuft nur, wenn man auf den Reiter seines Teils, auf den Knopf
  // daneben tippt, und dann genau einmal (keine Schleife). Der Balken unter dem Reiter zeigt, wie weit
  // er ist. Am Ende bleibt das letzte Bild stehen. Seit Runde 162 ohne Knopf auf dem Handy (die Reiter und Knöpfe reichen).
  var spielen = function (v) {
    if (!v) return;
    v.preload = "auto";
    try { v.currentTime = 0; } catch (e) {}
    var p = v.play(); if (p && p.catch) p.catch(function () {});
  };
  var zustand = function (film) {
    var v = film.querySelector(".app-film__clip.ist-dran") || film.querySelector(".app-film__clip");
    film.classList.toggle("spielt", !!v && !v.paused && !v.ended);
    film.classList.toggle("ist-zu-ende", !!v && v.ended);
  };
  alle(document, ".app-film__clip").forEach(function (v) {
    ["play", "pause", "ended"].forEach(function (ev) { v.addEventListener(ev, function () { zustand(v.closest(".app-film")); starten(); }); });
  });
  alle(document, ".app-film").forEach(function (f) { var c = f.querySelector(".app-film__clip"); if (c) c.classList.add("ist-dran"); });

  /* Runde 168 (Luki): beim Tippen auf „Tagesfilm ansehen“ zieht sich der Knopf auf die Breite des Textes, unten im Knopf
     läuft eine graue Linie, die sich mit dem Film orange füllt. Ist der Film aus (in der Aufnahme wird am Ende
     „Schließen“ getippt, das Handy zeigt wieder die Schluss-Ansicht), wird der Knopf wieder wie vorher. */
  var balken = function (b, v) {
    var text = b.querySelector(".app-los__text"); if (!b.querySelector(".app-los__balken")) return;
    var grund = text ? text.textContent : "";
    var spalte = b.closest(".app-blick__text"), absatz = spalte && spalte.querySelector(".app-absatz");
    if (v._balkenEnde) v.removeEventListener("ended", v._balkenEnde);
    var vorher = b.getBoundingClientRect().width;
    b.style.width = vorher + "px"; void b.offsetWidth;
    b.classList.add("laeuft"); b.style.setProperty("--fort", 0);
    if (text) text.textContent = "Tagesfilm läuft";
    b.style.width = Math.max(vorher, absatz ? absatz.getBoundingClientRect().width : vorher) + "px";
    var tick = function () {
      if (!b.classList.contains("laeuft")) return;
      if (v.duration) b.style.setProperty("--fort", Math.min(1, v.currentTime / v.duration).toFixed(4));
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
    v._balkenEnde = function () {
      v.removeEventListener("ended", v._balkenEnde); v._balkenEnde = null;
      b.style.setProperty("--fort", 1);
      setTimeout(function () {
        b.classList.remove("laeuft"); if (text) text.textContent = grund;
        var jetzt = b.style.width; b.style.width = ""; var natur = b.getBoundingClientRect().width;
        b.style.width = jetzt; void b.offsetWidth; b.style.width = natur + "px";
        setTimeout(function () { b.style.width = ""; b.style.removeProperty("--fort"); }, 800);
      }, 700);
    };
    v.addEventListener("ended", v._balkenEnde);
  };

  // Einzelne Filme (Überblick, Tagesübersicht): Knopf im Text und Tipp aufs Handy
  alle(document, "[data-einzelfilm]").forEach(function (el) {
    var film = el.querySelector(".app-film"); if (!film) return;
    // Runde 167: der Knopf kann einen anderen Film wählen (data-film-los="1": der Tagesfilm in der Tagesübersicht)
    var clips = alle(film, ".app-film__clip");
    alle(el, "[data-film-los]").forEach(function (b) {
      b.addEventListener("click", function () {
        var i = parseInt(b.getAttribute("data-film-los"), 10) || 0, v = clips[i] || clips[0];
        clips.forEach(function (c) { c.classList.toggle("ist-dran", c === v); if (c !== v && !c.paused) c.pause(); });
        spielen(v);
        balken(b, v);
      });
    });
  });

  // Der Login-Film oben (Lukis Wunsch nach Runde 160) spielt als einziger von selbst, sobald das Handy zu sehen ist,
  // und er hält an, wenn es aus dem Bild ist. Kein Knopf auf dem Handy. Bei „weniger Bewegung“ bleibt das Standbild.
  alle(document, "[data-selbstfilm] .app-film").forEach(function (film) {
    var v = film.querySelector(".app-film__clip"); if (!v) return;
    film.classList.add("app-film--selbst");
    if (ohneBewegungApp || !("IntersectionObserver" in window)) return;
    /* Runde 167 (Luki): langsamer, damit man mitlesen kann, am Ende kurz stehen, dann von vorn. Sobald im Film
       eingeloggt ist (ab etwa 4,8 s), wechselt der Text daneben auf die Wahl der Ansicht. */
    // 2026-12-04 (Tobias): Einloggen etwas langsamer (vorher 0,72), WAHL = ab hier stehen die Karten der Ansichtswahl still
    // 2026-12-07 (Luki: der Film ruckelte): neu aufgenommen mit 60 Bildern pro Sekunde, das langsamere Tempo steckt
    // jetzt im Film selbst (vorher 30 Bilder/s mit vielen doppelten, abgespielt mit 0,58, also nur etwa 7 echte Bilder/s).
    // Die Zeiten unten sind darum Sekunden im neuen Film.
    var TEMPO_LOGIN = 1, EINGELOGGT = 8.0, WAHL = 11.6;
    var wechsel = film.closest("section").querySelector("[data-login-wechsel]");
    var teile = wechsel ? alle(wechsel, ".app-wechsel__teil") : [];
    var drin = false, warte = 0;
    var textSetzen = function () {
      var an = v.currentTime >= EINGELOGGT;
      teile.forEach(function (t, i) { t.classList.toggle("ist-an", an ? i === 1 : i === 0); });
      film.classList.toggle("zeigt-wahl", v.ended || v.currentTime >= WAHL);
    };
    var los = function () { v.preload = "auto"; v.defaultPlaybackRate = TEMPO_LOGIN; v.playbackRate = TEMPO_LOGIN; var p = v.play(); if (p && p.catch) p.catch(function () {}); };
    v.addEventListener("timeupdate", textSetzen);
    // 2026-12-04 (Tobias, Runde 2): die Abdeckungen über den Karten der Ansichtswahl fliegen Bild für Bild mit den Karten
    // ein (gleicher Startpunkt, gleiche Vergrößerung), damit der kleine Text auch während der Animation nie zu sehen ist.
    var wahl = alle(film, ".app-wahl span"), WAHL_AB = [8.41, 9.75, 10.75], WAHL_DAUER = [0.48, 0.47, 0.57];
    var wahlSetzen = function () {
      var t = v.ended ? 99 : v.currentTime;
      wahl.forEach(function (s, i) {
        var p = Math.min(1, Math.max(0, (t - WAHL_AB[i]) / WAHL_DAUER[i])), e = 1 - Math.pow(1 - p, 1.5);
        s.style.opacity = p <= 0 ? 0 : Math.min(1, p * 3);
        s.style.transform = p >= 1 ? "none" : "scale(" + (0.45 + 0.55 * e).toFixed(4) + ")";
      });
    };
    var wahlTakt = function () { wahlSetzen(); if (!v.paused && !v.ended) { if (v.requestVideoFrameCallback) v.requestVideoFrameCallback(wahlTakt); else requestAnimationFrame(wahlTakt); } };
    if (wahl.length) { v.addEventListener("play", wahlTakt); v.addEventListener("seeked", wahlSetzen); v.addEventListener("ended", wahlSetzen); v.addEventListener("pause", wahlSetzen); wahlSetzen(); }
    /* Runde 170 (Luki): der Film endet auf der Wahl „Wie fahren Sie heute?“ und bleibt dort stehen, keine Schleife mehr.
       Von vorn beginnt er nur über den Knopf „Einloggen nochmal ansehen“. */
    v.addEventListener("ended", function () { clearTimeout(warte); textSetzen(); });
    var nochmal = film.closest("section").querySelector("[data-login-nochmal]");
    if (nochmal) nochmal.addEventListener("click", function () { clearTimeout(warte); try { v.currentTime = 0; } catch (e) {} textSetzen(); los(); });
    new IntersectionObserver(function (e) {
      e.forEach(function (x) {
        drin = x.isIntersecting;
        // Runde 170 (Luki): nur einmal; ist der Film durch, bleibt er auf der Wahl, von vorn nur über den Knopf
        if (drin) { if (!v.ended) los(); } else { clearTimeout(warte); if (!v.paused) v.pause(); }
      });
    }, { threshold: 0.35 }).observe(film);
  });

  // Szenen: die Reiter wählen den Teil und spielen seinen Film
  szenen.forEach(function (s) {
    if (!s.klick) return;
    var ol = s.el.querySelector(".szene__marken");
    if (ol) { ol.removeAttribute("aria-hidden"); ol.setAttribute("role", "tablist"); }
    var film = s.el.querySelector(".app-film");
    var waehle = function (i) {
      s.wahl = i; s.zuletzt = -1;
      s.filme.forEach(function (v, j) { v.classList.toggle("ist-dran", j === i); if (j !== i && !v.paused) v.pause(); });
      setzen(s); spielen(s.filme[i]); starten();
    };
    s.marken.forEach(function (li, i) {
      li.setAttribute("role", "tab"); li.setAttribute("tabindex", "0");
      li.addEventListener("click", function () { waehle(i); });
      li.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); waehle(i); } });
    });
  });

  // Runde 164 (Luki): in jeder Ansicht läuft der erste Film schon von selbst, sobald das Handy zu sehen ist (einmal pro
  // Hineinscrollen, ohne Schleife). Andere Teile spielen weiter nur über die Reiter. Bei „weniger Bewegung“ nicht.
  if (!ohneBewegungApp && "IntersectionObserver" in window) {
    szenen.forEach(function (s) {
      var film = s.klick && s.el.querySelector(".app-film"); if (!film) return;
      new IntersectionObserver(function (e) {
        e.forEach(function (x) { var v = s.filme[s.wahl]; if (x.isIntersecting && s.wahl === 0 && v && v.paused) { spielen(v); starten(); } });
      }, { threshold: 0.4 }).observe(film);
    });
    alle(document, "[data-einzelfilm] .app-film").forEach(function (film) {
      if (!film.querySelector(".app-film__clip")) return;
      // nur der erste Film spielt von selbst; ist schon ein anderer gewählt (Tagesfilm), bleibt der stehen
      new IntersectionObserver(function (e) { e.forEach(function (x) { var v = film.querySelector(".app-film__clip.ist-dran"); if (x.isIntersecting && v && v.paused && v.getAttribute("data-clip") === "0") spielen(v); }); }, { threshold: 0.4 }).observe(film);
    });
  }

  var lesen = function (el) { return parseFloat(el.style.getPropertyValue("--sc-p")) || 0; };
  // Stand der Szene: gewählter Teil plus, wie weit sein Film ist
  var stand = function (s) {
    if (!s.klick) return lesen(s.el);
    var v = s.filme[s.wahl], f = 0;
    if (v && v.duration) f = v.ended ? 1 : klemme(v.currentTime / v.duration);
    return (s.wahl + f * 0.999) / s.teile;
  };
  // Filme: nur der gewählte ist zu sehen; ist die Szene weg, hält er an
  var filmZeigen = function (s) {
    s.filme.forEach(function (v, i) {
      if (s.sichtbar && v.preload === "none") v.preload = "metadata";
      if ((i !== s.teil || !s.sichtbar) && !v.paused) v.pause();
    });
  };

  var setzen = function (s) {
    var p = stand(s);
    if (Math.abs(p - s.zuletzt) < 0.0005) return;
    s.zuletzt = p;

    // Teil und Marken
    var n = s.teile, teil = Math.min(n - 1, Math.floor(p * n));
    if (teil !== s.teil) {
      var erstes = s.teil < 0;
      s.teil = teil; s.el.setAttribute("data-teil", String(teil));
      filmZeigen(s);
      // Feedback 121: mit GSAP steigen Überschrift und Text des neuen Teils nacheinander ein
      if (window.gsap && !erstes && !ohneBewegungApp) {
        var neu = s.el.querySelectorAll(".szene__teil")[teil];
        if (neu) gsap.fromTo(neu.children, { y: 18, opacity: 0 }, { y: 0, opacity: 1, duration: 0.65, ease: "power3.out", stagger: 0.08, overwrite: true });
      }
    }
    s.marken.forEach(function (li, i) {
      var f = i < teil ? 1 : i > teil ? 0 : klemme(p * n - teil);
      li.style.setProperty("--f", f.toFixed(3));
      li.classList.toggle("ist-jetzt", i === teil);
      if (s.klick) li.setAttribute("aria-selected", i === teil ? "true" : "false");
    });

    s.ab.forEach(function (x) { var an = p >= x.a && p < x.b; if (an !== x.an) { x.an = an; x.n.classList.toggle("ist-an", an); } });
    s.k.forEach(function (x) { x.n.style.setProperty("--k", k(p, x.z[0], x.z[1]).toFixed(3)); });
    s.raus.forEach(function (x) { x.n.style.setProperty("--w", (k(p, x.z[0], x.z[1]) * (1 - k(p, x.z[2], x.z[3]))).toFixed(3)); });
    s.zeichne.forEach(function (x) { x.n.style.strokeDashoffset = (1 - k(p, x.z[0], x.z[1])).toFixed(4); });
    s.zahl.forEach(function (x) {
      var von = x.z.length > 3 ? x.z[2] : 0, bis = x.z.length > 3 ? x.z[3] : x.z[2];
      var wert = Math.round(von + (bis - von) * k(p, x.z[0], x.z[1]));
      if (wert !== x.alt) { x.alt = wert; x.n.textContent = punkte(wert); }
    });
    s.folge.forEach(function (x) {
      // das letzte Stück, das schon begonnen hat (vor dem ersten: dessen Anfang)
      var st = x.stuecke[0];
      x.stuecke.forEach(function (t) { if (p >= t.a) st = t; });
      var pt = st.pfad.getPointAtLength(st.laenge * k(p, st.a, st.b));
      x.n.setAttribute("transform", "translate(" + pt.x.toFixed(1) + " " + pt.y.toFixed(1) + ")");
    });
  };

  // Nur rechnen, solange eine Szene zu sehen ist; die Engine glättet --sc-p über mehrere Bilder,
  // darum läuft dann eine Schleife statt nur auf Scroll-Ereignisse zu hören.
  var laeuft = false;
  var bild = function () {
    var irgendeine = false;
    szenen.forEach(function (s) { if (s.sichtbar) { irgendeine = true; setzen(s); } });
    if (irgendeine) requestAnimationFrame(bild); else laeuft = false;
  };
  function starten() { if (!laeuft) { laeuft = true; requestAnimationFrame(bild); } }

  if ("IntersectionObserver" in window) {
    szenen.forEach(function (s) { s.sichtbar = false; });
    var beob = new IntersectionObserver(function (eintraege) {
      eintraege.forEach(function (e) {
        szenen.forEach(function (s) { if (s.el === e.target) { s.sichtbar = e.isIntersecting; filmZeigen(s); } });
      });
      starten();
    });
    szenen.forEach(function (s) { beob.observe(s.el); });
    var login = new IntersectionObserver(function (e) { e.forEach(function (x) { x.target.classList.toggle("ist-weg", !x.isIntersecting); }); });
    alle(document, ".app-blick__bild").forEach(function (el) { login.observe(el); });
    // Runde 160: der Login-Film im Überblick spielt nur noch auf Knopfdruck
    alle(document, "[data-einzelfilm] .app-film").forEach(function (el) {
      new IntersectionObserver(function (e) { e.forEach(function (x) { if (!x.isIntersecting) { alle(x.target, ".app-film__clip").forEach(function (v) { if (!v.paused) v.pause(); }); } }); }).observe(el);
    });
  }
  szenen.forEach(setzen);
  starten();
})();

/* 2026-12-04 (Tobias: zu viel Weiß unter „Einloggen“): die Fläche mit dem wechselnden Text ist immer so hoch wie der
   gerade sichtbare Teil; beim Wechsel gleitet die Höhe weich mit, die Felder darunter rücken nach. */
(function () {
  "use strict";
  var w = document.querySelector("[data-login-wechsel]");
  if (!w) return;
  var setzen = function () {
    var a = w.querySelector(".app-wechsel__teil.ist-an") || w.querySelector(".app-wechsel__teil");
    if (a) w.style.height = a.offsetHeight + "px";
  };
  if ("MutationObserver" in window) new MutationObserver(setzen).observe(w, { subtree: true, attributes: true, attributeFilter: ["class"] });
  if ("ResizeObserver" in window) { var ro = new ResizeObserver(setzen); [].forEach.call(w.querySelectorAll(".app-wechsel__teil"), function (t) { ro.observe(t); }); }
  window.addEventListener("resize", setzen);
  setzen();
})();
