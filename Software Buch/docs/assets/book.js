// Software-Buch: Liftplan (Kapitelliste als Linie), Abschnitte im Kopf, helle und dunkle Ansicht.
// Reihenfolge nach dem Weg des Signals: Chip, Gateway, Server, Automat. Kapitel ohne datei sind geplant.
const KAPITEL = [
  { teil: "Einstieg", nr: "", titel: "Die Software in 5 Minuten", datei: "kapitel-kurz.html" },
  { teil: "Grundlagen", nr: 1, titel: "Die Bausteine und wo sie laufen", datei: "kapitel-01.html" },
  { teil: "Grundlagen", nr: 2, titel: "Ein Protokoll, zwei Sprachen", datei: "kapitel-02.html" },
  { teil: "Chip", nr: 3, titel: "Aufbau der Firmware", datei: "kapitel-03.html" },
  { teil: "Chip", nr: 4, titel: "Knopf, Notruf und Anzeige", datei: "kapitel-04.html" },
  { teil: "Chip", nr: 5, titel: "Funk, GPS und Strecke", datei: "kapitel-05.html" },
  { teil: "Chip", nr: 6, titel: "Speicher, Schlüssel und Einrichten", datei: "kapitel-06.html" },
  { teil: "Gateway", nr: 7, titel: "Die Gateway-Firmware", datei: "kapitel-07.html" },
  { teil: "Server", nr: 8, titel: "Aufbau des Servers", datei: "kapitel-08.html" },
  { teil: "Server", nr: 9, titel: "Vom Paket zum Alarm", datei: "kapitel-09.html" },
  { teil: "Server", nr: 10, titel: "Datenbank und Spur", datei: "kapitel-10.html" },
  { teil: "Server", nr: 11, titel: "Rollen und Schnittstellen", datei: "kapitel-11.html" },
  { teil: "Automat", nr: 12, titel: "Die Automat-Software", datei: "kapitel-12.html" },
  { teil: "Prüfen", nr: 13, titel: "Tests am PC", datei: "kapitel-13.html" },
  { teil: "Prüfen", nr: 14, titel: "Testgelände und Simulator", datei: "kapitel-14.html" },
  { teil: "Betrieb", nr: 15, titel: "Bauen, Aufspielen, Ausrollen", datei: "kapitel-15.html" },
  { teil: "Nachschlagen", nr: "", titel: "Entscheidungen und offene Punkte", datei: "kapitel-entscheidungen.html" },
  { teil: "Nachschlagen", nr: "", titel: "Dateien und Begriffe", datei: "kapitel-dateien.html" },
  { teil: "Nachschlagen", nr: "", titel: "Musterseite", datei: "kapitel-muster.html" },
];
// Für spätere Kapitel-Skripte, wie im Netzwerk-Buch.
const SVG_NS = "http://www.w3.org/2000/svg";
const ohneBewegung = matchMedia("(prefers-reduced-motion: reduce)");
const schmal = matchMedia("(max-width: 900px)");
const seite = location.pathname.split("/").pop() || "index.html";

const SONNE = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.5"/><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></svg>';
const MOND = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/></svg>';

function baueThemaKnopf(ziel) {
  if (!ziel) return;
  const knopf = document.createElement("button");
  knopf.type = "button";
  knopf.className = "thema";
  const zeige = () => {
    const dunkel = document.documentElement.dataset.thema === "dunkel";
    knopf.innerHTML = dunkel ? SONNE + "<span>Hell</span>" : MOND + "<span>Dunkel</span>";
    knopf.setAttribute("aria-label", dunkel ? "Helle Ansicht einschalten" : "Dunkle Ansicht einschalten");
  };
  knopf.addEventListener("click", () => {
    const neu = document.documentElement.dataset.thema === "dunkel" ? "hell" : "dunkel";
    document.documentElement.dataset.thema = neu;
    try { localStorage.setItem("thema", neu); } catch {}
    zeige();
  });
  zeige();
  ziel.append(knopf);
}

// Ein Teil ist gebaut, sobald eines seiner Kapitel geschrieben ist.
const teile = [];
for (const k of KAPITEL) {
  let t = teile.find((x) => x.name === k.teil);
  if (!t) teile.push((t = { name: k.teil, kapitel: [] }));
  t.kapitel.push(k);
}
const gebaut = (t) => t.kapitel.some((k) => k.datei);

function baueLiftplan() {
  const ol = document.querySelector(".liftplan .linie");
  if (!ol) return;
  const details = document.querySelector(".liftplan details");
  const passeAn = () => { details.open = !schmal.matches; };
  passeAn();
  schmal.addEventListener("change", passeAn);
  for (const t of teile) {
    const li = document.createElement("li");
    li.className = "teil" + (gebaut(t) ? "" : " geplant");
    li.textContent = t.name;
    ol.append(li);
    for (const k of t.kapitel) {
      const kli = document.createElement("li");
      if (!k.datei) kli.classList.add("geplant");
      if (k.nr) {
        const nr = document.createElement("span");
        nr.className = "nr";
        nr.textContent = k.nr;
        kli.append(nr);
      }
      if (k.datei) {
        const a = document.createElement("a");
        a.href = k.datei;
        a.textContent = k.titel;
        if (k.datei === seite) { kli.classList.add("aktiv"); a.setAttribute("aria-current", "page"); }
        kli.append(a);
      } else {
        kli.append(k.titel);
        kli.title = "Noch nicht geschrieben";
      }
      ol.append(kli);
    }
  }
}

function baueAbschnitte() {
  const ol = document.querySelector(".auf-der-seite ol");
  if (!ol) return;
  const abschnitte = [...document.querySelectorAll("article h2[id]")];
  const links = abschnitte.map((h) => {
    const li = document.createElement("li");
    const a = document.createElement("a");
    a.href = "#" + h.id;
    a.textContent = h.dataset.kurz || h.textContent;
    li.append(a);
    ol.append(li);
    return a;
  });
  const markiere = () => {
    let aktiv = -1;
    abschnitte.forEach((h, i) => { if (h.getBoundingClientRect().top < 140) aktiv = i; });
    links.forEach((a, i) => a.classList.toggle("aktiv", i === aktiv));
  };
  addEventListener("scroll", markiere, { passive: true });
  markiere();
}

// Startseite: Teile durchzählen, damit die Linie Station für Station erscheint.
function zaehleStationen() {
  const plan = document.querySelector(".linienplan");
  if (!plan) return;
  [...plan.children].forEach((li, i) => li.style.setProperty("--i", i));
  plan.style.setProperty("--teile", plan.children.length);
}

document.documentElement.classList.add("js");
baueLiftplan();
baueThemaKnopf(document.querySelector(".liftplan-oben") || document.querySelector(".start-kopf"));
baueAbschnitte();
zaehleStationen();
