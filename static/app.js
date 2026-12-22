"use strict";

const FIELDS = [
  ["company", "Company", "text"], ["state", "Work state", "text"],
  ["ctc", "CTC (per year)", "number"], ["basic", "Basic", "number"],
  ["hra", "HRA", "number"], ["special", "Special allowance", "number"],
  ["other_fixed", "Other fixed pay", "number"], ["variable", "Variable pay (target)", "number"],
  ["joining_bonus", "Joining bonus", "number"], ["clawback_months", "Bonus clawback (months)", "number"],
  ["employer_pf", "Company PF in CTC (yearly, blank = calculate)", "number"], ["gratuity_in_ctc", "Gratuity in CTC", "number"], ["insurance", "Insurance in CTC", "number"],
  ["bond_amount", "Bond amount", "number"], ["bond_months", "Bond period (months)", "number"],
  ["fee_asked", "Fee / deposit asked", "number"], ["hr_email", "HR email", "text"],
  ["employer_pf_in_ctc", "Company PF is inside CTC", "check"],
  ["joining_bonus_in_ctc", "Joining bonus is inside CTC", "check"],
  ["pf_capped", "PF on Rs 25,000 ceiling", "check"],
  ["interview_held", "I had a real interview", "check"],
];

const state = { samples: [], picks: ["nimbus", "kaveri"], offers: [], results: [], months: [12, 12] };

function inr(x) {
  const n = Math.round(x);
  return "Rs " + n.toLocaleString("en-IN");
}

async function api(path, body) {
  const opt = body instanceof FormData ? { method: "POST", body }
    : body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {};
  const r = await fetch(path, opt);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}

function sampleFields(key) {
  const s = state.samples.find(s => s.key === key);
  return s ? structuredClone(s.fields) : {};
}

async function run() {
  const data = await api("/api/analyse", { offers: state.offers });
  state.results = data.results;
  renderVerdict(data.compare);
  state.results.forEach((r, i) => renderOffer(i, r));
}

function renderVerdict(lines) {
  const el = document.getElementById("verdict");
  const r = state.results;
  const fakes = r.filter(x => x.flags.some(f => f.level === "red" && ["fee", "free_email", "no_interview"].includes(f.rule)));
  let html = "";
  fakes.forEach(x => { html += `<p style="color:var(--red)"><b style="color:var(--red)">${x.offer.company || "One offer"}</b> looks like a fake offer. Its salary numbers mean nothing. Do not pay anything.</p>`; });
  if (r.length >= 2 && !fakes.length) {
    const [a, b] = r;
    const na = a.offer.company || "Offer A", nb = b.offer.company || "Offer B";
    const diff = a.monthly_inhand - b.monthly_inhand;
    const hi = diff >= 0 ? na : nb;
    const ctcDiff = a.ctc - b.ctc;
    if (ctcDiff && Math.sign(ctcDiff) === Math.sign(diff || 1) && Math.abs(diff) < Math.abs(ctcDiff) / 12) {
      html += `<p><b>${hi}</b>'s CTC is <b>${inr(Math.abs(ctcDiff))}</b> higher, but it pays only <b>${inr(Math.abs(diff))}</b> more in a normal month.</p>`;
    } else {
      html += `<p><b>${hi}</b> pays <b>${inr(Math.abs(diff))}</b> more in a normal month.</p>`;
    }
    html += `<p>First-year cash: ${na} ${inr(a.year1_cash)} · ${nb} ${inr(b.year1_cash)}.</p>`;
    r.forEach(x => {
      const row = x.exit[state.months[r.indexOf(x)] - 1];
      if (row && row.exit_cost) html += `<p>Leave ${x.offer.company || "it"} after ${row.month} months and you may owe up to <b style="color:var(--red)">${inr(row.exit_cost)}</b>.</p>`;
    });
  }
  el.classList.toggle("bad", fakes.length > 0);
  el.innerHTML = html || (lines || []).map(l => `<p>${l}</p>`).join("");
}

function card(i) { return document.querySelectorAll(".offer")[i]; }

function buildCards() {
  const host = document.getElementById("offers");
  host.innerHTML = "";
  const tpl = document.getElementById("offer-tpl");
  state.picks.forEach((pick, i) => {
    const node = tpl.content.firstElementChild.cloneNode(true);
    const sel = node.querySelector(".pick");
    state.samples.forEach(s => sel.add(new Option(s.title, s.key)));
    sel.add(new Option("My own offer letter (PDF or text)", "own"));
    sel.value = pick;
    sel.addEventListener("change", () => onPick(i, sel.value));
    node.querySelector(".read").addEventListener("click", () => readOwn(i));
    const slider = node.querySelector(".slider");
    slider.addEventListener("input", () => { state.months[i] = +slider.value; renderOffer(i, state.results[i]); renderVerdict(); });
    host.appendChild(node);
  });
}

async function onPick(i, key) {
  const c = card(i);
  c.querySelector(".own").hidden = key !== "own";
  if (key === "own") return;
  state.offers[i] = sampleFields(key);
  await run();
}

async function readOwn(i) {
  const c = card(i);
  const err = c.querySelector(".err");
  err.hidden = true;
  try {
    const file = c.querySelector(".pdf").files[0];
    const text = c.querySelector(".paste").value.trim();
    let parsed;
    if (file) {
      const fd = new FormData();
      fd.append("file", file);
      parsed = await api("/api/parse-pdf", fd);
    } else if (text) {
      parsed = await api("/api/parse-text", { text });
    } else {
      throw new Error("Choose a PDF or paste the letter text.");
    }
    state.offers[i] = parsed.fields;
    let note = c.querySelector(".readnote");
    if (!note) {
      note = document.createElement("p");
      note.className = "readnote";
      err.after(note);
    }
    const rej = (parsed.ai_rejected || []).length;
    note.textContent = parsed.reader === "ai"
      ? "Read by AI (Adaption). Every rupee figure was checked against your letter" +
        (rej ? `; ${rej} figure${rej > 1 ? "s" : ""} not found in the letter ${rej > 1 ? "were" : "was"} dropped.` : ".") +
        " Check the fields below."
      : (parsed.ai_error || "Read by the built-in reader.") + " Check the fields below.";
    await run();
    c.querySelector(".fields").open = true;
  } catch (e) {
    err.textContent = e.message;
    err.hidden = false;
  }
}

function renderOffer(i, r) {
  const c = card(i);
  const o = r.offer, a = r.annual, nip = r.not_in_pocket;
  c.querySelector(".cname").textContent = (o.company || "Offer") + (o.role ? " · " + o.role : "");
  c.querySelector(".inhand").textContent = inr(r.monthly_inhand);
  c.querySelector(".vs").innerHTML = r.ctc ? `CTC / 12 says <s>${inr(r.ctc_div_12)}</s>` : "";
  const isFake = r.flags.some(f => ["fee", "free_email", "no_interview"].includes(f.rule));
  c.classList.toggle("fake", isFake);
  c.querySelector(".big .lbl").textContent = isFake ? "If this offer were real (it looks fake)" : "In hand, a normal month";

  // Where the CTC goes.
  const fixedInHand = r.monthly_inhand * 12;
  const taxRegular = a.fixed - a.employee_pf - a.professional_tax - fixedInHand;
  // monthly_inhand is rounded, so taxRegular can be off by a few rupees; clamp it.
  const extraTax = Math.max(0, a.income_tax - (taxRegular < 100 ? 0 : taxRegular));
  const segs = [
    ["In your account (12 months)", fixedInHand, "--c-inhand"],
    ["Income tax", a.income_tax, "--c-tax"],
    ["Your PF", a.employee_pf, "--c-pf"],
    ["Professional tax", a.professional_tax, "--c-other"],
    ["Company PF", nip.employer_pf, "--c-epf"],
    ["Gratuity (after 5 yrs)", nip.gratuity, "--c-grat"],
    ["Variable / bonus (after tax)", a.variable_expected + (o.joining_bonus_in_ctc ? a.joining_bonus : 0) - extraTax, "--c-var"],
    ["Insurance / other", nip.insurance + nip.other_benefits, "--c-other"],
  ].filter(s => s[1] > 0.5);
  const total = segs.reduce((t, s) => t + s[1], 0) || 1;
  c.querySelector(".bar").innerHTML = segs.map(s => `<span title="${s[0]}: ${inr(s[1])}" style="width:${(100 * s[1] / total).toFixed(2)}%;background:var(${s[2]})"></span>`).join("");
  c.querySelector(".legend").innerHTML = segs.map(s => `<li><i style="background:var(${s[2]})"></i>${s[0]}: ${inr(s[1])}</li>`).join("");

  // Flags, worst first.
  const order = { red: 0, amber: 1, info: 2 };
  c.querySelector(".flags").innerHTML = r.flags.slice().sort((x, y) => order[x.level] - order[y.level])
    .map(f => `<li class="${f.level}">${f.text}${f.source ? ` <a href="${f.source}" target="_blank" rel="noopener">source</a>` : ""}</li>`).join("");

  // Leaving early.
  const m = state.months[i];
  c.querySelector(".mo").textContent = m;
  c.querySelector(".slider").value = m;
  const row = r.exit[m - 1];
  c.querySelector(".exit-txt").innerHTML = row.exit_cost
    ? `You would have earned ${inr(row.earned_so_far)} in hand, and may owe up to <b class="cost">${inr(row.exit_cost)}</b> (${[row.bond ? "bond " + inr(row.bond) : "", row.clawback ? "joining bonus back " + inr(row.clawback) : ""].filter(Boolean).join(", ")}). Net: ${inr(row.net_if_leave)}.`
    : `Nothing to pay back. You would have earned ${inr(row.earned_so_far)} in hand.`;

  c.querySelector(".hl").innerHTML = r.explain.map(l => `<li>${l}</li>`).join("");

  // Editable fields.
  const grid = c.querySelector(".grid");
  if (!grid.dataset.bound || grid.dataset.bound !== JSON.stringify(state.offers[i])) {
    grid.innerHTML = FIELDS.map(([k, label, type]) => type === "check"
      ? `<label class="chk"><input type="checkbox" data-k="${k}" ${o[k] ? "checked" : ""}>${label}</label>`
      : `<label>${label}<input type="${type}" data-k="${k}" value="${o[k] ?? ""}"></label>`).join("");
    grid.querySelectorAll("input").forEach(inp => inp.addEventListener("change", () => onEdit(i, inp)));
    grid.dataset.bound = JSON.stringify(state.offers[i]);
  }
  const chk = r.ctc_check;
  c.querySelector(".notes").textContent = [
    chk.adds_up ? "The breakup adds up to the CTC." : `The breakup adds up to ${inr(chk.parts_total)}, not the CTC.`,
    ...r.notes,
  ].join(" ");
}

let timer;
function onEdit(i, inp) {
  const k = inp.dataset.k;
  const v = inp.type === "checkbox" ? inp.checked : inp.type === "number" ? (inp.value === "" ? 0 : +inp.value) : inp.value;
  state.offers[i] = { ...state.offers[i], [k]: v };
  card(i).querySelector(".grid").dataset.bound = JSON.stringify(state.offers[i]);
  clearTimeout(timer);
  timer = setTimeout(run, 250);
}

(async function init() {
  try {
    state.samples = await api("/api/samples");
    // Links like /?a=nimbus&b=globalsoft open those samples directly.
    const q = new URLSearchParams(location.search);
    const keys = state.samples.map(s => s.key);
    ["a", "b"].forEach((p, i) => { if (keys.includes(q.get(p))) state.picks[i] = q.get(p); });
    if (q.get("m")) state.months = state.months.map(() => Math.min(36, Math.max(1, +q.get("m") || 12)));
    state.offers = state.picks.map(sampleFields);
    buildCards();
    await run();
  } catch (e) {
    document.getElementById("verdict").textContent = "Could not load: " + e.message;
  }
})();
