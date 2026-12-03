/* SkiTag · Chip-Seite: oben der Ausleihautomat, beim Scrollen kommt der Chip aus dem Fach und fliegt hinunter in
   „Probiere den Tag aus“.

   Runde 170 (Luki: „eine krasse 3D-Aufnahme, wo es sich so dreht, nicht einfach ein 3D-Zoom; der Chip soll von Anfang an
   im Fach sein; nicht so komisch schweben“). Alles hängt nur am Scrollen, vor und zurück:
   1. Ganz oben liegt der Chip im Ausgabefach (assets/media/automat/23.webp). Der Bildschirm zeigt beim Laden einmal den
      Ablauf (Ausleihen, Anzahl, Bezahlen, Code).
   2. Die ersten Pixel Scrollen: der Chip dreht sich im Fach, richtet sich auf und kommt nach vorne (48 Bilder aus
      derselben Blender-Szene, der Automat als Schattenfänger, assets/media/automat/heben/, Rahmen in HEBEN). Sie liegen
      auf einer Leinwand über dem Bildschirm (.station__heber); darunter zeigt die Station das leere Fach.
   3. Dann übernimmt ein festes Element (.chip-flieger) genau an dieser Stelle und fliegt im Bogen hinunter. Dabei dreht
      sich der Chip einmal ganz um sich selbst und neigt sich (96 Bilder, assets/media/flug/, Website/werkzeuge/blender/
      flug.py): Bild 0 ist das letzte Bild des Herausnehmens, Bild 95 genau Bild 16 der Drehfolge, also der Chip in
      „Probiere den Tag aus“. Dort wird nur noch getauscht.
   Hinaufscrollen spielt alles rückwärts, bis der Chip wieder im Fach liegt.

   Seit Feedback 153 („flackert“): Bilder einmal vorab als ImageBitmap dekodieren und auf Leinwände malen; Größe nur über
   transform; der Flug läuft der Scrollstellung weich nach. Ohne Flug (Handy, Tablet hochkant) kommt der Chip beim
   Scrollen nur aus dem Fach (Schritt 2). Bei weniger Bewegung bleibt das Standbild (Chip im Fach). */
(function () {
  "use strict";
  var wurzel = document.documentElement;
  var start = document.querySelector(".chip-flug-start");
  var akt = document.getElementById("der-chip");
  var ziel = akt && akt.querySelector(".knopf__chip");
  var bild = akt && akt.querySelector(".knopf__bild");
  var klemme = function (x) { return x < 0 ? 0 : x > 1 ? 1 : x; };
  var weich = function (x) { return x * x * (3 - 2 * x); };
  var mix = function (a, b, t) { return a + (b - a) * t; };
  var inOut = function (x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  // Rahmen der Bilder des Herausnehmens (x, y, Breite, Höhe in Pixeln des 800 × 1000-Bilds, aus heben/rahmen.json)
  var HEBEN = [[153,600,459,319],[153,600,459,319],[153,600,459,319],[153,600,459,319],[153,600,459,361],[153,600,459,317],[153,600,461,319],[153,600,484,319],[153,600,460,319],[153,600,460,319],[153,600,465,319],[153,600,510,388],[153,599,511,391],[153,599,511,370],[153,599,510,392],[153,599,497,394],[153,599,498,394],[153,599,499,394],[153,599,499,394],[153,599,497,394],[153,599,497,394],[153,599,471,388],[153,599,508,375],[195,599,435,313],[366,600,243,311],[276,686,332,221],[278,677,333,230],[283,670,325,237],[279,661,329,252],[358,652,250,255],[356,642,252,265],[354,633,145,200],[352,623,150,207],[350,613,154,214],[348,603,158,219],[346,593,161,224],[344,583,165,230],[342,571,168,237],[341,561,170,242],[339,551,173,246],[338,542,175,250],[336,534,178,253],[335,526,179,256],[334,520,181,259],[333,516,182,259],[333,512,182,261],[332,510,183,261],[332,509,183,262]], VH = "?v=1";
  // Startquadrat des Fliegers im 800 × 1000-Bild: Mitte des Chips am Ende des Herausnehmens (u, v als Anteile) und
  // Kantenlänge eines Flugbilds als Anteil der Bildbreite (aus flug.py: 1000 px Flugbild = 349,7 px Automatenbild)
  var FLUG0 = { u: 0.53, v: 0.64, s: 0.43713 };

  var station = (function () {
    var fig = document.querySelector(".station");
    if (!fig) return null;
    var front = fig.querySelector(".station__front"), startEl = fig.querySelector(".station__start");
    var innen = fig.querySelector(".station__innen") || fig;
    var zahlen = function (n) { return (fig.getAttribute(n) || "").trim().split(/\s+/).map(Number); };
    var ecken = zahlen("data-front");
    var matrix = function (q, z) {   // Homographie von vier Punkten q auf vier Punkte z, als CSS matrix3d
      var A = [], B = [];
      for (var i = 0; i < 4; i++) {
        var x = q[2 * i], y = q[2 * i + 1], X = z[2 * i], Y = z[2 * i + 1];
        A.push([x, y, 1, 0, 0, 0, -X * x, -X * y]); B.push(X);
        A.push([0, 0, 0, x, y, 1, -Y * x, -Y * y]); B.push(Y);
      }
      for (var c = 0; c < 8; c++) {
        var mx = c; for (var r = c + 1; r < 8; r++) if (Math.abs(A[r][c]) > Math.abs(A[mx][c])) mx = r;
        var t = A[c]; A[c] = A[mx]; A[mx] = t; t = B[c]; B[c] = B[mx]; B[mx] = t;
        for (r = 0; r < 8; r++) if (r !== c) {
          var f = A[r][c] / A[c][c]; for (var k = c; k < 8; k++) A[r][k] -= f * A[c][k]; B[r] -= f * B[c];
        }
      }
      var h = B.map(function (v, i) { return v / A[i][i]; });
      return "matrix3d(" + [h[0], h[3], 0, h[6], h[1], h[4], 0, h[7], 0, 0, 1, 0, h[2], h[5], 0, 1].map(function (v) { return +v.toFixed(8); }).join(",") + ")";
    };
    var legen = function () {
      var w = innen.clientWidth, h = innen.clientHeight;
      if (!w || ecken.length !== 8) return;
      var z = ecken.map(function (v, i) { return v * (i % 2 ? h : w); });
      front.style.transform = matrix([0, 0, 1392, 0, 1392, 3248, 0, 3248], z);
      var S = FLUG0.s * w;
      startEl.style.left = ((FLUG0.u * w - S / 2) / w * 100).toFixed(3) + "%";
      startEl.style.top = ((FLUG0.v * h - S / 2) / h * 100).toFixed(3) + "%";
      startEl.style.width = (FLUG0.s * 100).toFixed(3) + "%";
      fig.classList.add("station--bereit");
    };
    legen();
    var bw0 = fig.clientWidth;
    addEventListener("resize", function () { if (Math.abs(fig.clientWidth - bw0) > 1) { bw0 = fig.clientWidth; legen(); } });

    var ruhig = matchMedia("(prefers-reduced-motion: reduce)").matches, lw = fig.querySelector(".station__film");
    var hl = fig.querySelector(".station__heber");
    if (ruhig || !lw || !lw.getContext || !hl) {   // still: Chip im Fach, Bildschirm zeigt den letzten Schritt
      fig.classList.add("station--an", "station--bezahlt");
      return { tick: function () { return false; }, heben: function () {}, raus: function () {}, hoehe: function () { return 1; } };
    }
    fig.classList.add("station--spielt");
    var schritte = [].slice.call(fig.querySelectorAll(".station__schritt"));
    var knoepfe = [fig.querySelector('[data-tipp="0"]'), fig.querySelector('[data-tipp="1"]')];
    var c = lw.getContext("2d"), hc = hl.getContext("2d"), NH = HEBEN.length, ORD = "assets/media/automat/", VT = "?v=3";
    var imFach = null, leer = null, hBilder = [];
    var dpr = Math.min(devicePixelRatio || 1, 2), bw = Math.min(800, Math.ceil(innen.clientWidth * dpr)), bh = Math.round(bw * 1000 / 800);
    lw.width = hl.width = bw; lw.height = hl.height = bh;
    var HS = bw / 800;
    var holen = function (src, gw, gh) {
      var alsBild = function () { return new Promise(function (ok) { var im = new Image(); im.onload = function () { ok(im); }; im.onerror = function () { ok(null); }; im.src = src; }); };
      if (!window.createImageBitmap || !window.fetch) return alsBild();
      return fetch(src).then(function (r) { if (!r.ok) throw r; return r.blob(); })
        .then(function (b) { return createImageBitmap(b, { resizeWidth: gw, resizeHeight: gh, resizeQuality: "high" }).catch(function () { return createImageBitmap(b); }); })
        .catch(alsBild);
    };
    // erst der Chip im Fach und das leere Fach, dann die Bilder des Herausnehmens der Reihe nach
    var reihe = ["fach", "leer"]; for (var i = 0; i < NH; i++) reihe.push(i);
    var pos = 0, geladen = 0, u = 0, raus = false, gemalt = null, hGemalt = null;
    var weiter = function () {
      if (pos >= reihe.length) return;
      var k = reihe[pos++];
      var los = k === "fach" ? holen(ORD + "23.webp" + VT, bw, bh) : k === "leer" ? holen(ORD + "leer.webp" + VT, bw, bh)
        : holen(ORD + "heben/" + (k < 10 ? "0" : "") + k + ".webp" + VH, Math.max(1, Math.round(HEBEN[k][2] * HS)), Math.max(1, Math.round(HEBEN[k][3] * HS)));
      los.then(function (b) {
        if (b) { if (k === "fach") imFach = b; else if (k === "leer") leer = b; else hBilder[k] = b; }
        geladen++; gemalt = hGemalt = null; malen(); weiter();
      });
    };
    for (var n = 0; n < 4; n++) weiter();

    // Station und Heber nach der Stellung u (0 Chip im Fach, 1 Chip vorne aufrecht) malen
    var malen = function () {
      var f = u * (NH - 1), a = Math.floor(f), r = f - a;
      while (a > 0 && !hBilder[a]) a--;
      var heraus = u > 0 && leer && hBilder[0];
      var wahl = heraus ? "leer" : "fach";
      if (wahl !== gemalt && (heraus ? leer : imFach)) {
        c.clearRect(0, 0, bw, bh); c.drawImage(heraus ? leer : imFach, 0, 0, bw, bh); gemalt = wahl; fig.classList.add("station--film");
      }
      var key = heraus && !raus ? a + ":" + Math.round(r * 20) : "aus";
      if (key === hGemalt) return;
      hc.clearRect(0, 0, bw, bh);
      if (key !== "aus") {
        var zeig = function (i, al) { var q = HEBEN[i]; hc.globalAlpha = al; hc.drawImage(hBilder[i], q[0] * HS, q[1] * HS, q[2] * HS, q[3] * HS); };
        zeig(a, 1);
        if (r > 0.03 && hBilder[a + 1]) zeig(a + 1, r);
        hc.globalAlpha = 1;
      }
      hGemalt = key;
    };

    // Bildschirm: Zeitplan in ms (Bildschirm an, Tipp auf „Chip ausleihen“, Tipp auf „Weiter“, Bezahlen, Code)
    var T = { tipp0: 1050, s1: 1350, tipp1: 2150, s2: 2450, bezahlt: 3350, s3: 3900, ende: 4200 };
    var t = -450, zuletzt = 0, k0 = -1;
    var schirm = function () {
      fig.classList.toggle("station--an", t > 0);
      var k = t < T.s1 ? 0 : t < T.s2 ? 1 : t < T.s3 ? 2 : 3;
      if (k !== k0) { k0 = k; schritte.forEach(function (el, i) { el.classList.toggle("ist-da", i === k); el.classList.toggle("war-da", i < k); }); }
      knoepfe[0].classList.toggle("tippt", t >= T.tipp0 && t < T.s1 + 150);
      knoepfe[1].classList.toggle("tippt", t >= T.tipp1 && t < T.s2 + 150);
      fig.classList.toggle("station--zahlt", t >= T.s2 && t < T.bezahlt);
      fig.classList.toggle("station--bezahlt", t >= T.bezahlt);
    };
    return {
      // Bildschirm einen Schritt weiter; eilig: es wird gescrollt, dann läuft der Rest zehnmal so schnell
      tick: function (jetzt, eilig) {
        var dt = zuletzt ? Math.min(64, jetzt - zuletzt) : 0; zuletzt = jetzt;
        if (t < T.ende) { t = Math.min(T.ende, t + dt * (eilig ? 10 : 1)); schirm(); }
        return t < T.ende || geladen < reihe.length;
      },
      heben: function (wert) { if (wert !== u) { u = wert; malen(); } },
      // der Flieger hat übernommen: Heber-Leinwand leer
      raus: function (ja) { if (ja !== raus) { raus = ja; malen(); } },
      hoehe: function () { return fig.getBoundingClientRect().height; }
    };
  })();

  // ohne Flug (Handy, Tablet hochkant): der Chip kommt beim Scrollen nur aus dem Fach
  var aufgeben = function () {
    wurzel.classList.remove("chipflug", "chipflug-an"); if (akt) akt.style.setProperty("--kn-da", "1");
    if (!station) return;
    var lauf = false, us = -1, letzt = 0;
    var schritt = function (jetzt) {
      var dt = letzt ? Math.min(64, jetzt - letzt) : 16; letzt = jetzt;
      var soll = klemme(scrollY / Math.max(160, station.hoehe() * 0.45));
      if (us < 0) us = soll; else us += (soll - us) * (1 - Math.exp(-dt / 110));
      if (Math.abs(soll - us) < 0.002) us = soll;
      station.heben(us);
      var weiterLaufen = station.tick(jetzt, scrollY > 2) || us !== soll;
      if (weiterLaufen) requestAnimationFrame(schritt); else { lauf = false; letzt = 0; }
    };
    var los = function () { if (!lauf) { lauf = true; requestAnimationFrame(schritt); } };
    addEventListener("scroll", los, { passive: true });
    los();
  };
  if (!start || !ziel || !bild || !wurzel.classList.contains("chipflug")) return aufgeben();

  var ORDNER = "assets/media/flug/", V = "?v=1", N = 96, DA = 0.86, HEB = 0.14;   // HEB: Anteil des Wegs für das Herausnehmen
  var url = function (i) { return ORDNER + (i < 10 ? "00" : i < 100 ? "0" : "") + i + ".webp" + V; };

  var flieger = document.createElement("div");
  flieger.className = "chip-flieger"; flieger.setAttribute("aria-hidden", "true"); flieger.style.visibility = "hidden";
  var leinwand = document.createElement("canvas");
  var ctx = leinwand.getContext("2d");
  flieger.appendChild(leinwand); document.body.appendChild(flieger);

  var vh = 0, m = null, GROSS = 0;   // GROSS: Kantenlänge der Leinwand in CSS-Pixeln (größte Flugstellung)
  var NAEHER = 0.16;                  // in der Mitte des Flugs kommt der Chip etwas näher
  var messen = function () {
    vh = innerHeight;
    var y = scrollY, a = start.getBoundingClientRect(), film = ziel.querySelector(".chip-film");
    if (!film || !a.width) return false;
    var z = film.getBoundingClientRect(), b = bild.getBoundingClientRect();
    m = {
      ax: a.left + a.width / 2, ay: a.top + y + a.height / 2, as: a.width,
      zx: z.left + z.width / 2, zy: z.top + y + z.height / 2, zs: z.width,
      ende: Math.max(320, b.top + y - Math.max(70, (vh - b.height) / 2)),
    };
    GROSS = Math.ceil(Math.max(m.as, m.zs) * (1 + NAEHER) * 1.02);
    flieger.style.width = flieger.style.height = GROSS + "px";
    return true;
  };

  /* Flugbilder: einmal laden, in der gebrauchten Größe dekodieren, dann nur noch malen. Zuerst jedes achte Bild, dann
     die Lücken, damit früh überall etwas da ist. */
  var vorrat = [], px = 0, gemalt = null;
  var laden = function () {
    var dpr = Math.min(devicePixelRatio || 1, 2);
    px = Math.min(900, Math.ceil(GROSS * dpr));
    leinwand.width = leinwand.height = px;
    var reihe = [], schon = {};
    [8, 4, 2, 1].forEach(function (sch) { for (var i = 0; i < N; i += sch) if (!schon[i]) { schon[i] = 1; reihe.push(i); } });
    if (!schon[N - 1]) reihe.splice(1, 0, N - 1); else { reihe.splice(reihe.indexOf(N - 1), 1); reihe.splice(1, 0, N - 1); }
    var holen = function (i) {
      var alsBild = function () {
        return new Promise(function (ok) { var im = new Image(); im.onload = function () { ok(im); }; im.onerror = function () { ok(null); }; im.src = url(i); })
          .then(function (im) { return im && im.decode ? im.decode().then(function () { return im; }, function () { return im; }) : im; });
      };
      if (!window.createImageBitmap || !window.fetch) return alsBild();
      return fetch(url(i)).then(function (r) { if (!r.ok) throw r; return r.blob(); })
        .then(function (b) { return createImageBitmap(b, { resizeWidth: px, resizeHeight: px, resizeQuality: "high" }).catch(function () { return createImageBitmap(b); }); })
        .catch(alsBild);
    };
    var pos = 0;
    var weiter = function () {
      if (pos >= reihe.length) return;
      var i = reihe[pos++];
      holen(i).then(function (b) { if (b) { vorrat[i] = b; gemalt = null; anstossen(); } weiter(); });
    };
    for (var k = 0; k < 4; k++) weiter();
  };
  // nächstes geladenes Bild unter und über f; dazwischen weich überblenden
  var malen = function (f) {
    var a = Math.floor(f), b = Math.ceil(f);
    while (a > 0 && !vorrat[a]) a--;
    while (b < N - 1 && !vorrat[b]) b++;
    if (!vorrat[a] && vorrat[b]) a = b;
    if (!vorrat[b]) b = a;
    if (!vorrat[a]) return false;
    var r = b > a ? (f - a) / (b - a) : 0, key = a + ":" + b + ":" + Math.round(r * 16);
    if (key === gemalt) return true;
    ctx.clearRect(0, 0, px, px);
    ctx.drawImage(vorrat[a], 0, 0, px, px);
    if (r > 0.03 && b !== a) { ctx.globalAlpha = r; ctx.drawImage(vorrat[b], 0, 0, px, px); ctx.globalAlpha = 1; }
    gemalt = key;
    return true;
  };

  var letzte = performance.now(), laeuft = false, fs = -1, angekommen = null, istRaus = null;
  var zeichnen = function (jetzt) {
    if (!m && !messen()) return false;
    var y = scrollY, f = klemme(y / m.ende);
    // weich nachlaufen (Zeitkonstante etwa 110 ms, unabhängig von der Bildrate)
    var dt = Math.min(64, jetzt - letzte); letzte = jetzt;
    if (fs < 0) fs = f; else fs += (f - fs) * (1 - Math.exp(-dt / 110));
    if (Math.abs(f - fs) < 0.0004) fs = f;
    var ys = fs * m.ende;                                    // Scrollstellung in Pixeln, wie sie der Flug gerade sieht
    var stationLaeuft = station ? station.tick(jetzt, ys > 0.5) : false;
    var yA = HEB * DA * m.ende;                              // bis hier kommt der Chip aus dem Fach
    var uA = klemme(ys / yA);
    if (station) station.heben(uA);
    var fl = klemme((ys - yA) / (DA * m.ende - yA));        // bei 86 % sitzt der Chip genau auf dem Ziel
    var g = inOut(fl);
    var x = mix(m.ax, m.zx, g);
    var yy = mix(m.ay, m.zy, mix(fl, g, 0.4)) - Math.min(fs, 1) * m.ende;
    var s = mix(m.as, m.zs, g) * (1 + NAEHER * Math.sin(Math.PI * g));
    var gut = malen(fl * (N - 1));
    var k = s / GROSS;
    flieger.style.transform = "translate3d(" + (x - s / 2).toFixed(2) + "px," + (yy - s / 2).toFixed(2) + "px,0) scale(" + k.toFixed(4) + ")";
    // erst tauschen, wenn der Flug wirklich am Ziel ist (nicht, solange er noch nachläuft)
    var da = fs >= DA && f >= DA && gut;
    if (da !== angekommen) { angekommen = da; akt.style.setProperty("--kn-da", da ? "1" : "0"); }
    // der Flieger ist nur zwischen Fach und Ziel zu sehen; vorher zeigt den Chip die Station
    var zeigen = uA >= 1 && !da && gut;
    if (zeigen !== istRaus) {
      istRaus = zeigen;
      if (station) station.raus(zeigen);
      flieger.style.visibility = zeigen ? "visible" : "hidden"; wurzel.classList.toggle("chipflug-an", zeigen);
    }
    bild.style.setProperty("--unscharf", weich(klemme((fs - 0.7) / 0.16)).toFixed(3));
    return fs !== f || stationLaeuft;
  };
  var schleife = function (jetzt) {
    if (zeichnen(jetzt) && !document.hidden) requestAnimationFrame(schleife); else laeuft = false;
  };
  var anstossen = function () { if (!laeuft) { laeuft = true; letzte = performance.now(); requestAnimationFrame(schleife); } };
  addEventListener("scroll", anstossen, { passive: true });
  addEventListener("resize", function () { var alt = GROSS; m = null; messen(); if (GROSS > alt * 1.15) { gemalt = null; vorrat = []; laden(); } anstossen(); });
  addEventListener("load", function () { m = null; messen(); anstossen(); });
  document.addEventListener("visibilitychange", anstossen);
  if (messen()) laden(); else addEventListener("load", function () { if (!px) { messen(); laden(); } });
  anstossen();
})();
