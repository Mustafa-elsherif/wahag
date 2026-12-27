// The map, the months and the sheet beside it. Everything comes from flames.json.
const say = JSON.parse(document.getElementById("say").textContent);
const base = document.body.dataset.base;
const svg = document.querySelector(".map svg");
const ground = document.querySelector(".map img");
const slide = document.getElementById("month");
const shown = document.querySelector(".time output");
const sheet = document.querySelector(".sheet");
const playing = document.getElementById("play");
const NS = "http://www.w3.org/2000/svg";
const W = 1000;
let data, H, view = "egypt", chosen = null, hub = null, timer = null;

const make = (name, facts, into) => {
  const node = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(facts)) node.setAttribute(k, v);
  into?.append(node);
  return node;
};
const fill = (text, facts) => text.replace(/\{(\w+)\}/g, (_, k) => facts[k]);
const place = (lat, lon) => {
  const [w, s, e, n] = data.views[view];
  return [((lon - w) / (e - w)) * W, ((n - lat) / (n - s)) * H];
};
const monthName = (i) =>
  new Date(Date.UTC(2018, i, 15)).toLocaleDateString(say.locale, { month: "long", year: "numeric", timeZone: "UTC" });
const date = (day) =>
  new Date(`${day}T12:00:00Z`).toLocaleDateString(say.locale, { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

// Light of a flame at the chosen time: a number, 0 when it was dark, null when nobody could look.
const light = (f) => {
  const i = Number(slide.value);
  if (i > data.last) return f.year;
  for (let back = 0; back < 3; back++) if (f.months[i - back] >= 0) return f.months[i - back];
  return null;
};

function draw() {
  svg.replaceChildren(svg.querySelector("defs"));
  const zoom = view === "egypt" ? 1 : 1.75;
  const order = [...data.flames].sort((a, b) => (light(b) ?? 0) - (light(a) ?? 0));
  for (const f of order) {
    const [x, y] = place(f.lat, f.lon);
    if (x < 0 || y < 0 || x > W || y > H) continue;
    const v = light(f);
    const lit = v > 0;
    const r = lit ? (2.2 + 2.1 * Math.sqrt(v)) * zoom : 2.4 * zoom;
    if (lit) make("circle", { class: "halo", cx: x, cy: y, r: r * 2.6 }, svg);
    const dot = make("circle", { cx: x, cy: y, r, class: `dot ${lit ? f.kind : "cold"}${f === chosen ? " chosen" : ""}`, "data-id": f.id }, svg);
    make("title", {}, dot).textContent = `${f.id}, ${say.kind[f.kind]}, ${say.region[f.region]}`;
  }
  if (hub) {
    const [x, y] = place(hub.lat, hub.lon);
    const [w, , e] = data.views[view];
    const wide = (data.reach / (111.32 * Math.cos((hub.lat * Math.PI) / 180) * (e - w))) * W;
    make("circle", { class: "hub", cx: x, cy: y, r: Math.max(wide, 9) }, svg);
  }
  const i = Number(slide.value);
  shown.textContent = i > data.last ? say.year : monthName(i);
  slide.setAttribute("aria-valuetext", shown.textContent);
}

function strip(f) {
  const box = make("svg", { viewBox: `0 0 ${f.months.length * 3} 60`, class: "strip", preserveAspectRatio: "none", role: "img", "aria-label": say.history });
  const top = Math.max(...f.months, 1);
  f.months.forEach((v, i) => {
    if (v > 0) make("rect", { x: i * 3, y: 60 - Math.max(3, (56 * v) / top), width: 2.2, height: Math.max(3, (56 * v) / top) }, box);
    else if (v === 0) make("rect", { x: i * 3, y: 58, width: 2.2, height: 2, class: "none" }, box);
  });
  return box;
}

function open(f) {
  chosen = f;
  const line = (text, small) => {
    const p = document.createElement("p");
    p.textContent = text;
    if (small) p.className = "small";
    return p;
  };
  const h = document.createElement("h3");
  h.textContent = `${say.kind[f.kind]} ${f.id}`;
  const parts = [];
  if (f.picture) {
    const img = new Image(384, 384);
    img.src = `${base}pictures/places/${f.id}.webp`;
    img.alt = fill(say.photo, { day: date(f.picture) });
    parts.push(img);
  }
  parts.push(h, line(say.region[f.region]));
  parts.push(line(f.lit ? fill(say.burned, { a: f.lit, b: f.looks }) : fill(say.dark, { b: f.looks })));
  if (f.gas) parts.push(line(fill(say.gas, { gas: f.gas })), line(fill(say.power, { mw: f.mw })));
  else if (f.kind === "plant") parts.push(line(say.nogas));
  if (f.heat) parts.push(line(fill(say.heat, { k: f.heat.toLocaleString("en") })));
  parts.push(line(say.history, true), strip(f));
  if (f.picture) parts.push(line(fill(say.photo, { day: date(f.picture) }), true));
  const a = document.createElement("a");
  a.href = `https://www.google.com/maps/@${f.lat},${f.lon},900m/data=!3m1!1e3`;
  a.textContent = say.maps;
  parts.push(a);
  sheet.replaceChildren(...parts);
  draw();
}

function look(at) {
  view = at;
  ground.src = `${base}pictures/ground/${at}.webp`;
  for (const b of document.querySelectorAll(".views button")) b.setAttribute("aria-pressed", String(b.value === at));
  draw();
}

function stop() {
  clearInterval(timer);
  timer = null;
  playing.textContent = say.play;
}

svg.addEventListener("click", (event) => {
  // The nearest flame within a finger's width wins, so small ones can be touched.
  const at = new DOMPoint(event.clientX, event.clientY).matrixTransform(svg.getScreenCTM().inverse());
  const reach = 22 / svg.getScreenCTM().a;
  let best = null, near = reach;
  for (const f of data.flames) {
    const [x, y] = place(f.lat, f.lon);
    const far = Math.hypot(x - at.x, y - at.y);
    if (far < near) [best, near] = [f, far];
  }
  if (best) { hub = null; open(best); }
});
for (const b of document.querySelectorAll(".views button")) b.addEventListener("click", () => { hub = null; look(b.value); });
slide.addEventListener("input", () => { stop(); draw(); });
playing.addEventListener("click", () => {
  if (timer) return stop();
  playing.textContent = say.stop;
  if (Number(slide.value) > data.last) slide.value = 0;
  timer = setInterval(() => {
    slide.value = Number(slide.value) + 1;
    draw();
    if (Number(slide.value) > data.last) stop();
  }, 110);
  draw();
});
for (const b of document.querySelectorAll("[data-hub]"))
  b.addEventListener("click", () => {
    hub = data.hubs[Number(b.dataset.hub)];
    look(hub.view);
    open(data.flames.find((f) => f.id === hub.first));
    document.getElementById("map").scrollIntoView({ block: "start" });
  });

data = await (await fetch(`${base}flames.json`)).json();
H = W * data.shape;
svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
slide.max = data.last + 1;
slide.value = data.last + 1;
look("egypt");
open(data.flames.find((f) => f.id === data.start));
