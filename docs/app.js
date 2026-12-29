"use strict";

const STATES = {
  AC: "Acre", AL: "Alagoas", AM: "Amazonas", AP: "Amapá", BA: "Bahia", CE: "Ceará", DF: "Distrito Federal",
  ES: "Espírito Santo", GO: "Goiás", MA: "Maranhão", MG: "Minas Gerais", MS: "Mato Grosso do Sul",
  MT: "Mato Grosso", PA: "Pará", PB: "Paraíba", PE: "Pernambuco", PI: "Piauí", PR: "Paraná",
  RJ: "Rio de Janeiro", RN: "Rio Grande do Norte", RO: "Rondônia", RR: "Roraima", RS: "Rio Grande do Sul",
  SC: "Santa Catarina", SE: "Sergipe", SP: "São Paulo", TO: "Tocantins",
};
// Rough position of each state: [column, row]
const PLACE = {
  RR: [1, 0], AP: [3, 0], AM: [1, 1], PA: [2, 1], MA: [3, 1], CE: [4, 1], RN: [5, 1],
  AC: [0, 2], RO: [1, 2], TO: [2, 2], PI: [3, 2], PE: [4, 2], PB: [5, 2],
  MT: [1, 3], DF: [2, 3], BA: [3, 3], SE: [4, 3], AL: [5, 3],
  MS: [1, 4], GO: [2, 4], MG: [3, 4], ES: [4, 4], PR: [2, 5], SP: [3, 5], RJ: [4, 5], SC: [2, 6], RS: [2, 7],
};
const ARRIVAL = ["8+ days early", "1-7 days early", "On the day", "1-3 days late", "4-7 days late", "8+ days late"];
const FEW = 30;   // below this many orders a percentage says little

const $ = (id) => document.getElementById(id);
const num = (n) => Math.round(n).toLocaleString("en-US");
const pct = (a, b) => (b ? (100 * a) / b : 0);
const one = (n) => n.toFixed(1);
const sum = (rows, key) => rows.reduce((total, row) => total + (row[key] || 0), 0);
const monthName = (m) => new Date(m + "-15").toLocaleDateString("en-GB", { month: "short", year: "numeric" });
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);

let data;
let state = "";

const pick = (rows) => (state ? rows.filter((r) => r.state === state) : rows);
const where = () => (state ? `in ${STATES[state]}` : "in Brazil");
const tip = (text) => `data-tip="${esc(text)}" tabindex="0" role="img" aria-label="${esc(text)}"`;

function table(head, rows) {
  const cells = (tag, row) => row.map((c) => `<${tag}>${esc(c)}</${tag}>`).join("");
  return `<details><summary>Show the numbers</summary><div class="scroll"><table><thead><tr>${cells("th", head)}</tr></thead>
    <tbody>${rows.map((r) => `<tr>${cells("td", r)}</tr>`).join("")}</tbody></table></div></details>`;
}

// A bar with its far end rounded and its base square.
function column(x, y, w, h, fill) {
  const r = Math.min(4, h, w / 2);
  return `<path fill="${fill}" d="M${x},${y + h}V${y + r}q0,${-r} ${r},${-r}h${w - 2 * r}q${r},0 ${r},${r}V${y + h}z"/>`;
}
function row(x, y, w, h, fill) {
  const r = Math.min(4, w, h / 2);
  return `<path fill="${fill}" d="M${x},${y}h${w - r}q${r},0 ${r},${r}v${h - 2 * r}q0,${r} ${-r},${r}H${x}z"/>`;
}

function columns(items, { width, height, max, ticks, unit = "%", every = 1 }) {
  const left = 40, bottom = 26, top = 18, plot = height - bottom - top;
  const slot = (width - left) / items.length, w = Math.min(24, slot * 0.68);
  const y = (v) => top + plot * (1 - v / max);
  const best = Math.max(...items.filter((i) => !i.few).map((i) => i.value));
  return `<svg viewBox="0 0 ${width} ${height}">` + ticks.map((t) =>
    `<line x1="${left}" x2="${width}" y1="${y(t)}" y2="${y(t)}" stroke="var(--line)"/>
     <text x="${left - 8}" y="${y(t) + 5}" text-anchor="end">${t}${unit}</text>`).join("") +
    items.map((item, i) => {
      const mid = left + slot * (i + 0.5);
      return `<g ${tip(item.tip)}><rect class="hit" x="${mid - slot / 2}" y="${top}" width="${slot}" height="${plot}"/>` +
        (item.value && !item.few ? column(mid - w / 2, y(item.value), w, y(0) - y(item.value), item.fill) : "") +
        (item.label || (item.value === best && best > 0) ? `<text class="v" x="${mid}" y="${y(item.value) - 6}" text-anchor="middle">${item.value.toFixed(item.label ? 0 : 1)}${unit}</text>` : "") +
        `</g>` + (i % every === 0 ? `<text x="${mid}" y="${height - 6}" text-anchor="middle">${item.name}</text>` : "");
    }).join("") + `</svg>`;
}

function whenAndWhere(width) {
  const rows = pick(data.months), orders = sum(rows, "orders"), late = sum(rows, "late");
  const months = [...new Set(data.months.map((r) => r.month))].map((m) => {
    const r = rows.filter((x) => x.month === m), n = sum(r, "orders"), l = sum(r, "late");
    return { month: m, n, l, value: pct(l, n), few: n < FEW, fill: "var(--late)",
      name: width < 500 ? m.slice(5) : monthName(m).slice(0, 3) + (m.endsWith("-01") ? " " + m.slice(2, 4) : ""),
      tip: `${monthName(m)}\n${n < FEW ? `Only ${n} orders` : one(pct(l, n)) + "% late"}\n${num(l)} of ${num(n)} orders` };
  });
  const top = Math.max(...months.filter((m) => !m.few).map((m) => m.value), 5);
  const step = top > 40 ? 20 : top > 20 ? 10 : 5, max = Math.ceil(top / step) * step;
  const worst = months.filter((m) => !m.few).sort((a, b) => b.value - a.value)[0];

  const byState = Object.keys(STATES).map((s) => {
    const r = data.months.filter((x) => x.state === s);
    return { s, n: sum(r, "orders"), l: sum(r, "late") };
  }).sort((a, b) => b.l - a.l);
  const all = { n: sum(byState, "n"), l: sum(byState, "l") }, rio = byState.find((r) => r.s === "RJ");
  const shade = (v) => `color-mix(in oklab, var(--late) ${Math.round(Math.min(1, v / 20) * 92 + 6)}%, white)`;
  const size = 56;
  const map = `<svg viewBox="0 0 ${size * 6} ${size * 8}" style="max-width:${size * 6}px">` + byState.map(({ s, n, l }) => {
    const [c, r] = PLACE[s], v = pct(l, n), few = n < 100;
    return `<g class="tile" data-state="${s}" data-tip="${esc(`${STATES[s]}\n${one(v)}% late\n${num(l)} of ${num(n)} orders${few ? "\nToo few to judge" : ""}`)}" tabindex="0" role="button" aria-pressed="${s === state}" aria-label="${STATES[s]}, ${one(v)}% late">
      <rect x="${c * size + 1}" y="${r * size + 1}" width="${size - 2}" height="${size - 2}" rx="3" fill="${few ? "#eef1f4" : shade(v)}" ${s === state ? 'stroke="var(--ink)" stroke-width="3"' : ""}/>
      <text class="${!few && v > 15 ? "w" : "v"}" x="${(c + 0.5) * size}" y="${(r + 0.5) * size - 1}" text-anchor="middle">${s}</text>
      <text class="${!few && v > 15 ? "w" : ""}" style="font-weight:400" x="${(c + 0.5) * size}" y="${(r + 0.5) * size + 15}" text-anchor="middle">${few ? "–" : v.toFixed(0) + "%"}</text></g>`;
  }).join("") + `</svg>`;

  return `<p class="lead">${num(late)} of ${num(orders)} orders ${where()} arrived late: ${one(pct(late, orders))}%.
      ${worst ? `The worst month was ${monthName(worst.month)}, at ${one(worst.value)}%.` : ""}</p>
    <section><h2>Share of orders that arrived late</h2>
      <p class="note">By the month the order was placed.${months.some((m) => m.few) ? ` Months with fewer than ${FEW} orders are left blank.` : ""}</p>
      ${columns(months, { width, height: width < 500 ? 220 : 270, max, ticks: Array.from({ length: max / step + 1 }, (_, i) => i * step), every: width < 500 ? 3 : 1 })}
      ${table(["Month", "Orders", "Late", "Late %"], months.map((m) => [monthName(m.month), num(m.n), num(m.l), one(m.value)]))}</section>
    <div class="cols"><section><h2>Late rate by customer state</h2>
      <p class="note">Each square is a state, placed roughly where it is in Brazil. Pick one to filter every page. Grey: under 100 orders.</p>${map}</section>
    <section><h2>Where most late orders go</h2>
      <p class="note">Rio de Janeiro gets ${pct(rio.n, all.n).toFixed(0)}% of all orders but ${pct(rio.l, all.l).toFixed(0)}% of the late ones.</p>
      <div class="scroll"><table><thead><tr><th>State</th><th>Late orders</th><th>Late %</th></tr></thead><tbody>
      ${byState.slice(0, 8).map((r) => `<tr><td>${STATES[r.s]}</td><td>${num(r.l)}</td><td>${one(pct(r.l, r.n))}</td></tr>`).join("")}</tbody></table></div></section></div>`;
}

function whoLosesTime(width) {
  const rows = pick(data.months);
  const lateN = sum(rows, "s_ok_late") + sum(rows, "s_slow_late");
  const okN = sum(rows, "s_ok") + sum(rows, "s_slow") - lateN;
  const trip = (kind, n) => ({ n, seller: sum(rows, `${kind}_seller_days`) / n, carrier: sum(rows, `${kind}_carrier_days`) / n, promise: sum(rows, `${kind}_promised_days`) / n });
  const trips = [["On-time orders", trip("ok", okN)], ["Late orders", trip("late", lateN)]].filter(([, t]) => t.n >= FEW);
  const scaleMax = Math.max(...trips.map(([, t]) => Math.max(t.seller + t.carrier, t.promise))) * 1.04;
  const x = (d) => (d / scaleMax) * width, step = scaleMax > 24 ? 10 : 5;
  const ticks = Array.from({ length: Math.floor(scaleMax / step) + 1 }, (_, i) => i * step);
  const journey = `<svg viewBox="0 0 ${width} ${trips.length * 84 + 24}">` + ticks.map((t) =>
    `<line x1="${x(t)}" x2="${x(t)}" y1="0" y2="${trips.length * 84}" stroke="var(--line)"/><text x="${x(t)}" y="${trips.length * 84 + 18}" ${t ? 'text-anchor="middle"' : ""}>${t ? t : "0 days"}</text>`).join("") +
    trips.map(([name, t], i) => {
      const y = i * 84 + 32, p = x(t.promise), right = p > width * 0.75;
      return `<text class="v" x="0" y="${y - 12}">${name}</text>
        <g ${tip(`${name}\n${one(t.seller)} days with the seller`)}><rect x="0" y="${y}" width="${Math.max(0, x(t.seller) - 1)}" height="24" fill="var(--seller)"/></g>
        <g ${tip(`${name}\n${one(t.carrier)} days with the carrier`)}>${row(x(t.seller) + 1, y, x(t.carrier) - 1, 24, "var(--carrier)")}</g>
        <line x1="${p}" x2="${p}" y1="${y - 8}" y2="${y + 32}" stroke="var(--ink)" stroke-width="2"/>
        <text x="${p + (right ? -6 : 6)}" y="${y - 6}" text-anchor="${right ? "end" : "start"}">promised: ${one(t.promise)}</text>`;
    }).join("") + `</svg>`;

  const okLate = sum(rows, "s_ok_late"), slowLate = sum(rows, "s_slow_late"), share = pct(okLate, lateN);
  const cut = (width * share) / 100;
  const split = `<svg viewBox="0 0 ${width} 28">
    <g ${tip(`Seller shipped on time\n${num(okLate)} late orders, ${one(share)}%`)}><rect width="${Math.max(0, cut - 1)}" height="28" rx="4" fill="var(--carrier)"/>${share > 10 ? `<text class="w" x="10" y="19">${share.toFixed(0)}%</text>` : ""}</g>
    <g ${tip(`Seller shipped late\n${num(slowLate)} late orders, ${one(100 - share)}%`)}><rect x="${cut + 1}" width="${Math.max(0, width - cut - 1)}" height="28" rx="4" fill="var(--seller)"/>${share < 90 ? `<text class="v" x="${cut + 11}" y="19">${(100 - share).toFixed(0)}%</text>` : ""}</g></svg>`;

  const s = data.sellers, label = 96, high = s[0].shipped_late;
  const sellers = `<svg viewBox="0 0 ${width} ${s.length * 30}">` + s.map((r, i) => {
    const w = (r.shipped_late / high) * (width - label - 44);
    return `<text x="0" y="${i * 30 + 17}">${r.seller}</text><g ${tip(`Seller ${r.seller} (${r.seller_state})\nShipped ${num(r.shipped_late)} of ${num(r.delivered_orders)} orders late\n${one(r.shipped_late_pct)}% of its orders`)}>${row(label, i * 30 + 3, w, 18, "var(--seller)")}<text class="v" x="${label + w + 8}" y="${i * 30 + 17}">${r.shipped_late}</text></g>`;
  }).join("") + `</svg>`;

  const enough = lateN >= FEW;
  return `<p class="lead">${enough ? `In ${share.toFixed(0)}% of late orders ${where()}, the seller had shipped on time. Late parcels spend ${trip("late", lateN).carrier.toFixed(0)} days with the carrier on average, against ${trip("ok", okN).carrier.toFixed(0)} for the rest.` : `Only ${lateN} late orders ${where()}, too few to say who loses the time.`}</p>
    <section><h2>Average trip of an order</h2><div class="key"><span><i style="background:var(--seller)"></i>With the seller</span><span><i style="background:var(--carrier)"></i>With the carrier</span></div>${journey}
      ${table(["", "Orders", "Days with seller", "Days with carrier", "Days promised"], trips.map(([n, t]) => [n, num(t.n), one(t.seller), one(t.carrier), one(t.promise)]))}</section>
    ${enough ? `<section><h2>Did the seller meet the shipping deadline?</h2><p class="note">Late orders only.</p><div class="key"><span><i style="background:var(--carrier)"></i>Yes, so the time was lost after shipping</span><span><i style="background:var(--seller)"></i>No, shipped late</span></div>${split}
      ${table(["Seller shipped", "Orders", "Arrived late", "Late %"], [["On time", num(sum(rows, "s_ok")), num(okLate), one(pct(okLate, sum(rows, "s_ok")))], ["Late", num(sum(rows, "s_slow")), num(slowLate), one(pct(slowLate, sum(rows, "s_slow")))]])}</section>` : ""}
    <section><h2>Sellers with the most late shipments</h2><p class="note">All of Brazil. ${num(data.seller_count)} sellers delivered orders, and the 50 slowest shippers account for ${data.top50_share.toFixed(0)}% of all late shipments. Names are hidden in the source.</p>${sellers}
      ${table(["Seller", "State", "Orders", "Shipped late", "Shipped late %"], s.map((r) => [r.seller, r.seller_state, num(r.delivered_orders), num(r.shipped_late), one(r.shipped_late_pct)]))}</section>`;
}

function whatItCosts(width) {
  const rows = pick(data.reviews);
  const groups = ARRIVAL.map((name, b) => {
    const r = rows.filter((x) => x.bucket === b), n = sum(r, "n"), bad = sum(r, "one_star");
    return { name: width < 500 ? ["8+ early", "1-7", "On day", "1-3", "4-7", "8+ late"][b] : name, full: name, n, bad, score: n ? sum(r, "score_sum") / n : 0,
      value: pct(bad, n), few: n < FEW, label: n >= FEW, fill: b > 2 ? "var(--late)" : "var(--quiet)",
      tip: `${name}\n${n < FEW ? `Only ${n} reviews` : `${one(pct(bad, n))}% gave one star\nAverage ${(sum(r, "score_sum") / n).toFixed(2)} of 5`}\n${num(n)} reviewed orders` };
  });
  const part = (from, to) => { const g = groups.slice(from, to); return pct(sum(g, "bad"), sum(g, "n")); };
  const lateReviews = sum(groups.slice(3), "n");

  const m = data.model.report, base = m.late_pct;
  const bars = [["No model: any order", base, "var(--quiet)"], ["Fewest days left", m.models["rule: fewest days left"].late_among_flagged_pct, "var(--quiet)"],
    ["Fewest spare days", m.models["rule: fewest spare days"].late_among_flagged_pct, "var(--quiet)"], ["Logistic regression", m.models["logistic regression"].late_among_flagged_pct, "var(--carrier)"]];
  const label = 160, high = Math.max(...bars.map((b) => b[1]));
  const lift = `<svg viewBox="0 0 ${width} ${bars.length * 34}">` + bars.map(([name, v, fill], i) => {
    const w = (v / high) * (width - label - 60);
    return `<text x="0" y="${i * 34 + 19}">${name}</text><g ${tip(`${name}\n${one(v)} of 100 checked orders were late`)}>${row(label, i * 34 + 3, w, 22, fill)}<text class="v" x="${label + w + 8}" y="${i * 34 + 19}">${one(v)}%</text></g>`;
  }).join("") + `</svg>`;
  const win = m.models["logistic regression"];

  return `<p class="lead">${lateReviews >= FEW ? `${part(3, 6).toFixed(0)}% of reviews for late orders ${where()} gave one star. For orders that came on time it was ${part(0, 3).toFixed(0)}%.` : `Only ${lateReviews} late orders with a review ${where()}, too few to compare.`}</p>
    <section><h2>One-star reviews by arrival day</h2><p class="note">Share of reviewed orders, counted from the promised day.</p>
      ${columns(groups, { width, height: 270, max: 100, ticks: [0, 25, 50, 75, 100] })}
      ${table(["Arrived", "Reviews", "One star %", "Average score"], groups.map((g) => [g.full, num(g.n), one(g.value), g.score.toFixed(2)]))}</section>
    <section><h2>Can we spot a late order while it can still be helped?</h2>
      <p class="note">All of Brazil. When the carrier takes a parcel, the model scores its risk. If staff check the riskiest one in ten, this is the share that really arrives late. Tested on ${num(m.orders)} orders from March to August 2018 that played no part in choosing the model.</p>
      ${lift}<p class="note" style="margin-top:14px">Checking those orders would have caught ${win.late_orders_caught_pct.toFixed(0)}% of all late deliveries. About three in four alerts would be false alarms, so it suits a cheap action such as a message to the customer.</p>
      ${table(["Month", "Orders", "Late %", "Late among checked %", "Late orders caught %"], data.model.by_month.map((r) => [monthName(r.month), num(r.orders), one(r.late_pct), one(r.late_among_flagged_pct), one(r.caught_pct)]))}</section>`;
}

const PAGES = { when: whenAndWhere, who: whoLosesTime, cost: whatItCosts };

function draw() {
  const id = PAGES[location.hash.slice(1)] ? location.hash.slice(1) : "when";
  const page = $("page"), open = [...page.querySelectorAll("details")].map((d) => d.open), css = getComputedStyle(page);
  page.innerHTML = PAGES[id](Math.round(page.clientWidth - parseFloat(css.paddingLeft) * 2));
  if (page.dataset.id === id) page.querySelectorAll("details").forEach((d, i) => { d.open = open[i] || false; });
  page.dataset.id = id;
  document.querySelectorAll("nav a").forEach((a) => a.hash === "#" + id ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
}

function choose(next) {
  state = next;
  $("state").value = state;
  draw();
}

function showTip(target, x, y) {
  const box = $("tip");
  box.hidden = !target;
  if (!target) return;
  box.textContent = target.dataset.tip;
  box.style.left = Math.max(8, Math.min(x + 14, innerWidth - box.offsetWidth - 8)) + "px";
  box.style.top = (y + box.offsetHeight + 24 > innerHeight ? y - box.offsetHeight - 12 : y + 16) + "px";
}

addEventListener("pointermove", (e) => showTip(e.target.closest?.("[data-tip]"), e.clientX, e.clientY));
addEventListener("focusin", (e) => {
  const t = e.target.closest("[data-tip]"), box = t?.getBoundingClientRect();
  showTip(t, box?.left, box?.bottom);
});
addEventListener("scroll", () => showTip(null), { passive: true });
$("page").addEventListener("click", (e) => {
  const tile = e.target.closest("[data-state]");
  if (tile) choose(tile.dataset.state === state ? "" : tile.dataset.state);
});
$("page").addEventListener("keydown", (e) => {
  const tile = e.target.closest("[data-state]");
  if (!tile || (e.key !== "Enter" && e.key !== " ")) return;
  e.preventDefault();
  const id = tile.dataset.state;
  choose(id === state ? "" : id);
  document.querySelector(`[data-state="${id}"]`).focus();
});
$("state").addEventListener("change", (e) => choose(e.target.value));
addEventListener("hashchange", () => { draw(); scrollTo(0, 0); });
let lastWidth = innerWidth;
addEventListener("resize", () => { if (innerWidth !== lastWidth) { lastWidth = innerWidth; draw(); } });

fetch("data.json").then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then((d) => {
  data = d;
  $("state").innerHTML = `<option value="">all of Brazil</option>` + Object.entries(STATES).sort((a, b) => a[1].localeCompare(b[1])).map(([k, v]) => `<option value="${k}">${v}</option>`).join("");
  draw();
}).catch(() => { $("page").innerHTML = "<p>The numbers did not load. Reload the page, or open it through a web server instead of as a file.</p>"; });
