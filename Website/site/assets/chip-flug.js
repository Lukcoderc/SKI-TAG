/* SkiTag · Chip-Seite: der Chip fliegt hinunter in „Probiere den Tag aus“ (Runde nach Feedback 151, überarbeitet).
   Es fliegt genau derselbe Chip wie unten: die 30 Renderbilder aus Blender (assets/media/chip/00 bis 29.webp, dieselben
   wie in chip-film.js). Ein festes Element (.chip-flieger) liegt am Anfang genau über dem Bild im Einstieg, fliegt beim
   Scrollen (vor und zurück) im Bogen hinunter, dreht sich dabei durch die Renderbilder (eine Drehung hin und zurück),
   kommt in der Mitte etwas näher und kippt leicht. Am Ziel liegt es genau auf dem Chip in „Probiere den Tag aus“
   (Bild 16, gleiche Größe), dann wird nur noch getauscht.

   Feedback 153 („flackert und ist nicht smooth“), darum seit dann:
   - Die Bilder werden einmal vorab dekodiert (ImageBitmap) und auf eine Leinwand gemalt. Vorher bekam ein <img> bei
     jedem Bildwechsel eine neue Quelle, und der Browser dekodierte das Bild beim Malen neu: das flackerte.
   - Die Größe ändert sich nur über transform (scale), nicht über width/height, also ohne neues Layout.
   - Der Flug folgt dem Scrollen weich nach (eigene Stellung, die der Scrollstellung nachläuft). Er rechnet auf dem
     Bildschirm nur mit dieser Stellung, darum springt er auch bei groben Mausrad-Stufen nicht.
   Bei weniger Bewegung bleibt alles still (die Klasse chipflug fehlt dann).

   Runde 160: oben steht der SkiTag-Ausleihautomat (Bildfolge aus Blender, assets/media/automat/, vorher ein Wandgerät). Sein
   Ablauf läuft beim Laden von selbst, eine Spirale dreht sich und am Ende liegt der Chip im Ausgabefach. Beim ersten Scrollen übernimmt der Flieger
   genau dort (.chip-flug-start, aus data-chip), beginnt mit demselben Drehbild wie im Fach (data-chipbild) und dreht
   sich im Flug zum Ruhebild. Vorher (Feedback 157 und 158) waren es eine Jackentasche und ein Automat.
   Ohne Flug (Handy, Tablet hochkant) läuft nur der Ablauf der Station. */
(function () {
  "use strict";
  var wurzel = document.documentElement;
  var start = document.querySelector(".chip-flug-start");
  var akt = document.getElementById("der-chip");
  var ziel = akt && akt.querySelector(".knopf__chip");
  var bild = akt && akt.querySelector(".knopf__bild");
  var klemme = function (x) { return x < 0 ? 0 : x > 1 ? 1 : x; };
  var weich = function (x) { return x * x * (3 - 2 * x); };
  // Runde 170: Rahmen der Bilder des Herausnehmens (x, y, Breite, Höhe in Pixeln des 800 × 1000-Bilds, aus
  // assets/media/automat/heben/rahmen.json) und Rahmen des Chips im letzten Bild (Anteile, wie data-chip)
  var HEBEN = [[153,600,459,319],[153,600,459,319],[153,600,459,319],[153,600,459,319],[153,600,459,361],[153,600,459,317],[153,600,461,319],[153,600,484,319],[153,600,460,319],[153,600,460,319],[153,600,465,319],[153,600,510,388],[153,599,511,391],[153,599,511,370],[153,599,510,392],[153,599,497,394],[153,599,498,394],[153,599,499,394],[153,599,499,394],[153,599,497,394],[153,599,497,394],[153,599,471,388],[153,599,508,375],[195,599,435,313],[366,600,243,311],[276,686,332,221],[278,677,333,230],[283,670,325,237],[279,661,329,252],[358,652,250,255],[356,642,252,265],[354,633,145,200],[352,623,150,207],[350,613,154,214],[348,603,158,219],[346,593,161,224],[344,583,165,230],[342,571,168,237],[341,561,170,242],[339,551,173,246],[338,542,175,250],[336,534,178,253],[335,526,179,256],[334,520,181,259],[333,516,182,259],[333,512,182,261],[332,510,183,261],[332,509,183,262]], ENDE_CHIP = [0.41877,0.51229,0.6408,0.76809], VH = "?v=1";

  /* Feedback 159: die Ausleihstation (Bildfolge auf einer Leinwand, darüber die Frontplatte als HTML). Der Ablauf hängt
     nicht mehr am Scrollen: nach dem Laden läuft er in etwa fünf Sekunden von selbst durch (Ausleihen, Anzahl, Bezahlen,
     Code, dann fällt der Chip ins Fach). Scrollt man früher, läuft er zehnmal so schnell zu Ende, damit der Chip sofort
     draußen ist. Die Frontplatte liegt über eine perspektivische Matrix (matrix3d) genau auf der Front im Bild. */
  var station = (function () {
    var fig = document.querySelector(".station");
    if (!fig) return null;
    var front = fig.querySelector(".station__front"), startEl = fig.querySelector(".station__start");
    // Runde 169: das Bild liegt in .station__innen, das breiter ist als die sichtbare Tür (Lager und Seitenwand abgeschnitten)
    var innen = fig.querySelector(".station__innen") || fig;
    var zahlen = function (n) { return (fig.getAttribute(n) || "").trim().split(/\s+/).map(Number); };
    var ecken = zahlen("data-front"), chipR = zahlen("data-chip");
    // Rahmen des Chips in Bild K der Drehfolge (assets/media/chip/09.webp, Anteile), daraus die Startstelle des Fliegers
    var CB = [0.2422, 0.1378, 0.7522, 0.8656];   // seit Runde 167 Bild 16 (Ruhebild), der Flieger startet damit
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
      if (chipR.length === 4) {
        // Runde 170: data-chip ist der Rahmen des Chips am Ende des Herausnehmens (aufrecht vor dem Automaten, wie
        // Bild 16). Die Startstelle ist ein Quadrat, in dem der Chip des Ruhebilds (CB) genau so hoch ist
        var S = (chipR[3] - chipR[1]) * h / (CB[3] - CB[1]);
        var mx = (chipR[0] + chipR[2]) / 2 * w, my = (chipR[1] + chipR[3]) / 2 * h;
        startEl.style.left = ((mx - S / 2) / w * 100).toFixed(3) + "%";
        startEl.style.top = ((my - S / 2) / h * 100).toFixed(3) + "%";
        startEl.style.width = (S / w * 100).toFixed(3) + "%";
      }
      fig.classList.add("station--bereit");
    };
    legen();
    var bw0 = fig.clientWidth;
    addEventListener("resize", function () { if (Math.abs(fig.clientWidth - bw0) > 1) { bw0 = fig.clientWidth; legen(); } });

    var ruhig = matchMedia("(prefers-reduced-motion: reduce)").matches, lw = fig.querySelector(".station__film");
    if (ruhig || !lw || !lw.getContext) {   // still: Chip im Fach (Standbild), Bildschirm zeigt den letzten Schritt
      fig.classList.add("station--an", "station--bezahlt");
      return { tick: function () { return false; }, fertig: function () { return true; }, raus: function () { return 0; }, ende: function () { return null; } };
    }
    fig.classList.add("station--spielt");
    /* Runde 170 (Luki: „sieht komplett gleich aus“): der Chip bleibt nicht im Fach liegen. Nach dem Fallen hebt er sich
       heraus, richtet sich auf und kommt zu dir, bis er aufrecht vor dem Automaten schwebt (48 Bilder aus Blender,
       dieselbe Szene, der Automat als Schattenfänger: assets/media/automat/heben/, Rahmen in HEBEN). Die Bilder liegen auf
       einer eigenen Leinwand über dem Bildschirm; darunter zeigt die Bildfolge das leere Fach. */
    var hl = fig.querySelector(".station__heber"), hc = hl && hl.getContext("2d"), NH = HEBEN.length, hBilder = [];
    var schritte = [].slice.call(fig.querySelectorAll(".station__schritt"));
    var knoepfe = [fig.querySelector('[data-tipp="0"]'), fig.querySelector('[data-tipp="1"]')];
    var c = lw.getContext("2d"), NT = 24, ORD = "assets/media/automat/", VT = "?v=3", bilder = [], leerBild = null;
    var dpr = Math.min(devicePixelRatio || 1, 2), bw = Math.min(800, Math.ceil(innen.clientWidth * dpr)), bh = Math.round(bw * 1000 / 800);
    lw.width = bw; lw.height = bh;
    if (hl) { hl.width = bw; hl.height = bh; }
    var holen = function (src, gw, gh) {
      gw = gw || bw; gh = gh || bh;
      var alsBild = function () { return new Promise(function (ok) { var im = new Image(); im.onload = function () { ok(im); }; im.onerror = function () { ok(null); }; im.src = src; }); };
      if (!window.createImageBitmap || !window.fetch) return alsBild();
      return fetch(src).then(function (r) { if (!r.ok) throw r; return r.blob(); })
        .then(function (b) { return createImageBitmap(b, { resizeWidth: gw, resizeHeight: gh, resizeQuality: "high" }).catch(function () { return createImageBitmap(b); }); })
        .catch(alsBild);
    };
    var HS = bw / 800;   // Maßstab der Heber-Bilder (Rahmen in Pixeln des 800 × 1000-Bilds)
    var adresse = function (i) { return ORD + (i < 10 ? "0" : "") + i + ".webp" + VT; };
    var reihe = []; for (var i = 0; i < NT; i++) reihe.push(i); reihe.push("leer");
    if (hc) for (i = 0; i < NH; i++) reihe.push("h" + i);
    var pos = 0, geladen = 0;
    var weiter = function () {
      if (pos >= reihe.length) return;
      var k = reihe[pos++];
      var hk = typeof k === "string" && k.charAt(0) === "h" ? +k.slice(1) : -1;
      var los = hk >= 0 ? holen(ORD + "heben/" + (hk < 10 ? "0" : "") + hk + ".webp" + VH,
        Math.max(1, Math.round(HEBEN[hk][2] * HS)), Math.max(1, Math.round(HEBEN[hk][3] * HS)))
        : holen(k === "leer" ? ORD + "leer.webp" + VT : adresse(k));
      los.then(function (b) {
        if (b) { if (hk >= 0) hBilder[hk] = b; else if (k === "leer") leerBild = b; else bilder[k] = b; }
        geladen++; hGemalt = -1; weiter();
      });
    };
    for (var n = 0; n < 4; n++) weiter();

    // Zeitplan in ms: Bildschirm an, Tipp auf „Chip ausleihen“, Tipp auf „Weiter“, Bezahlen, Code, Chip fällt
    var T = { tipp0: 1050, s1: 1350, tipp1: 2150, s2: 2450, bezahlt: 3350, s3: 3900, chip: 3700, fall: 2000, heben: 6000, hdauer: 1700, ende: 7700 };
    var t = -450, zuletzt = 0, gezeigt = null, istRaus = false, k0 = -1, hGemalt = -1, schwebt = false;
    var hebenMalen = function () {
      if (!hc) return;
      var u = klemme((t - T.heben) / T.hdauer), f = u * (NH - 1), a = Math.floor(f), b = Math.min(NH - 1, a + 1), r = f - a;
      if (t < T.heben) { a = -1; }
      var schluessel = a + ":" + Math.round(r * 24);
      if (schluessel === hGemalt) return;
      // nächstes geladenes Bild nehmen (beim ersten Durchlauf können späte Bilder noch fehlen)
      while (a >= 0 && !hBilder[a]) a--;
      hc.clearRect(0, 0, bw, bh);
      if (a < 0) { hGemalt = schluessel; return; }
      var zeig = function (i, al) { var q = HEBEN[i]; hc.globalAlpha = al; hc.drawImage(hBilder[i], q[0] * HS, q[1] * HS, q[2] * HS, q[3] * HS); };
      zeig(a, 1);
      if (r > 0.02 && hBilder[b] && b !== a) zeig(b, r);
      hc.globalAlpha = 1;
      hGemalt = schluessel;
    };
    var malen = function (b, wahl) { if (!b || wahl === gezeigt) return; c.clearRect(0, 0, bw, bh); c.drawImage(b, 0, 0, bw, bh); gezeigt = wahl; fig.classList.add("station--film"); };
    var anwenden = function () {
      fig.classList.toggle("station--an", t > 0);
      var k = t < T.s1 ? 0 : t < T.s2 ? 1 : t < T.s3 ? 2 : 3;
      if (k !== k0) { k0 = k; schritte.forEach(function (el, i) { el.classList.toggle("ist-da", i === k); el.classList.toggle("war-da", i < k); }); }
      knoepfe[0].classList.toggle("tippt", t >= T.tipp0 && t < T.s1 + 150);
      knoepfe[1].classList.toggle("tippt", t >= T.tipp1 && t < T.s2 + 150);
      fig.classList.toggle("station--zahlt", t >= T.s2 && t < T.bezahlt);
      fig.classList.toggle("station--bezahlt", t >= T.bezahlt);
      // ab dem Herausheben zeigt die Bildfolge das leere Fach, den Chip zeigt die Heber-Leinwand
      if (t >= T.heben && leerBild && hBilder[0]) malen(leerBild, "leer");
      else {
        var nr = Math.round(klemme((t - T.chip) / T.fall) * (NT - 1));
        for (var d = 0; d <= nr; d++) if (bilder[nr - d]) { malen(bilder[nr - d], nr - d); break; }
      }
      hebenMalen();
      var sw = t >= T.ende && !istRaus;
      if (sw !== schwebt) { schwebt = sw; fig.classList.toggle("station--schwebt", sw); }
    };
    return {
      // einen Schritt weiter; eilig: es wird gescrollt, dann läuft der Rest zehnmal so schnell
      tick: function (jetzt, eilig) {
        var dt = zuletzt ? Math.min(64, jetzt - zuletzt) : 0; zuletzt = jetzt;
        if (!bilder[0] && t < 0) return true;              // erst los, wenn das erste Bild da ist
        if (t < T.ende) t = Math.min(T.ende, t + dt * (eilig ? 10 : 1));
        anwenden();
        return t < T.ende || geladen < reihe.length;
      },
      fertig: function () { return t >= T.ende; },
      // der Flieger hat übernommen: Heber-Leinwand aus; gibt den Versatz des Schwebens zurück (CSS-Pixel), damit der Flug ohne Sprung beginnt
      raus: function (ja) {
        if (ja === istRaus) return 0;
        var dy = 0;
        if (ja && hl) { var mt = getComputedStyle(hl).transform; if (mt && mt !== "none") dy = new DOMMatrix(mt).m42; }
        istRaus = ja; fig.classList.toggle("station--raus", ja); anwenden(); return dy;
      },
      // letztes Bild des Herausnehmens (für den Übergang im Flieger)
      ende: function () { return hBilder[NH - 1] ? { bild: hBilder[NH - 1], rahmen: HEBEN[NH - 1], ende: ENDE_CHIP } : null; }
    };
  })();

  var aufgeben = function () {
    wurzel.classList.remove("chipflug", "chipflug-an"); if (akt) akt.style.setProperty("--kn-da", "1");
    // ohne Flug (Handy, Tablet hochkant) läuft nur der Ablauf der Station, der Chip bleibt im Fach
    if (!station) return;
    var schritt = function (jetzt) { if (station.tick(jetzt, scrollY > 2)) requestAnimationFrame(schritt); };
    requestAnimationFrame(schritt);
  };
  if (!start || !ziel || !bild || !wurzel.classList.contains("chipflug")) return aufgeben();

  var ORDNER = "assets/media/chip/", V = "?v=1", N = 30, RUHE = 16, DA = 0.86;
  // Runde 170: der Flieger beginnt dort, wo der Chip nach dem Herausnehmen schwebt, und zeigt das Ruhebild
  var KS = RUHE;
  var url = function (i) { return ORDNER + (i < 10 ? "0" : "") + i + ".webp" + V; };
  var inOut = function (x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  var mix = function (a, b, t) { return a + (b - a) * t; };

  var flieger = document.createElement("div");
  flieger.className = "chip-flieger"; flieger.setAttribute("aria-hidden", "true"); flieger.style.visibility = "hidden";
  var leinwand = document.createElement("canvas");
  var ctx = leinwand.getContext("2d");
  flieger.appendChild(leinwand); document.body.appendChild(flieger);

  var vw = 0, vh = 0, m = null, GROSS = 0;   // GROSS: Kantenlänge der Leinwand in CSS-Pixeln (größte Flugstellung)
  var messen = function () {
    vw = innerWidth; vh = innerHeight;
    var y = scrollY, a = start.getBoundingClientRect(), film = ziel.querySelector(".chip-film");
    if (!film) return false;
    var z = film.getBoundingClientRect(), b = bild.getBoundingClientRect();
    m = {
      ax: a.left + a.width / 2, ay: a.top + y + a.height / 2, as: a.width,
      zx: z.left + z.width / 2, zy: z.top + y + z.height / 2, zs: z.width,
      ende: Math.max(320, b.top + y - Math.max(70, (vh - b.height) / 2)),
    };
    m.aus = 0;   // seit Feedback 159 kommt der Chip ohne Scrollen heraus, der Flug beginnt beim ersten Pixel
    GROSS = Math.ceil(Math.max(m.as, m.zs) * 1.36);
    flieger.style.width = flieger.style.height = GROSS + "px";
    return true;
  };

  /* Bilder: einmal laden, in der gebrauchten Größe dekodieren, dann nur noch malen */
  var vorrat = [], gemalt = -1, px = 0;
  var naechstes = function (i) { for (var d = 0; d < N; d++) { if (vorrat[i - d]) return i - d; if (vorrat[i + d]) return i + d; } return -1; };
  var laden = function () {
    var dpr = Math.min(devicePixelRatio || 1, 2);
    px = Math.min(900, Math.ceil(GROSS * dpr));
    leinwand.width = leinwand.height = px;
    // zuerst das Ruhebild, dann von dort nach außen, damit der Anfang des Flugs zuerst fertig ist
    var reihe = [RUHE];
    for (var d = 1; d < N; d++) { if (RUHE + d < N) reihe.push(RUHE + d); if (RUHE - d >= 0) reihe.push(RUHE - d); }
    if (KS !== RUHE) { reihe.splice(reihe.indexOf(KS), 1); reihe.unshift(KS); }   // das Startbild zuerst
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
    // vier zugleich, damit das Dekodieren den Rest der Seite nicht aufhält
    var pos = 0;
    var weiter = function () {
      if (pos >= reihe.length) return;
      var i = reihe[pos++];
      holen(i).then(function (b) { if (b) { vorrat[i] = b; if (gemalt < 0 || Math.abs(i - soll) < Math.abs(gemalt - soll)) { gemalt = -2; anstossen(); } } weiter(); });
    };
    for (var k = 0; k < 4; k++) weiter();
  };
  var soll = KS, mischGemalt = -1;
  var CB = [0.2422, 0.1378, 0.7522, 0.8656];   // Rahmen des Chips im Ruhebild (Anteile)
  /* mi 0..1: Anteil des Ruhebilds. Am Anfang des Flugs liegt darunter das letzte Bild des Herausnehmens (gleiche Lage,
     etwas andere Perspektive), beide auf denselben Chip-Rahmen gelegt; im Flug blendet es über, ohne Durchsichtigkeit. */
  var malen = function (nr, mi) {
    var i = naechstes(nr), e = mi < 1 && station ? station.ende() : null;
    var key = e ? Math.round(mi * 40) : 99;
    if (i < 0 || (i === gemalt && key === mischGemalt)) return;
    ctx.clearRect(0, 0, px, px);
    if (e) {
      var r = e.ende, q = e.rahmen;
      var bx0 = r[0] * 800, by0 = r[1] * 1000, bx1 = r[2] * 800, by1 = r[3] * 1000;
      var sc = (CB[3] - CB[1]) * px / (by1 - by0);
      var cx = (CB[0] + CB[2]) / 2 * px, cy = (CB[1] + CB[3]) / 2 * px, mx = (bx0 + bx1) / 2, my = (by0 + by1) / 2;
      ctx.globalAlpha = Math.min(1, 2 * (1 - mi));
      ctx.drawImage(e.bild, cx + (q[0] - mx) * sc, cy + (q[1] - my) * sc, q[2] * sc, q[3] * sc);
    }
    ctx.globalAlpha = e ? Math.min(1, 2 * mi) : 1;
    ctx.drawImage(vorrat[i], 0, 0, px, px);
    ctx.globalAlpha = 1;
    gemalt = i; mischGemalt = key;
  };

  var schwebDy = 0;
  var zeit0 = performance.now(), letzte = zeit0, laeuft = false, fs = -1, angekommen = null, sichtbar = false, istRaus = null;
  var zeichnen = function (jetzt) {
    if (!m && !messen()) return false;
    var y = scrollY, f = klemme(y / m.ende);
    // weich nachlaufen (Zeitkonstante etwa 110 ms, unabhängig von der Bildrate)
    var dt = Math.min(64, jetzt - letzte); letzte = jetzt;
    if (fs < 0) fs = f; else fs += (f - fs) * (1 - Math.exp(-dt / 110));
    if (Math.abs(f - fs) < 0.0004) fs = f;
    var ys = fs * m.ende;                           // Scrollstellung in Pixeln, wie sie der Flug gerade sieht
    var gestartet = ys > 0.5;
    var stationLaeuft = station ? station.tick(jetzt, gestartet) : false;
    var draussen = !station || (station.fertig() && gestartet);   // Chip liegt im Fach und es wird gescrollt: ab hier fliegt er
    var fl = klemme((ys - m.aus) / (DA * m.ende - m.aus));   // bei 86 % sitzt der Chip genau auf dem Ziel
    var g = inOut(fl), t = (jetzt - zeit0) / 1000;
    /* Runde 167 (Luki: „nicht so komisch nach KI“): ein ruhiger Weg ohne Ausholen, ohne Überschwingen in der Größe und
       ohne Drehen durch die Bilder. Der Chip wird aus dem Fach gehoben: am Anfang liegt er quer und flach wie im Fach
       (gedreht und nach hinten gekippt), im ersten Teil des Wegs richtet er sich auf und wächst gleichmäßig auf seine
       Größe unten. */
    var yv = Math.min(fs, 1) * m.ende;
    /* Runde 170: der Chip schwebt nach dem Herausnehmen aufrecht vor dem Automaten. Beim Scrollen fliegt er von dort
       in einem weichen Bogen hinunter und wird gleichmäßig so groß wie unten; er dreht und kippt nicht. */
    var x = mix(m.ax, m.zx, g);
    var yy = mix(m.ay, m.zy, mix(fl, g, 0.4)) - yv + schwebDy * (1 - weich(klemme(fl / 0.25)));
    var s = mix(m.as, m.zs, g);
    soll = RUHE;
    malen(RUHE, weich(klemme(fl / 0.3)));
    var k = s / GROSS;
    flieger.style.transform = "translate3d(" + (x - s / 2).toFixed(2) + "px," + (yy - s / 2).toFixed(2) + "px,0) scale(" + k.toFixed(4) + ")";
    flieger.style.setProperty("--schatten", (weich(klemme(fl / 0.2)) * (1 - g) * 0.4).toFixed(2));
    // erst tauschen, wenn der Flug wirklich am Ziel ist (nicht, solange er noch nachläuft)
    var da = fs >= DA && f >= DA && gemalt >= 0;
    if (da !== angekommen) { angekommen = da; akt.style.setProperty("--kn-da", da ? "1" : "0"); }
    // der Flieger ist nur zwischen Tasche und Ziel zu sehen; solange der Chip in der Tasche steckt, zeigt ihn die Bildfolge
    var zeigen = draussen && !da && gemalt >= 0;
    if (zeigen !== istRaus) {
      istRaus = zeigen;
      if (station) { var dy = station.raus(zeigen); if (zeigen && fl < 0.02) schwebDy = dy; }
      if (zeigen) { mischGemalt = -1; malen(RUHE, weich(klemme(fl / 0.3))); }
      flieger.style.visibility = zeigen ? "visible" : "hidden"; wurzel.classList.toggle("chipflug-an", zeigen);
    }
    sichtbar = !station || station.fertig();
    bild.style.setProperty("--unscharf", weich(klemme((fs - 0.7) / 0.16)).toFixed(3));
    return fs !== f || !sichtbar || stationLaeuft;                    // weiterlaufen, solange er nachläuft oder noch nicht übernommen hat
  };
  var schleife = function (jetzt) {
    if (zeichnen(jetzt) && !document.hidden) requestAnimationFrame(schleife); else laeuft = false;
  };
  var anstossen = function () { if (!laeuft) { laeuft = true; letzte = performance.now(); requestAnimationFrame(schleife); } };
  addEventListener("scroll", anstossen, { passive: true });
  addEventListener("resize", function () { var alt = GROSS; m = null; messen(); if (GROSS > alt * 1.15) { gemalt = -1; vorrat = []; laden(); } anstossen(); });
  addEventListener("load", function () { m = null; messen(); anstossen(); });
  document.addEventListener("visibilitychange", anstossen);
  if (messen()) laden(); else addEventListener("load", function () { if (!px) laden(); });
  anstossen();
})();
