"use strict";

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
// Card images go through the local cache (/img) — Scryfall's CDN is slow on a cold fetch.
const img = (url, size = "normal") => url ? "/img?u=" + encodeURIComponent(url.replace("/normal/", "/" + size + "/")) : "";
const small = (url) => img(url, "small");
const artCrop = (url) => img(url, "art_crop");

const BRACKETS = [
  { n: 1, name: "Exhibition", desc: "Ultra-casual and thematic. No Game Changers, combos, extra turns, or mass land denial." },
  { n: 2, name: "Core", tag: "precon", desc: "Where modern WotC precons sit: 0 Game Changers, no mass land denial, no extra turns, no 2-card infinite combos." },
  { n: 3, name: "Upgraded", desc: "A tuned precon: up to 3 Game Changers, still no 2-card infinites or mass land denial." },
  { n: 4, name: "Optimized", desc: "High power. No restrictions beyond the ban list." },
  { n: 5, name: "cEDH", desc: "Competitive. Anything goes." },
];
const LEVELS = [
  { n: 0, name: "Safe precon", desc: "Exactly what the tuned builder picks: EDHREC staples and WotC reprint habits only." },
  { n: 1, name: "Tuned", desc: "4 engine + 2 spice cards replace the weakest theme slots." },
  { n: 2, name: "Creative", desc: "7 engine + 5 spice cards: still precon power, with real surprises." },
  { n: 3, name: "Wild brew", desc: "10 engine + 8 spice cards. The skeleton holds; the theme slots go off-script." },
];
const MODES = [
  { id: "precon", name: "Precon", small: "instant", desc: "Build it the way Wizards would ship it: EDHREC staples and reprint habits, then optional creative swaps." },
  { id: "design", name: "Design from the commander", small: "Claude · ~8–10 min", desc: "Claude reads the commander first (rules text, art, story), then finds, scores and compares cards for its identity on a proven skeleton." },
];
const DESIGN_STAGES = [
  ["identity", "Reading the commander: rules text, art and story"],
  ["discovery", "Finding candidates through up to seven pipelines"],
  ["scoring", "Scoring candidates on mechanics, theme, experience and role"],
  ["assembly", "Assembling the draft on the precon skeleton"],
  ["curation", "Comparing cards for each job and writing the reasons"],
];
const PLAYTEST_STAGES = [
  ["playtest-baseline", "Playing 1,000 games against WotC precons (simulated)"],
  ["playtest-round", "Finding holes and trying flavor-first swaps"],
  ["playtest-confirm", "Confirming swaps on fresh games"],
  ["playtest-report", "The report games (simulated)"],
];
const COMBO_TAGS = { E: "Exhibition", C: "Core", O: "Oddball", P: "Powerful", S: "Spicy", R: "Ruthless", B: "banned card" };  // Commander Spellbook's bracket tags
const CLAIM_LABELS = { "card-data": "on the card", "model-recall": "from memory, unverified", interpretation: "interpretation", player: "yours" };
const DIR_NAMES = { A: "A · Proven engine", B: "B · Thematic", C: "C · Hybrid" };
const EVIDENCE_LABELS = { quoted: "card text quoted", inferred: "inferred", thematic: "thematic" };
// The deck page: piles by job, by card type or by mana value, shown as text or as pictures.
const PILES = [["synergy", "Theme"], ["ramp", "Ramp"], ["draw", "Card draw"], ["removal", "Removal"], ["wipe", "Board wipes"],
  ["protection", "Protection"], ["tutor", "Tutors"], ["land", "Lands"]];
const TYPES = [["Creature", "Creatures"], ["Planeswalker", "Planeswalkers"], ["Battle", "Battles"], ["Instant", "Instants"], ["Sorcery", "Sorceries"],
  ["Artifact", "Artifacts"], ["Enchantment", "Enchantments"], ["Other", "Other"], ["Land", "Lands"]];
const MV_PILES = [["0", "No mana"], ["1", "One mana"], ["2", "Two mana"], ["3", "Three mana"], ["4", "Four mana"], ["5", "Five mana"], ["6", "Six mana"],
  ["7", "Seven or more"], ["land", "Lands"]];
const VIEWS = [["text", "Text"], ["grid", "Image grid"], ["stacks", "Image stacks"]];
const GROUPINGS = [["job", "Job"], ["type", "Card type"], ["mv", "Mana value"]];
const METRIC_SLOT = { Lands: "land", Ramp: "ramp", "Card draw": "draw", Removal: "removal", "Board wipes": "wipe" };  // comparison row -> pile
const METRIC_WORDS = { Lands: ["land", "lands"], Creatures: ["creature", "creatures"], Ramp: ["ramp card", "ramp cards"], "Card draw": ["way to draw", "ways to draw"],
  Removal: ["removal spell", "removal spells"], "Board wipes": ["board wipe", "board wipes"] };
const ALT_HEAD = { synergy: "Cards that could take this slot", land: "Other lands that fit", ramp: "Other ramp that fits", draw: "Other card draw that fits",
  removal: "Other removal that fits", wipe: "Other board wipes that fit", protection: "Other protection that fits", tutor: "Other tutors that fit" };
const KIND = { proven: "Proven", engine: "Engine", spice: "Spice", design: "Design" };
const TAG_WORD = { engine: "engine", spice: "spice", pick: "your pick" };
const COUNT_WORDS = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve"];
const BRACKET_COLORS = { 1: "#6f8f6a", 2: "#c9a45c", 3: "#d98b4a", 4: "#c95a4a", 5: "#8c4ab0" };

const state = { commander: null, partner: null, info: null, theme: null, bracket: 2, creativity: 2, maxPrice: 25, build: null, swapped: new Set(),
  mode: "precon", whyFor: null, source: null, revising: false, commentDraft: "",
  designer: { available: false, reason: "" }, useDesigner: true, designing: false, designError: null, arts: { indexed: false },
  drawerTab: "revs" };

// ------------------------------------------------------------------ helpers
async function api(path, body) {
  const res = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  const data = await res.json().catch(() => ({ error: "Bad response from server" }));
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

function mana(cost) {
  if (!cost) return "";
  const parts = cost.split("//")[0].match(/\{[^}]+\}/g) || [];
  return `<span class="mana">${parts.map((p) => {
    const s = p.slice(1, -1);
    if (/^[WUBRGC]$/.test(s)) return `<span class="pip ${s}"></span>`;
    if (/^[WUBRG]\/[WUBRGP]$/.test(s)) {
      const [a, b] = s.split("/");
      return `<span class="pip hy" style="--a:var(--${a});--b:var(--${b === "P" ? a : b})"></span>`;
    }
    return `<span class="pip">${esc(s)}</span>`;
  }).join("")}</span>`;
}

function ciPips(ci) {
  return `<span class="ci">${(ci || "C").split("").map((c) => `<span class="pip ${c}"></span>`).join("")}</span>`;
}

function toast(msg, err) {
  const t = $("#toast");
  t.textContent = msg;
  t.className = "toast" + (err ? " err" : "");
  t.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => (t.hidden = true), err ? 5000 : 2200);
}

function goto(step) {
  $("#audit").hidden = true;
  $("#stepper").hidden = false;
  $("#navBuild").classList.add("on");
  $("#navAudit").classList.remove("on");
  document.body.dataset.step = step;
  if (location.hash.startsWith("#audit")) history.pushState(null, "", location.pathname);
  [1, 2, 3].forEach((n) => ($("#step" + n).hidden = n !== step));
  document.querySelectorAll("#stepper li").forEach((li) => {
    const n = +li.dataset.step;
    li.classList.toggle("active", n === step);
    li.classList.toggle("done", n < step);
  });
  window.scrollTo({ top: 0, behavior: "smooth" });
}

// ------------------------------------------------------------------ step 1: search
function attachSearch(input, list, onPick, path = "/api/search") {
  let timer, items = [], hl = -1;
  const render = () => {
    list.hidden = !items.length;
    list.innerHTML = items.map((c, i) => `
      <li data-i="${i}" class="${i === hl ? "hl" : ""}">
        <img src="${esc(artCrop(c.image))}" alt="" loading="lazy">
        <div><div class="r-name">${esc(c.name)}</div><div class="r-type">${esc(c.type_line)}</div></div>
        <div class="r-cost">${mana(c.mana_cost)}</div>
      </li>`).join("");
  };
  input.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const q = input.value.trim();
      if (q.length < 2) { items = []; return render(); }
      try { items = (await api(path + "?q=" + encodeURIComponent(q))).results; hl = -1; render(); } catch (e) { toast(e.message, true); }
    }, 140);
  });
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") { hl = Math.min(items.length - 1, hl + 1); render(); e.preventDefault(); }
    else if (e.key === "ArrowUp") { hl = Math.max(0, hl - 1); render(); e.preventDefault(); }
    else if (e.key === "Enter") {
      if (items[hl >= 0 ? hl : 0]) onPick(items[hl >= 0 ? hl : 0].name);
      else if (input.value.trim()) onPick(input.value.trim());
    } else if (e.key === "Escape") { items = []; render(); }
  });
  list.addEventListener("mousedown", (e) => {
    const li = e.target.closest("li");
    if (li) onPick(items[+li.dataset.i].name);
  });
  input.addEventListener("blur", () => setTimeout(() => (list.hidden = true), 150));
  input.addEventListener("focus", () => items.length && (list.hidden = false));
}

attachSearch($("#search"), $("#results"), (name) => { $("#search").value = name; state.commander = name; analyze(); });
attachSearch($("#partnerSearch"), $("#partnerResults"), (name) => { $("#partnerSearch").value = name; state.partner = name; $("#partnerResults").hidden = true; });
$("#partnerToggle").onclick = () => { $("#partnerWrap").hidden = !$("#partnerWrap").hidden; $("#partnerSearch").focus(); };
document.querySelectorAll("[data-try]").forEach((b) => (b.onclick = () => { $("#search").value = b.dataset.try; state.commander = b.dataset.try; analyze(); }));
$("#home").onclick = () => goto(1);
attachSearch($("#topSearch"), $("#topResults"), (name) => startAdd(name), "/api/cardsearch");  // add any card to the deck on screen
$("#back1").onclick = () => goto(1);

// ------------------------------------------------------------------ step 2: commander + theme + bracket
async function analyze() {
  state.partner = $("#partnerWrap").hidden ? null : ($("#partnerSearch").value.trim() || null);
  showLoading(["Reading the commander's rules text", "Fetching EDHREC data", "Finding themes"]);
  try {
    state.info = await api("/api/analyze", { commander: state.commander, partner: state.partner });
    state.theme = state.info.themes[0]?.slug ?? null;
    state.brief = emptyBrief();
    renderStep2();
    goto(2);
  } catch (e) {
    toast(e.message, true);
  } finally { hideLoading(); }
}

function renderStep2() {
  const info = state.info, c = info.commander;
  $("#cmdrImg").src = img(c.image);
  $("#partnerImg").hidden = !info.partner;
  if (info.partner) $("#partnerImg").src = img(info.partner.image);
  $("#cmdrName").innerHTML = esc(info.names.join(" + ")) + " " + mana(c.mana_cost);
  $("#cmdrType").innerHTML = esc(c.type_line) + " &nbsp;·&nbsp; " + ciPips(info.color_identity);
  $("#cmdrText").textContent = c.oracle_text + (info.partner ? "\n\n" + info.partner.name + ": " + info.partner.oracle_text : "");

  const bc = info.bracket_counts, tot = Object.values(bc).reduce((a, b) => a + b, 0);
  $("#edhStats").innerHTML = info.num_decks
    ? `<span><strong>${info.num_decks.toLocaleString()}</strong> EDHREC decks</span>
       <span title="How EDHREC players build this commander, Bracket 1 to 5">Bracket mix
         <span class="bmix">${Object.entries(bc).sort().map(([k, v]) => `<span title="B${k}: ${Math.round(100 * v / tot)}%" style="width:${100 * v / tot}%;background:${BRACKET_COLORS[k]}"></span>`).join("")}</span></span>
       <a href="${esc(info.edhrec_url)}" target="_blank" rel="noopener">View on EDHREC ↗</a>`
    : `<span>EDHREC has little or no data for this commander, so we'll borrow from similar commanders and the card's rules text.</span>`;

  const opts = [...info.themes, { slug: null, label: "No specific theme", detail: "best cards for the commander overall", source: "" }];
  $("#themes").innerHTML = opts.map((t, i) => `
    <button type="button" class="theme ${t.slug === state.theme ? "sel" : ""}" data-i="${i}">
      ${t.source ? `<span class="src">${t.source === "edhrec" ? "EDHREC" : "text"}</span>` : ""}
      <b>${esc(t.label)}</b><small>${esc(t.detail)}</small>
    </button>`).join("");
  $("#themes").querySelectorAll(".theme").forEach((b) => (b.onclick = () => { state.theme = opts[+b.dataset.i].slug; renderStep2(); }));

  $("#brackets").innerHTML = BRACKETS.map((b) => `
    <button type="button" class="bracket ${b.n === state.bracket ? "sel" : ""}" data-n="${b.n}">
      <b>${b.n}</b><small>${b.name}</small>${b.tag ? `<span class="tag">${b.tag}</span>` : ""}
    </button>`).join("");
  $("#brackets").querySelectorAll(".bracket").forEach((b) => (b.onclick = () => { state.bracket = +b.dataset.n; renderStep2(); }));
  $("#bracketHint").textContent = BRACKETS[state.bracket - 1].desc;

  $("#levels").innerHTML = LEVELS.map((l) => `
    <button type="button" class="level ${l.n === state.creativity ? "sel" : ""}" data-n="${l.n}">
      <b>${esc(l.name)}</b><small>${l.n ? `${[0, 6, 12, 18][l.n]} new picks` : "no changes"}</small>
    </button>`).join("");
  $("#levels").querySelectorAll(".level").forEach((b) => (b.onclick = () => { state.creativity = +b.dataset.n; renderStep2(); }));
  $("#levelHint").textContent = LEVELS[state.creativity].desc;
  $("#designerOpt").hidden = !state.designer.available;
  $("#designerOff").hidden = state.designer.available || !state.designer.reason;
  $("#designerOff").textContent = "Claude as designer is off. " + (state.designer.reason || "");
  $("#useDesigner").checked = state.useDesigner;
  if (!state.designer.available) state.mode = "precon";
  $("#modes").innerHTML = MODES.map((m) => `
    <button type="button" class="level ${m.id === state.mode ? "sel" : ""}" data-id="${m.id}" ${m.id === "design" && !state.designer.available ? "disabled" : ""}>
      <b>${esc(m.name)}</b><small>${esc(m.small)}</small>
    </button>`).join("");
  $("#modes").querySelectorAll(".level").forEach((b) => (b.onclick = () => { state.mode = b.dataset.id; renderStep2(); }));
  const design = state.mode === "design";
  const billing = state.designer.backend === "subscription"
    ? " Runs on your Claude plan (three Opus calls, four if a check fails and the deck is reopened; counted toward its usage limits)."
    : " Roughly $1 a deck on the API (the exact cost is shown).";
  $("#modeHint").textContent = MODES.find((m) => m.id === state.mode).desc + (!design ? "" : billing +
    " Rebuilding with the same settings comes from cache unless your memory or questionnaire changed.") +
    (state.designer.available ? "" : " Design mode is off: " + (state.designer.reason || "Claude isn't set up."));
  $("#preconOpts").hidden = design;
  $("#themeOpts").hidden = design;
  $("#buildBtn").textContent = design ? "Design my deck" : "Build my precon";
  renderPrice();
  renderQuiz();
  api("/api/memory").then((m) => {
    const used = m.craft.filter((l) => l.status === "confirmed").length, waiting = m.craft.length - used;
    $("#craftInUse").textContent = (used
      ? `Craft memory in use: ${used} lesson${used === 1 ? "" : "s"} you accepted.`
      : "No craft lessons in use.") +
      (waiting ? ` ${waiting} suggested lesson${waiting === 1 ? "" : "s"} waiting for you in My decks → What I've learned.` : "");
  }).catch(() => {});
}

function renderPrice() {
  const v = +$("#price").value;
  state.maxPrice = v;
  $("#priceLabel").textContent = v === 0 ? "No price cap" : `Skip cards over $${v}`;
}
$("#price").oninput = renderPrice;
$("#useDesigner").onchange = (e) => (state.useDesigner = e.target.checked);
$("#buildBtn").onclick = build;

// ------------------------------------------------------------------ questionnaire (this deck only)
const DRAWS = [["", "Nothing in particular"], ["ability", "Its ability"], ["art", "Its art or vibe"], ["lore", "Its character or lore"]];
const STYLES = [["", "No preference"], ["wide", "Go wide"], ["big", "Big threats"], ["grind", "Grind for value"], ["combo", "Combo-ish"]];
const INTERACTION = [["removal", "Removal"], ["counters", "Counterspells"], ["wipes", "Board wipes"], ["politics", "Politics"]];
const emptyBrief = () => ({ draws: "", style: "", interaction: [], want: "", avoid: "", pets: [], never: [] });
state.brief = emptyBrief();

function renderQuiz() {
  const b = state.brief;
  const one = (el, opts, key) => {
    $(el).innerHTML = opts.map(([id, name]) => `<button type="button" class="level ${b[key] === id ? "sel" : ""}" data-id="${id}"><b>${esc(name)}</b></button>`).join("");
    $(el).querySelectorAll(".level").forEach((x) => (x.onclick = () => { b[key] = x.dataset.id; renderQuiz(); }));
  };
  one("#qDraws", DRAWS, "draws");
  one("#qStyle", STYLES, "style");
  $("#qInteraction").innerHTML = INTERACTION.map(([id, name]) => `<button type="button" class="level ${b.interaction.includes(id) ? "sel" : ""}" data-id="${id}"><b>${esc(name)}</b></button>`).join("");
  $("#qInteraction").querySelectorAll(".level").forEach((x) => (x.onclick = () => {
    const id = x.dataset.id;
    b.interaction = b.interaction.includes(id) ? b.interaction.filter((v) => v !== id) : [...b.interaction, id];
    renderQuiz();
  }));
  $("#qWant").value = b.want;
  $("#qAvoid").value = b.avoid;
  document.querySelectorAll(".cardpick").forEach((box) => {
    const field = box.dataset.field;
    box.querySelector(".picked").innerHTML = b[field].map((n, i) => `<span class="chip">${esc(n)}<button type="button" data-i="${i}" aria-label="Remove ${esc(n)}">×</button></span>`).join("");
    box.querySelectorAll(".picked button").forEach((x) => (x.onclick = () => { b[field].splice(+x.dataset.i, 1); renderQuiz(); }));
  });
}
$("#qWant").oninput = (e) => (state.brief.want = e.target.value);
$("#qAvoid").oninput = (e) => (state.brief.avoid = e.target.value);
document.querySelectorAll(".cardpick input").forEach((input) => {
  const field = input.closest(".cardpick").dataset.field;
  input.addEventListener("input", async () => {
    const q = input.value.trim();
    if (q.length < 3) return;
    try {
      const r = await api("/api/cards?q=" + encodeURIComponent(q));
      $("#cardNames").innerHTML = r.names.map((n) => `<option value="${esc(n)}">`).join("");
    } catch { /* suggestions are optional */ }
  });
  input.addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    e.preventDefault();
    const n = input.value.trim();
    if (n && !state.brief[field].includes(n)) state.brief[field].push(n);
    input.value = "";
    renderQuiz();
  });
});

// ------------------------------------------------------------------ step 3: build
async function build() {
  if (state.mode === "design") return buildDesign();
  showLoading([
    "Laying out the skeleton from 75 modern precons",
    "Scoring candidates (EDHREC, WotC reprint habits, synergy)",
    "Adding WotC auto-includes and role slots",
    "Filling theme slots on curve",
    "Reading the commander's engine for creative picks",
    "Building the mana base",
    "Checking Commander Spellbook for combos",
  ]);
  try {
    state.build = await api("/api/build", {
      commander: state.commander, partner: state.partner, theme: state.theme,
      bracket: state.bracket, max_price: state.maxPrice, creativity: state.creativity,
      deck_brief: state.brief, source: state.source || "original",
    });
    state.source = null;
    state.swapped = new Set();
    state.whyFor = null;
    state.designError = null;
    state.designing = state.useDesigner && state.designer.available;
    state.revising = false;
    renderStep3();
    goto(3);
  } catch (e) {
    toast(e.message, true);
    return;
  } finally { hideLoading(); }
  if (state.designing) runDesigner();
  else if (state.autoPlaytest) runPlaytest();
}

async function runDesigner() {
  const buildId = state.build.build_id;
  state.designing = true;
  state.designError = null;
  renderConcept();
  try {
    const res = await api("/api/design", { build_id: buildId });
    if (state.build.build_id !== buildId) return;  // the player rebuilt meanwhile
    state.build = res;
    state.designing = false;
    renderStep3();
    const d = res.design;
    toast(`Claude designed “${d.concept.name}”: ${d.applied.length} change${d.applied.length === 1 ? "" : "s"}`);
  } catch (e) {
    if (state.build.build_id !== buildId) return;
    state.designing = false;
    state.designError = e.message;
    renderConcept();
  }
  if (state.autoPlaytest) runPlaytest();  // after the designer pass, so the original stays the builder's deck
}

async function buildDesign() {
  showStages(DESIGN_STAGES.map(([, label]) => label));
  try {
    const start = await api("/api/build", { mode: "design", commander: state.commander, partner: state.partner,
      bracket: state.bracket, max_price: state.maxPrice, signal: state.brief.draws || "none", deck_brief: state.brief,
      source: state.source || "original" });
    state.source = null;
    let res = await pollDesign(start.build_id);
    while (res.brief) {  // call 1 is done and no card is picked yet (or the build failed): read and edit the brief
      hideLoading();
      const edited = await editBrief(res.brief);
      if (!edited) return toast("Build stopped at the brief. Nothing was picked.");
      showStages(DESIGN_STAGES.map(([, label]) => label));
      markStage(1);
      await api("/api/design/continue", { build_id: start.build_id, design_brief: edited });
      res = await pollDesign(start.build_id);
    }
    state.build = res;
    state.swapped = new Set();
    state.whyFor = null;
    state.designing = false;
    state.revising = false;
    state.designError = null;
    renderStep3();
    goto(3);
    const r = res.design_mode.report;
    const fresh = Object.values(r.calls).some((v) => !v.cached);
    toast(`Designed “${(res.design_mode.concept || {}).name || res.info.names[0]}” · ${!fresh ? "from cache" : r.billing === "subscription" ? "on your Claude plan" : "$" + r.cost_usd.toFixed(2)}`);
  } catch (e) {
    toast(e.message, true);
    return;
  } finally { hideLoading(); }
  if (state.autoPlaytest) runPlaytest();
}

// ---------------------------------------------------------------------------- the playtest (spec s.16-17)
const pct = (x) => `${Math.round(100 * (x || 0))}%`;

async function runPlaytest(target, fix = true) {
  const b = state.build, buildId = b.build_id;
  try { await api("/api/playtest", { build_id: buildId, target: target ?? null, fix }); }
  catch (e) { return toast(e.message, true); }
  state.playtesting = true;
  state.playtestMsg = PLAYTEST_STAGES[0][1];
  renderPlaytest();
  try {
    const res = await pollPlaytest(buildId);
    if (state.build.build_id !== buildId) return;  // the player rebuilt meanwhile
    state.build = res;
    state.playtesting = false;
    renderStep3();
    const pt = res.playtest;
    const n = pt.swaps.length;
    toast(`Playtest: ${pct(pt.before.pass_share)} → ${pct(pt.after.pass_share)} of games on pace (simulated) · ${n} swap${n === 1 ? "" : "s"}${n && !pt.reverted ? ", saved as a revision" : ""}${pt.reverted ? ", undone by the net check" : ""}`);
  } catch (e) {
    if (state.build.build_id !== buildId) return;
    state.playtesting = false;
    renderPlaytest();
    toast(e.message, true);
  }
}

async function pollPlaytest(buildId) {
  for (;;) {
    await new Promise((r) => setTimeout(r, 1500));
    const p = await api("/api/progress?build_id=" + encodeURIComponent(buildId));
    if (p.stage === "done") return p.build;
    if (p.stage === "error") throw new Error(p.error || "The playtest failed");
    const st = PLAYTEST_STAGES.find(([id]) => id === p.stage);
    state.playtestMsg = p.message || (st ? st[1] : p.stage);
    renderPlaytest();
  }
}

function renderPlaytest() {
  const el = $("#playtest"), b = state.build, pt = b && b.playtest;
  if (state.playtesting) {
    el.hidden = false;
    el.className = "concept playtest busy";
    el.innerHTML = `<div class="spinner"></div><div><p class="eyebrow">Playtest</p><p>${esc(state.playtestMsg || "Playing simulated games…")}</p></div>`;
    return;
  }
  el.className = "concept playtest";
  el.hidden = !pt;
  if (!pt) return;
  const a = pt.after, bf = pt.before, w = pt.wotc, band = pt.band || {}, r = a.received_per_game || {}, cov = pt.coverage || {};
  const pace = pt.pace || {};
  const causes = Object.entries(a.causes || {}).map(([k, n]) => `${k} ${n}`).join(", ") || "nothing";
  const swaps = pt.swaps || [], real = swaps.filter((s) => s.round !== "Counts");
  el.innerHTML = `
    <p class="eyebrow">Playtest${pt.stale ? ` <span class="stale">· stale: the deck changed since this ran</span>` : ""}</p>
    <p class="honesty">${esc(pt.honesty[0])}</p>
    <div class="pt-grid">
      <div>
        <h4>On pace (simulated)</h4>
        <p class="big">${pct(bf.pass_share)} → ${pct(a.pass_share)}</p>
        <p>of ${a.games.toLocaleString()} games; 95% interval ${pct(a.interval[0])}–${pct(a.interval[1])}. Target ${pct(pt.target)}${w && pt.target === w.p25 ? " = as good as 3 in 4 WotC precons" : ""}.</p>
        ${w ? `<p>WotC's precons under the same model: p25 ${pct(w.p25)}, median ${pct(w.p50)}, p75 ${pct(w.p75)} · this deck sits at WotC's percentile ${w.percentile ?? "?"}.</p>` : `<p>No WotC comparison: the opponents are bracket-2 precons and this deck's pace is inferred.</p>`}
        <p>With 25% less / more interaction aimed at you: ${pct(band.low)} / ${pct(band.high)} on pace.</p>
      </div>
      <div>
        <h4>How games went (simulated)</h4>
        <p>First KO turn ${a.ko1_median}, game over turn ${a.end_median} (medians); mean end ${a.mean_end}; your deck died in ${pct(a.died_share)} of games${a.died_median != null ? ` (median turn ${a.died_median})` : ""}.</p>
        <p>Interaction received a game: ${r.removal} removal, ${r.wipes} wipes. KOs by ${esc(causes)}.</p>
        <p class="hint">Pace: one opponent out by turn ${pace.ko_by} or the game over on turns ${(pace.end || ["?", "?"]).join("–")}${pace.key && pace.key !== "wotc" ? " (bracket " + pace.key.slice(1) + ", inferred)" : ""}.</p>
      </div>
      <div>
        <h4>Holes found</h4>
        ${(pt.holes || []).length ? `<ul>${pt.holes.map((h) => `<li><span class="cat">${esc(h.category)}</span> <b>${esc(h.question)}</b> ${esc(h.finding)}${h.acted_on ? "" : " <i>(seen, not acted on)</i>"}</li>`).join("")}</ul>` : `<p>None: the deck is at its target, or no number is worse than 3 in 4 WotC precons.</p>`}
      </div>
    </div>
    <h4>Swaps (${real.length}${swaps.length > real.length ? ` + ${swaps.length - real.length} count fixes` : ""})</h4>
    ${swaps.length ? `<ul>${swaps.map((s) => s.round === "Counts"
      ? `<li><span class="cat">counts</span> <s>${esc(s.cut)}</s> → <b>${esc(s.add)}</b> <small>${esc(s.finding)}</small></li>`
      : `<li><span class="cat">round ${s.round} · ${esc(s.category)}</span> <s>${esc(s.cut)}</s> → <b>${esc(s.add)}</b> <small>${esc(s.finding)}</small>${s.flavor_note ? ` <small class="flavor">${esc(s.flavor_note)}</small>` : ""}</li>`).join("")}</ul>` : "<p class=\"hint\">No swap.</p>"}
    ${(pt.unfilled || []).length ? `<h4>Left unfilled</h4><ul>${pt.unfilled.map((u) => `<li><b>${esc(u.question)}</b> ${esc(u.reason)}</li>`).join("")}</ul>` : ""}
    <p class="meta">Read ${cov.read} of ${cov.total} spells${(cov.unread || []).length ? `; unread: ${esc(cov.unread.join(", "))}` : ""}${pt.low_confidence ? " · low confidence (only mana and cards fixes)" : ""} · stopped: ${esc(pt.stopped)}${pt.reverted ? " (every swap undone)" : ""} · ${pt.seconds}s</p>
    <details><summary>What this model is and isn't</summary><ul>${pt.honesty.slice(1).map((h) => `<li>${esc(h)}</li>`).join("")}</ul></details>
    <div class="pt-tools">
      <button class="ghost" id="ptReplay" type="button">Replay game</button>
      <input id="ptGame" type="number" min="1" max="${a.games}" value="1" title="game number in the report set">
      <button class="ghost" id="ptCards" type="button">What the sim read in each card</button>
      ${pt.stale ? `<button class="primary" id="ptAgain" type="button">Playtest again</button>` : ""}
    </div>
    <div id="ptView"></div>`;
  $("#ptReplay").onclick = () => showReplay(+$("#ptGame").value || 1);
  $("#ptCards").onclick = showCardReads;
  if ($("#ptAgain")) $("#ptAgain").onclick = () => runPlaytest(pt.target);
}

async function showReplay(game) {
  const view = $("#ptView");
  view.innerHTML = `<p class="hint">Replaying game ${game}…</p>`;
  let g;
  try { g = await api(`/api/playtest/replay?build_id=${encodeURIComponent(state.build.build_id)}&game=${game}`); }
  catch (e) { return toast(e.message, true); }
  const names = g.opponents || ["opponent 1", "opponent 2", "opponent 3"];
  const outcome = g.died != null ? `your deck died on turn ${g.died}` : g.end != null ? `the table was cleared on turn ${g.end}` : "not over by turn 20";
  const outs = (g.outs || []).map(([t, cause, mine], i) => `turn ${t}: an opponent out by ${cause}${mine ? " (your KO)" : ""}`).join("; ");
  view.innerHTML = `<div class="replay">
    <p class="hint">Game ${game} (seed ${g.seed}), seat ${g.seat + 1} of 4, ${g.mulligans} mulligan${g.mulligans === 1 ? "" : "s"}; ${esc(outcome)}; first KO ${g.ko1 ?? "none"}; ${g.on_pace ? "on pace" : "not on pace"}. Opponents (${g.opponents_modelled === "decks" ? "WotC precons" : "rates"}): ${esc(names.join(", "))}. ${esc(outs)}</p>
    <table><tr><th>Turn</th><th>Lands</th><th>Mana (spent)</th><th>Hand</th><th>Cast</th><th>Board</th><th>Damage</th><th>Hit by</th>${names.map((n) => `<th>${esc(n)}</th>`).join("")}</tr>
    ${g.turns.map((t) => `<tr><td>${t.t}</td><td>${t.lands}</td><td>${t.mana} (${t.spent})</td><td>${t.hand}</td><td>${esc(t.cast.join(", ")) || "—"}</td><td>${t.bodies} bodies, ${t.power} power${t.fires ? `, trigger ×${t.fires}` : ""}</td><td>${t.damage}${t.blocked ? ` (${t.blocked} blocked)` : ""}</td><td>${t.wiped ? "wipe" : ""}${t.removed ? `${t.wiped ? ", " : ""}${t.removed} removal` : ""}${!t.wiped && !t.removed ? "—" : ""}</td>${(t.table || []).map((o, i) => `<td class="${g.out_turns && g.out_turns[i] != null && g.out_turns[i] <= t.t ? "out" : ""}">${o.life} life, ${o.bodies} bodies${o.cast.length ? `: ${esc(o.cast.join(", "))}` : ""}</td>`).join("")}</tr>`).join("")}
    </table></div>`;
}

async function showCardReads() {
  const view = $("#ptView");
  view.innerHTML = `<p class="hint">Reading the deck…</p>`;
  let out;
  try { out = await api(`/api/playtest/cards?build_id=${encodeURIComponent(state.build.build_id)}`); }
  catch (e) { return toast(e.message, true); }
  const order = (c) => c.commander ? 0 : !c.read ? 1 : c.quality === "partial" ? 2 : c.quality === "vanilla" ? 3 : c.quality === "land" ? 5 : 4;
  const cards = out.cards.slice().sort((x, y) => order(x) - order(y) || x.name.localeCompare(y.name));
  view.innerHTML = `<div class="reads"><p class="hint">What the simulator understood each card to do: ${out.coverage.read} of ${out.coverage.total} spells read (parsed, partly parsed, or a plain body). Unread cards are played as blanks and never cut by the loop.</p>
    ${cards.map((c) => `<div class="card ${c.read ? "" : "unread"}"><b>${esc(c.name)}</b>${c.commander ? '<span class="q">commander</span>' : ""}<span class="q">${esc(c.quality)}${c.read ? "" : " · unread"}</span>${c.body ? ` <span class="lines">${esc(c.body)}</span>` : ""}${c.reads.length ? `<div class="lines">${c.reads.map(esc).join("; ")}</div>` : ""}${c.unread.length ? `<div class="miss">Couldn't read: ${c.unread.map(esc).join(" / ")}</div>` : ""}</div>`).join("")}</div>`;
}

async function pollDesign(buildId) {
  for (;;) {
    await new Promise((r) => setTimeout(r, 2000));
    const p = await api("/api/progress?build_id=" + encodeURIComponent(buildId));
    if (p.stage === "done") return p.build;
    if (p.stage === "brief") return { brief: p.brief };
    if (p.stage === "error" && p.brief) return { brief: p.brief };  // the build failed after the brief: try again
    if (p.stage === "error") throw new Error(p.error || "Design failed");
    let i = DESIGN_STAGES.findIndex(([id]) => id === p.stage);
    if (i < 0 && p.stage === "reopen") {  // shown only when a check fails
      if ($("#loadSteps").children.length === DESIGN_STAGES.length) {
        $("#loadSteps").insertAdjacentHTML("beforeend", `<li>${esc(p.message)}</li>`);
      }
      i = DESIGN_STAGES.length;
    }
    markStage(i, p.message);
  }
}

// The design brief, before any card is picked: main plan, twist (0+), big moments, flavor anchors.
const BRIEF_ROWS = {
  big_moments: { max: 3, add: "+ Add a big moment", text: "why", hint: "Why it's a big moment" },
  anchors: { max: 5, add: "+ Add a flavor anchor", text: "lore", hint: "The lore reason" },
};
async function suggestCards(input) {
  const q = input.value.trim();
  if (q.length < 3) return;
  try {
    const r = await api("/api/cards?q=" + encodeURIComponent(q));
    $("#cardNames").innerHTML = r.names.map((n) => `<option value="${esc(n)}">`).join("");
  } catch { /* suggestions are optional */ }
}
function editBrief(p) {
  const b = JSON.parse(JSON.stringify(p.design_brief));
  const claim = (v) => (v && typeof v === "object" ? v.claim : v) || "";
  return new Promise((resolve) => {
    const box = $("#briefModal");
    const done = (v) => { box.hidden = true; resolve(v); };
    const rows = (k) => {
      const cfg = BRIEF_ROWS[k];
      return b[k].map((x, i) => `<div class="bf-row" data-list="${k}" data-i="${i}">
          <input data-f="card" list="cardNames" placeholder="Card name" value="${esc(x.card)}">
          <input data-f="${cfg.text}" placeholder="${cfg.hint}" value="${esc(claim(x[cfg.text]))}">
          <button type="button" class="ghost small" data-del="${k}" data-i="${i}" aria-label="Remove">×</button></div>`).join("") +
        (b[k].length < cfg.max ? `<button type="button" class="ghost small" data-add="${k}">${cfg.add}</button>` : "");
    };
    const neverWarning = () => {  // live: a never-play name typed into any card field is flagged before building
      const never = new Set((p.never || []).map((n) => n.toLowerCase()));
      const named = [...b.big_moments.map((m) => m.card), ...b.anchors.map((a) => a.card), ...b.twists.flatMap((t) => t.cards)];
      const hit = named.filter((n) => n && never.has(n.trim().toLowerCase()));
      $("#bfNever").innerHTML = hit.length ? `<p class="warn">On your never-play list, so they won't go in: ${esc(hit.join(", "))}</p>` : "";
    };
    const render = () => {
      $("#briefBody").innerHTML = `
        <h2 id="briefTitle">Design brief · ${esc(p.commander.join(" + "))}</h2>
        <p class="hint">Direction ${esc(p.direction)}: ${esc(p.summary)} ${esc(p.promise)}<br>No card is picked yet. Edit anything, then build. The cards you name go in the deck and stay.</p>
        ${p.error ? `<p class="warn">The build stopped: ${esc(p.error)} Your edits are kept; build again when you're ready.</p>` : ""}
        <div id="bfNever"></div>
        <label class="bf"><b>Main plan</b><small>one sentence: the commander's engine makes a resource, 1–3 converters turn it into a win, 2–4 amplifiers grow it</small>
          <textarea id="bfPlan" rows="2">${esc(b.main_plan)}</textarea></label>
        <h3>Twist<small>an alternate win tied to the story that reuses main-plan pieces; none is fine (about a quarter of WotC precons have none)</small></h3>
        ${b.twists.map((t, i) => `<div class="bf-row twist" data-list="twists" data-i="${i}"><div>
            <textarea data-f="how" rows="2" placeholder="How it wins">${esc(t.how)}</textarea>
            <input data-f="story" placeholder="Why it fits the story" value="${esc(claim(t.story))}">
            ${t.cards.map((c, k) => `<div class="bf-card"><input data-card="${k}" list="cardNames" placeholder="A card it adds" value="${esc(c)}"><button type="button" class="ghost small" data-delcard="${k}" aria-label="Remove card">×</button></div>`).join("")}
            ${t.cards.length < 3 ? `<button type="button" class="ghost small" data-addcard>+ Add a card</button>` : ""}</div>
            <button type="button" class="ghost small" data-del="twists" data-i="${i}" aria-label="Remove">×</button></div>`).join("") ||
          `<p class="hint">No twist: the main plan is the only way to win.</p>`}
        ${b.twists.length < 2 ? `<button type="button" class="ghost small" data-add="twists">+ Add a twist</button>` : ""}
        <h3>Big moments<small>2–3 cards for the memorable turns</small></h3>${rows("big_moments")}
        <h3>Flavor anchors<small>cards that tie the deck to the story, with the lore reason</small></h3>${rows("anchors")}
        ${(p.limitations || []).length ? `<details><summary>Notes (${p.limitations.length})</summary><ul>${p.limitations.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></details>` : ""}
        <div class="ask-actions"><button type="button" class="ghost" id="briefCancel">Cancel</button>
          <button type="button" class="primary" id="briefGo">Build with this brief</button></div>`;
      neverWarning();
      $("#bfPlan").oninput = (e) => (b.main_plan = e.target.value);
      $("#briefBody").querySelectorAll("[data-list] [data-f]").forEach((el) => {
        const row = el.closest("[data-list]"), x = b[row.dataset.list][+row.dataset.i], f = el.dataset.f;
        el.oninput = () => {
          if (f === "story" || f === "lore") x[f] = { claim: el.value, label: "player" };
          else x[f] = el.value;
          if (el.getAttribute("list")) { suggestCards(el); neverWarning(); }
        };
      });
      $("#briefBody").querySelectorAll("[data-list=twists]").forEach((row) => {
        const t = b.twists[+row.dataset.i];
        row.querySelectorAll("[data-card]").forEach((el) => (el.oninput = () => { t.cards[+el.dataset.card] = el.value; suggestCards(el); neverWarning(); }));
        row.querySelectorAll("[data-delcard]").forEach((btn) => (btn.onclick = () => { t.cards.splice(+btn.dataset.delcard, 1); render(); }));
        row.querySelectorAll("[data-addcard]").forEach((btn) => (btn.onclick = () => { t.cards.push(""); render(); }));
      });
      $("#briefBody").querySelectorAll("[data-del]").forEach((btn) => (btn.onclick = () => { b[btn.dataset.del].splice(+btn.dataset.i, 1); render(); }));
      $("#briefBody").querySelectorAll("[data-add]").forEach((btn) => (btn.onclick = () => {
        const k = btn.dataset.add;
        b[k].push(k === "twists" ? { how: "", story: { claim: "", label: "player" }, reuses: [], cards: [] }
          : k === "anchors" ? { card: "", lore: { claim: "", label: "player" } } : { card: "", why: "" });
        render();
      }));
      $("#briefCancel").onclick = () => done(null);
      $("#briefGo").onclick = () => done(Object.assign(b, { twists: b.twists.map((t) => ({ ...t, cards: t.cards.map((c) => c.trim()).filter(Boolean) })) }));
    };
    render();
    box.hidden = false;
    $("#bfPlan").focus();
  });
}

const TARGET_NAMES = { lands: "lands", ramp: "ramp", draw: "card draw", removal: "removal", wipe: "wipes" };

function renderTuned() {
  const el = $("#tuned"), t = state.build && state.build.tuned;
  el.hidden = !t;
  if (!t) return;
  const stages = [...new Set(t.swaps.map((s) => s.stage))];
  const prof = state.build.report.profile;
  const targets = prof ? Object.entries(prof.ranges).map(([k, [lo, hi]]) => `${TARGET_NAMES[k] || k} ${lo}–${hi}`)
    .concat(prof.avg_mv ? [`avg mana value ${prof.avg_mv[0]}–${prof.avg_mv[1]}`] : []).join(", ") : "";
  el.innerHTML = `<p class="eyebrow">Tuned mode · ${esc(t.label)}</p>
    <p class="hint">Ordered swaps from the deck as built.${targets ? ` Targets: ${esc(targets)}.` : ""} Source: ${esc(t.source)}.</p>
    ${stages.map((n) => {
      const ss = t.swaps.filter((s) => s.stage === n);
      return `<h4>${n < 5 ? `Stage ${n}: ` : ""}${esc(ss[0].stage_name)} (${ss.length})</h4><ul>${ss.map((s) => `<li>${s.cut ? `<s>${esc(s.cut)}</s> → ` : ""}<b>${esc(s.add || "")}</b> <small>${esc(s.why)}</small></li>`).join("")}</ul>`;
    }).join("")}`;
}

function renderConcept() {
  const el = $("#concept"), b = state.build, d = b && b.design;
  clearInterval(renderConcept._t);
  if (state.build && state.build.mode === "design") return renderDesignPanel();
  el.className = "concept";
  if (state.designing) {
    el.hidden = false;
    el.classList.add("busy");
    const t0 = Date.now();
    const tick = () => {
      el.innerHTML = `<div class="spinner"></div><div><b>Claude is designing this deck</b> · ${Math.round((Date.now() - t0) / 1000)}s<br>
        Reading the engine, hunting for spice and writing a reason for every card. Usually a minute or two. You can browse meanwhile; swaps unlock when it's done.</div>`;
    };
    tick();
    renderConcept._t = setInterval(tick, 1000);
    return;
  }
  if (state.designError) {
    el.hidden = false;
    el.classList.add("err");
    el.innerHTML = `<b>Claude couldn't design this deck.</b> ${esc(state.designError)} The deck below is the builder's version and works as is.
      <div><button class="ghost" id="retryDesign">Try again</button></div>`;
    $("#retryDesign").onclick = runDesigner;
    return;
  }
  if (!d) { el.hidden = true; return; }
  const c = d.concept, u = d.usage || {};
  el.hidden = false;
  el.innerHTML = `
    <p class="eyebrow">Designed by Claude</p>
    <h3>${esc(c.name)}</h3>
    <p class="pitch">${esc(c.pitch)}</p>
    <div class="concept-grid">
      <div><h4>How to play</h4><p>${esc(c.how_to_play)}</p></div>
      <div><h4>Key interactions</h4><ul>${c.key_interactions.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>
      <div><h4>Upgrade path</h4><ul>${c.upgrade_path.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>
    </div>
    <details><summary>Claude's changes: ${d.applied.length} made${d.rejected.length ? `, ${d.rejected.length} rejected by the rules check` : ""}</summary><ul>
      ${d.applied.map((a) => `<li><b>${esc(a.add)}</b> ${tagChip(a.kind)} instead of ${esc(a.cut)}: ${esc(a.why)}</li>`).join("")}
      ${d.rejected.map((r) => `<li class="rej">Rejected <b>${esc(r.add)}</b>: ${esc(r.reason)}</li>`).join("")}
    </ul></details>
    <p class="meta">${esc(d.model)} · ${d.cached ? "from cache, no charge" : `${d.seconds}s · ${d.billing === "subscription" ? "your Claude plan" : "$" + d.cost_usd.toFixed(2)}`} · ${((u.input_tokens || 0) / 1000).toFixed(1)}k tokens in, ${((u.output_tokens || 0) / 1000).toFixed(1)}k out</p>`;
}

// ------------------------------------------------------------------ comment revisions
function renderRevise() {
  const el = $("#revise"), b = state.build;
  clearInterval(renderRevise._t);
  el.hidden = false;
  el.className = "revise panel";
  if (!state.designer.available) {
    el.innerHTML = `<p class="hint">Revising from a comment needs Claude. ${esc(state.designer.reason || "")}</p>`;
    return;
  }
  if (state.revising) {
    el.classList.add("busy");
    const t0 = Date.now();
    const tick = () => {
      el.innerHTML = `<div class="spinner"></div><div><b>Revising for your comment</b> · ${Math.round((Date.now() - t0) / 1000)}s<br>
        Usually a minute or two. You can browse meanwhile; swaps unlock when it's done.</div>`;
    };
    tick();
    renderRevise._t = setInterval(tick, 1000);
    return;
  }
  const r = b.revise;
  el.innerHTML = `
    <h3>What would you change?</h3>
    <p class="hint">Claude makes up to 8 checked swaps and keeps the rest of the deck. The same comment on the same revision gives the same answer.</p>
    <textarea id="comment" rows="2" maxlength="1000" placeholder="e.g. fewer counterspells, more ways to steal their stuff">${esc(state.commentDraft)}</textarea>
    <div class="actions"><button class="primary" type="button" id="reviseBtn">Revise</button>
      <button class="ghost" type="button" id="startOver">Start over…</button></div>
    ${r ? `<div class="revise-out"><p class="eyebrow">Revised for “${esc(r.comment)}”${r.cached ? " · same as before, from cache" : ""}</p><p>${esc(r.reply)}</p>
      <ul>${r.applied.map((a) => `<li><b>${esc(a.add)}</b>${a.self_scored ? ` <span class="claim model-recall">self-scored</span>` : ""} instead of ${esc(a.cut)}: ${esc(a.why)}${impactLines(a.impact)}</li>`).join("") || "<li>No swaps.</li>"}</ul>
      ${r.self_scored ? `<p class="hint">${r.self_scored} add${r.self_scored === 1 ? " was" : "s were"} self-scored: Claude scored ${r.self_scored === 1 ? "it" : "them"} for the purpose check because the deck's scorer never rated ${r.self_scored === 1 ? "it" : "them"}.</p>` : ""}
      ${r.rejected.length ? `<details><summary>${r.rejected.length} suggestion${r.rejected.length === 1 ? "" : "s"} rejected by the rules check</summary><ul>${r.rejected.map((x) => `<li class="rej">${esc(x.add || "")}${x.cut ? ` for ${esc(x.cut)}` : ""}: ${esc(x.reason)}</li>`).join("")}</ul></details>` : ""}</div>` : ""}`;
  $("#comment").oninput = (e) => (state.commentDraft = e.target.value);
  $("#reviseBtn").onclick = runRevise;
  $("#startOver").onclick = () => startOver($("#comment").value.trim());
}

async function runRevise() {
  const comment = ($("#comment").value || "").trim();
  if (!comment) return toast("Write what you'd change first", true);
  const buildId = state.build.build_id;
  state.revising = true;
  renderRevise();
  try {
    await api("/api/revise", { build_id: buildId, comment });
    const res = await pollDesign(buildId);
    if (state.build.build_id !== buildId) return;
    state.build = res;
    state.revising = false;
    state.commentDraft = "";
    state.whyFor = null;
    state.swapped = new Set(res.revise.applied.map((a) => a.add));
    renderStep3();
    const n = res.revise.applied.length;
    toast(`${n} swap${n === 1 ? "" : "s"}; saved as a revision${res.revise.cached ? " (same as before)" : ""}`);
  } catch (e) {
    state.revising = false;
    renderRevise();
    toast(e.message, true);
  }
}

// An in-page yes/no. The native confirm() returns false at once in embedded browsers (the Claude app's preview pane),
// which silently cancelled delete, start over and opening another revision.
function ask(text, yes = "OK") {
  return new Promise((resolve) => {
    const box = $("#ask");
    const done = (v) => {
      box.hidden = true;
      $("#askYes").onclick = $("#askNo").onclick = box.onclick = null;
      document.removeEventListener("keydown", key);
      resolve(v);
    };
    const key = (e) => { if (e.key === "Escape") done(false); };
    $("#askText").textContent = text;
    $("#askYes").textContent = yes;
    $("#askYes").onclick = () => done(true);
    $("#askNo").onclick = () => done(false);
    box.onclick = (e) => { if (e.target === box) done(false); };
    document.addEventListener("keydown", key);
    box.hidden = false;
    $("#askYes").focus();
  });
}

async function startOver(comment) {
  const b = state.build, design = b.mode === "design";
  const what = design ? "a full Design build: three Opus calls (four if a check fails and the deck is reopened), about 8–10 minutes on your Claude plan"
    : "a fresh build" + (state.useDesigner && state.designer.available ? " plus the Claude designer pass" : "");
  const keep = hasUnsaved() ? " Your unsaved changes will be lost: press Save revision first to keep them."
    : " The current deck stays in My decks.";
  if (!(await ask(`Start over? This runs ${what}.${comment ? " Your comment is added to the questionnaire's “want”." : ""}${keep}`, "Start over"))) return;
  restoreSettings(b);
  if (comment) state.brief.want = (state.brief.want ? state.brief.want + "; " : "") + comment;
  state.commentDraft = "";
  state.source = "started_over";
  build();
}

const claimLabel = (l) => l ? ` <span class="claim ${esc(l)}">${esc(CLAIM_LABELS[l] || l)}</span>` : "";
const claimLi = (c) => c && c.claim ? `<li>${esc(c.claim)} <span class="claim ${esc(c.label)}">${esc(CLAIM_LABELS[c.label] || c.label)}</span></li>` : "";

function renderDesignPanel() {
  const el = $("#concept"), b = state.build, dm = b.design_mode, id = dm.identity, br = id.brief, c = dm.concept || {}, rep = dm.report;
  el.hidden = false;
  el.className = "concept design";
  // Builds saved before 2026-10-14 have no grades, creative_brief, packages, closing_paths or reopen, keep string
  // packages and always chose C: every new section checks for its data first.
  const letter = (id.directions.chosen || "C").charAt(0), g = dm.grades || null, cb = dm.creative_brief || null;
  const dir = (k) => {
    const d = id.directions[k] || {}, gr = g && g[k], w = d.win_path || {};
    return `<div class="${k === letter ? "chosen" : ""}"><h4>${DIR_NAMES[k]}${k === letter ? ` <small>(${esc(id.directions.chosen)})</small>` : ""}</h4><p>${esc(d.summary || "")}</p>` +
      (gr ? `<p><small>${gr.feasible ? "Feasible" : "Not feasible"} · pool fill ${gr.fill == null ? "not measured" : Math.round(100 * gr.fill) + "%"}${gr.thin.length ? ` · thin: ${esc(gr.thin.join(", "))}` : ""}${gr.win_ok ? "" : " · no checkable win path"}</small></p>` : "") +
      (w.how ? `<p><small>Wins: ${esc(w.how)}</small></p>` : "") + `</div>`;
  };
  const conflicts = ((g && g.conflicts) || []).map((x) => ({ check: x.what, why: x.why }))
    .concat((dm.reopen && dm.reopen.conflicts) || []);
  const essLi = (e) => `<li><b>${esc(e.what)}</b> <span class="claim">${esc(e.kind)}</span> ` +
    (e.expressed === true ? "in the deck" : e.expressed === false ? `<span class="rej">no card in the deck</span>` : "not code-checked") +
    (e.status ? ` · ${dm.reopen && dm.reopen.ran ? "after the reopen" : "curation"}: ${esc(e.status)}${e.why ? ` (${esc(e.why)})` : ""}` : "") + `</li>`;
  const relLi = (r) => `<li>${esc(r.cards.join(" + "))} <span class="claim ${r.evidence === "quoted" ? "card-data" : r.evidence === "inferred" ? "model-recall" : "interpretation"}">${esc(EVIDENCE_LABELS[r.evidence] || r.evidence)}</span>${r.how ? `: ${esc(r.how)}` : ""}` +
    ((r.quotes || []).length ? `<br><small>${r.quotes.map((q) => `${esc(q.card)}: “${esc(q.text)}”${q.found ? "" : " (not found in its text)"}`).join(" · ")}</small>` : "") + `</li>`;
  const pkgBlock = (p) => `<div><h4>${esc(p.name)}${p.essential ? " · essential" : ""}</h4><p>${esc(p.loop)}</p>
    <p><small>${p.live === null ? "no jobs (not code-checked)" : p.live ? "live" : `<span class="rej">not live</span>`}${p.weak ? ` · <span class="rej">weakly connected</span>` : ""}${p.jobs.map((j) => ` · ${esc(j.id)} (${esc(j.part)}) ${j.have}/${j.min}`).join("")}${p.on_type != null ? ` · ${p.on_type} share the commander's creature types` : ""}</small></p>
    ${p.relationships.length ? `<ul>${p.relationships.map(relLi).join("")}</ul>` : "<p><small>No relationships named.</small></p>"}</div>`;
  const loose = (dm.relationships || []).filter((r) => !r.package);
  const pathBlock = (title, p) => !p || !(p.how || p.cards.length) ? `<div><h4>${title}</h4><p class="rej">None named.</p></div>` :
    `<div><h4>${title}</h4><p>${esc(p.how)}</p>` +
    (p.cards.length ? `<p><small>Cards: ${esc(p.cards.join(", "))}</small></p>` : "") +
    (p.missing.length ? `<p class="rej">Not in the deck: ${esc(p.missing.join(", "))}</p>` : "") +
    (p.depends_on.length ? `<p><small>Depends on: ${esc(p.depends_on.join("; "))}</small></p>` : "") +
    (p.vulnerable_to.length ? `<p><small>Vulnerable to: ${esc(p.vulnerable_to.join("; "))}</small></p>` : "") + `</div>`;
  const ro = dm.reopen && dm.reopen.triggers.length ? dm.reopen : null;
  // The checks below were computed when the deck was built; a swap or a comment revision since then can make them stale.
  const asBuilt = !b.revision || b.revision.unsaved || !["original", "started_over"].includes(b.revision.source);
  const chosen = (s) => `<b>${esc(s.chosen)}</b><br><small>${esc(s.why)} ${esc(s.tradeoff)}</small>` +
    (s.rejected ? `<br><small class="rej">⚠ Not in the deck: ${esc(s.rejected)}</small>` : "");
  // Up front: what the deck is and the cards that make it itself. Everything else folds away.
  el.innerHTML = `
    <p class="eyebrow">Design mode · built from the commander outward</p>
    <h3>${esc(c.name || b.info.names[0])}</h3>
    ${dm.curated ? "" : `<p class="warn">Curation didn't run, so this is the code-built draft with the scorer's reasons.</p>`}
    ${asBuilt ? `<p class="warn">${dm.rechecked ? "Changed since the build: the code checks below (packages, isolated cards, closing-path cards, essentials) are re-checked against the deck as it is now. Claude's notes, signature picks and the reopen still describe the deck as built." : "These checks describe the deck as Design mode built it. Swaps and comment revisions since then aren't reflected: cards named below may have left the deck, and new cards aren't checked."}</p>` : ""}
    <p class="pitch">${esc(c.design_identity || br.interpretation.claim)}</p>
    ${(c.caveats || []).map((x) => `<p class="warn">⚠ ${esc(x)}</p>`).join("")}
    ${conflicts.map((x) => `<p class="warn">⚠ Conflict (${esc(x.check)}): ${esc(x.why)}</p>`).join("")}
    <div class="concept-grid two">
      <div><h4>Core loop</h4><p>${esc(c.core_loop || br.resource_loop)}</p>${c.win_plan ? `<h4>How it wins</h4><p>${esc(c.win_plan)}</p>` : ""}</div>
      <div><h4>Signature choices</h4>${dm.signature.length ? `<ul class="sig">${dm.signature.map((s) =>
        `<li><b>${esc(s.name)}</b> <span class="role">${esc(s.role)}</span>${s.purpose ? ` <span class="claim">${esc(s.purpose)}</span>` : ""}<br>${esc(s.concept_link)}${s.over ? ` <i>Over ${esc(s.over)}.</i>` : ""}</li>`).join("")}</ul>`
        : `<p>None listed.</p>`}</div>
    </div>
    ${dm.design_brief ? `<details open><summary>Design brief${dm.brief_edited ? " (edited by you)" : ""}</summary><div class="concept-grid two">
      <div><h4>Main plan</h4><p>${esc(dm.design_brief.main_plan || "-")}</p><h4>Twist</h4>${dm.design_brief.twists.length ? `<ul>${dm.design_brief.twists.map((t) => `<li>${esc(t.how)}${t.story.claim ? ` <small>${esc(t.story.claim)}</small>` : ""}${t.cards.length ? ` <small>(${esc(t.cards.join(", "))})</small>` : ""}</li>`).join("")}</ul>` : "<p>None: the main plan is the only way to win.</p>"}</div>
      <div><h4>Big moments</h4><ul>${dm.design_brief.big_moments.map((m) => `<li><b>${esc(m.card)}</b> ${esc(m.why)}</li>`).join("") || "<li>None</li>"}</ul>
        <h4>Flavor anchors</h4><ul>${dm.design_brief.anchors.map((a) => `<li><b>${esc(a.card)}</b> ${esc(a.lore.claim)}${claimLabel(a.lore.label)}</li>`).join("") || "<li>None</li>"}</ul>
        ${(dm.brief_refused || []).length ? `<h4>Not in the deck</h4><ul>${dm.brief_refused.map((r) => `<li class="rej"><b>${esc(r.card)}</b> (${esc(r.label)}): ${esc(r.why)}</li>`).join("")}</ul>` : ""}</div>
    </div></details>` : ""}
    ${cb ? `<details><summary>Creative brief: what must survive</summary><div class="concept-grid two">
      <div><h4>Promise</h4><p>${esc(cb.promise)}</p><h4>Metaphor</h4><p>${esc(cb.metaphor)}</p><h4>Not the predictable list</h4><p>${esc(cb.distinction)}</p></div>
      <div><h4>Essentials</h4><ul>${(dm.essentials || cb.essentials).map(essLi).join("")}</ul>${cb.interactions.length ? `<h4>Intended interactions</h4><ul>${cb.interactions.map((i) => `<li>${esc(i.how)}${i.cards.length ? ` <small>(${esc(i.cards.join(", "))})</small>` : ""}</li>`).join("")}</ul>` : ""}</div>
    </div></details>` : ""}
    ${dm.closing_paths ? `<details><summary>How it wins: primary and backup paths</summary><div class="concept-grid two">${pathBlock("Primary path", dm.closing_paths.primary)}${pathBlock("Backup path", dm.closing_paths.backup)}</div>
      ${dm.closing_paths.short.length ? `<p class="rej">Win-path jobs under target: ${esc(dm.closing_paths.short.join(", "))}</p>` : ""}<p><small>${esc(dm.closing_paths.note)}</small></p></details>` : ""}
    ${(dm.packages || []).length ? `<details><summary>Cohesion: packages and how the cards connect (${dm.packages.length})</summary>
      <div class="concept-grid two">${dm.packages.map(pkgBlock).join("")}</div>
      ${loose.length ? `<h4>Other relationships</h4><ul>${loose.map(relLi).join("")}</ul>` : ""}
      ${(dm.isolated || []).length ? `<p class="rej">Theme cards tied to nothing: ${esc(dm.isolated.join(", "))}</p>` : ""}
      ${dm.on_type ? `<p><small>${dm.on_type.cards} of ${dm.on_type.theme_slots} theme cards share the commander's creature types (descriptive, not a goal).</small></p>` : ""}
      <p><small>Relationships are Claude's claims. “Card text quoted” means code found a quoted phrase from each card in its rules text: evidence, not a rules proof. “Tied to nothing” and “weakly connected” also count the scorer's links: name-only, inferred, not checked by code.</small></p></details>` : ""}
    <details><summary>Identity brief: what Claude read in the commander</summary>
      <div class="concept-grid two">
        <div><h4>Mechanics</h4><p>${esc(br.mechanical_thesis)}</p><ul>${br.tone.map(claimLi).join("")}${br.lore.map(claimLi).join("")}${claimLi(br.interpretation)}</ul></div>
        <div><h4>Risks</h4><ul>${br.risks.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
          ${(dm.excluded || []).length ? `<h4>Clashes to avoid</h4><ul>${dm.excluded.map((x) => `<li><b>${esc(x.term)}</b>: ${esc(x.why || "")}</li>`).join("")}</ul>` : ""}</div>
      </div></details>
    <details><summary>Directions considered (chose ${esc(id.directions.chosen)})</summary>
      <div class="concept-grid">${["A", "B", "C"].map(dir).join("")}</div><p>${esc(id.directions.why)}</p></details>
    ${dm.selections.length ? `<details><summary>Choices by job (${dm.selections.length})</summary><table class="compare sel">
      <tr><th>Job</th><th>Strongest</th><th>Most thematic</th><th>Balanced</th><th>Chosen</th></tr>
      ${dm.selections.map((s) => `<tr><td>${esc(s.job)}<br><small>${esc(s.function)}</small></td><td>${esc(s.strongest)}</td><td>${esc(s.most_thematic)}</td><td>${esc(s.balanced)}</td>
        <td>${chosen(s)}</td></tr>`).join("")}</table></details>` : ""}
    ${dm.alternatives.length ? `<details><summary>Alternatives worth considering (${dm.alternatives.length})</summary><ul>${dm.alternatives.map((a) =>
      `<li><b>${esc(a.name)}</b> <span class="claim">${esc(a.kind.replace("_", " "))}</span> instead of ${esc(a.instead_of)}: ${esc(a.tradeoff)}</li>`).join("")}</ul></details>` : ""}
    ${(dm.custom_gaps || []).length ? `<details><summary>Custom-card gaps (${dm.custom_gaps.length}): not real cards</summary><ul>${dm.custom_gaps.map((g) =>
      `<li><span class="claim model-recall">CUSTOM</span> ${g.job ? `<b>${esc(g.job)}</b>: ` : ""}${esc(g.missing)}<br><i>Playtest idea: ${esc(g.idea)}</i></li>`).join("")}</ul></details>` : ""}
    ${ro ? `<details><summary>Reopen: ${ro.ran ? `one repair pass, ${ro.applied.length} swap${ro.applied.length === 1 ? "" : "s"}` : "didn't run"}${ro.still_failing.length ? `, ${ro.still_failing.length} still failing` : ""}</summary><ul>
      ${ro.triggers.map((f) => `<li>Check failed · ${esc(f.check)}: ${esc(f.detail)}</li>`).join("")}
      ${ro.applied.map((a) => `<li>Swapped ${esc(a.cut)} for <b>${esc(a.add)}</b>: ${esc(a.why)}</li>`).join("")}
      ${ro.package_edits.map((e) => `<li>Package edit (${esc(e.action)}) ${esc(e.package || e.job)}${e.into ? ` into ${esc(e.into)}` : ""}: ${esc(e.why)}</li>`).join("")}
      ${ro.rejected.filter((r) => !r.add).map((r) => `<li class="rej">Package edit refused (${esc(r.action || "")}) ${esc(r.package || r.job || "")}: ${esc(r.reason)}</li>`).join("")}
      ${(ro.essentials || []).map((e) => `<li>Essential ${esc(e.what)}: ${esc(e.before.status || "-")} → ${esc(e.status || "not stated")}${e.why ? ` (${esc(e.why)})` : ""}${e.expressed === false ? ` · <span class="rej">no card in the deck</span>` : ""}</li>`).join("")}
      ${(ro.signature || []).map((s) => `<li${s.status === "cut" || s.status === "changed" ? ` class="rej"` : ""}>Signature ${esc(s.kind)} · ${esc(s.what)}: ${esc(s.status)}${s.why ? ` (${esc(s.why)})` : ""}</li>`).join("")}
      ${ro.statuses.map((s) => `<li>${esc(s.check)}: ${esc(s.status)} · ${esc(s.why)}</li>`).join("")}
      ${ro.still_failing.map((f) => `<li class="rej">${f.new ? "New after the repair" : "Still failing"} · ${esc(f.check)}: ${esc(f.detail)}</li>`).join("")}
    </ul></details>` : ""}
    <details><summary>Validation &amp; confidence${(() => { const n = rep.issues.length + rep.limitations.length + dm.rejected.length + (rep.baggage || []).length; return n ? ` (${n} notes)` : ""; })()}</summary><ul>
      <li>${rep.total} cards${rep.issues.length ? ": " + esc(rep.issues.join("; ")) : `, legal at bracket ${b.bracket}`}</li>
      <li>Roles: ${rep.roles.map((r) => `${esc(r.role)} ${r.have}/${r.target}`).join(" · ")}</li>
      <li>Jobs: ${rep.jobs.map((j) => `${esc(j.name)} ${j.have} (target ${j.min}–${j.max})`).join(" · ")}</li>
      <li>Combo check: ${esc(rep.combo_check)}</li>
      ${dm.self_scored ? `<li>${dm.self_scored} added card${dm.self_scored === 1 ? " was" : "s were"} self-scored: Claude scored ${dm.self_scored === 1 ? "it" : "them"} when adding; the scorer never rated ${dm.self_scored === 1 ? "it" : "them"}.</li>` : ""}
      ${rep.audit ? `<li>Flavor density ${Math.round(100 * rep.audit.coverage)}% (descriptive, not a goal) · a key card in the first 10 cards in ${Math.round(100 * rep.audit.consistency)}% of games${rep.audit.distinct_share != null ? ` · ${Math.round(100 * rep.audit.distinct_share)}% of the deck outside EDHREC's top 60` : ""}</li>` : ""}
      ${rep.audit ? rep.audit.reasons.map((x) => `<li class="rej">${esc(x)}</li>`).join("") : ""}
      ${rep.depth && Object.keys(rep.depth.jobs || {}).length ? `<li>Pool depth (legal cards each job's searches reach): ${Object.entries(rep.depth.jobs).map(([j, n]) => `${esc(j)} ${n}`).join(" · ")}</li>` : ""}
      ${(rep.baggage || []).map((x) => `<li class="rej">⚠ ${esc(x.name)} mentions ${esc(x.term)} (${esc(x.where.replace("_", " "))})${x.kept_why ? `: kept because ${esc(x.kept_why)}` : ""}</li>`).join("")}
      <li>${rep.recall_claims} of ${rep.claims} identity claims come from Claude's memory and aren't verified.</li>
      ${rep.edhrec_date ? `<li>EDHREC data fetched ${esc(rep.edhrec_date)}.</li>` : ""}
      ${rep.limitations.map((l) => `<li class="rej">${esc(l)}</li>`).join("")}
      ${dm.rejected.map((r) => `<li class="rej">Rejected ${esc(r.add || "")}${r.cut ? ` for ${esc(r.cut)}` : ""}: ${esc(r.reason)}</li>`).join("")}
      <li><i>${esc(rep.note)}</i></li></ul></details>
    <p class="meta">${Object.entries(rep.calls).map(([k, v]) => `${esc(k)} ${v.cached ? "cached" : `${v.billing === "subscription" ? "your Claude plan" : "$" + v.cost_usd.toFixed(2)} · ${v.seconds}s`}`).join(" · ")}</p>`;
}

const SCORE_NAMES = { M: "Mechanics", T: "Theme", E: "Experience", R: "Role", D: "Distinctive" };
function designChip(e) {
  const s = e.scores || {}, warn = (e.baggage || []).length || e.purpose_ok === false;
  const tip = Object.keys(SCORE_NAMES).filter((k) => k in s).map((k) => `${SCORE_NAMES[k]} ${s[k]}/5`).join(" · ") +
    (e.purpose ? `\nPurpose: ${e.purpose}` : "") +
    (e.self_scored ? "\n* Self-scored: Claude scored this card when it added it; the scorer never rated it" : "") +
    (e.purpose_ok === false ? "\n⚠ No defensible purpose: too few candidates passed the purpose check" : "") +
    (e.jobs.length ? `\nJobs: ${e.jobs.join(", ")}` : "") + (e.found_by.length ? `\nFound by: ${e.found_by.join(", ")}` : "") +
    ((e.verified || []).length ? `\nConcept words on the card: ${e.verified.join(", ")}` : "") +
    (e.world ? `\nFirst printed in the commander's world (${e.world}); not a theme link by itself` : "") +
    ((e.baggage || []).length ? `\n⚠ Clashes with the concept: ${e.baggage.join(", ")}` : "");
  return `<span class="mtrd${warn ? " bag" : ""}" title="${esc(tip)}">${Math.round(e.total)}${e.self_scored ? "*" : ""}${warn ? " ⚠" : ""}</span>`;
}

// ------------------------------------------------------------------ step 3: the deck page
// Name and actions on top, then three columns: the card you picked with its swaps, the deck (text, picture grid or
// picture stacks), and the numbers next to a Wizards precon. Yellow always means "look here".
const savedView = (key, options, fallback) => {
  try { const v = localStorage.getItem(key); return options.some(([k]) => k === v) ? v : fallback; } catch { return fallback; }
};
state.view = savedView("deckView", VIEWS, "text");
state.group = savedView("deckGroup", GROUPINGS, "job");
state.sel = null;    // the picked card's name, or "look:…" for a yellow row
state.alts = null;   // swaps for the picked card: { name, key, list | error | locked }

const rangeText = ([lo, hi]) => (lo === hi ? `${lo}` : `${lo} to ${hi}`);
const deckKey = () => state.build.deck.map((e) => e.name).join("|") + (state.designing || state.revising ? "|busy" : "");

function ruleChecks() {
  const b = state.build, rep = b.report, total = deckTotal(), checks = [];
  checks.push(total === 100 ? ["ok", "Exactly 100 cards, singleton, inside color identity"] : ["warn", `${total} cards`]);
  rep.issues.forEach((i) => checks.push(["warn", i]));
  checks.push(["ok", `${rep.game_changers.length} Game Changers (bracket ${b.bracket} allows ${b.bracket <= 2 ? 0 : b.bracket === 3 ? 3 : "any"})`]);
  checks.push([rep.tutors <= 1 || b.bracket >= 4 ? "ok" : "info", `${rep.tutors} non-land tutor${rep.tutors === 1 ? "" : "s"}`]);
  (rep.combos || []).forEach((c) => c.cards.length
    ? checks.push([c.size <= 2 && c.infinite && (b.bracket <= 2 || (b.bracket === 3 && !["S", "P", "O", "C", "E"].includes(c.bracket_tag))) ? "warn" : "info", `${c.size}-card combo${c.bracket_tag ? ` [${c.bracket_tag}: ${COMBO_TAGS[c.bracket_tag] || c.bracket_tag}]` : ""}: ${c.cards.join(" + ")} → ${c.produces.slice(0, 2).join(", ")}`])
    : checks.push(["info", c.produces[0]]));
  if (!(rep.combos || []).length) checks.push(["ok", "No combos found by Commander Spellbook"]);
  const said = ["100 cards", "singleton", "color identity", "Game Changers", "2-card combo"];  // shown above
  const bodiesLow = ((rep.rules || {}).warnings || []).some((w) => w.rule === "bodies");
  if ((rep.rules || {}).bodies && !bodiesLow) checks.push(["ok", rep.rules.bodies]);
  if (rep.trigger) checks.push([rep.trigger.count < 7 ? "warn" : "info", rep.trigger.line]);
  if (rep.web) checks.push([rep.web.flag === "low" ? "warn" : "info", rep.web.line]);
  if (rep.web && rep.web.balance_line) checks.push([rep.web.packages.some((p) => p.balance && p.balance !== "ok") ? "info" : "ok", rep.web.balance_line]);
  if (rep.salt) checks.push(["info", rep.salt]);
  if (rep.playtest_line) checks.push([rep.playtest_line.includes("stale") ? "warn" : "info", rep.playtest_line]);
  if (b.review && b.review.review) checks.push(["info", `Review file: ${b.review.review} · your notes go in ${b.review.feedback}`]);
  ((rep.rules || {}).warnings || []).filter((w) => !said.includes(w.rule)).forEach((w) => checks.push(["warn", w.detail]));
  ((rep.rules || {}).fixed || []).forEach((f) => checks.push(["info", `Fixed by rule (${f.detail}): ${f.cut || ""}${f.cut && f.add ? " → " : ""}${f.add || ""}`]));
  return checks;
}

const deckTotal = () => 1 + (state.build.info.partner ? 1 : 0) + state.build.deck.reduce((a, e) => a + e.qty, 0);

// Everything yellow on the page: numbers outside the range they're compared with, and rule warnings.
function looks() {
  const rep = state.build.report, prof = rep.profile, out = [];
  rep.comparison.filter((r) => r.flag !== "ok").forEach((r) => {
    const [lo, hi] = r.precon_range, w = METRIC_WORDS[r.metric], low = r.flag === "low";
    const n = w ? Math.max(1, Math.ceil(low ? lo - r.value : r.value - hi)) : 0, many = (k) => w[k === 1 ? 0 : 1];
    const title = !w ? `${r.metric} is ${low ? "low" : "high"}` : low ? `Room for ${n === 1 ? "one" : n} more ${many(n)}` : `${COUNT_WORDS[n] || n} ${many(n)} over the range`;
    const who = prof && r.tuned ? `The tuned target is ${rangeText(r.precon_range)}` : `Wizards ships ${rangeText(r.precon_range)} in a precon`;
    out.push({ id: "look:" + r.metric, title, label: title, pile: METRIC_SLOT[r.metric], slot: low ? METRIC_SLOT[r.metric] : null,
      why: `${w ? `The deck has ${r.value} ${many(r.value)}` : `This deck's ${r.metric.toLowerCase()} is ${r.value}`}. ${who}.`,
      note: ["Ramp", "Card draw", "Removal", "Board wipes"].includes(r.metric) ? "Cards are counted by the main thing they do, so a pile can show a different number." : "",
      how: w ? (low ? "To make room, pick a card you would give up and look through its swaps." : "To trim, pick one and look through its swaps.") : "" });
  });
  ruleChecks().filter(([k]) => k === "warn").forEach(([, text], i) => out.push({ id: "look:rule:" + i, title: "Rules check", label: text, why: text, note: "", how: "" }));
  return out;
}

function renderStep3() {
  const b = state.build;
  if (state.selFor !== b.build_id) { state.selFor = b.build_id; state.sel = null; state.alts = null; state.adding = null; }
  if (state.sel && !state.sel.startsWith("look:") && !b.deck.some((e) => e.name === state.sel)) state.sel = null;
  renderHead();
  renderTools();
  renderTuned();
  if (b.playtesting && !state.playtesting) { state.playtesting = true; pollPlaytest(b.build_id).then((res) => { state.build = res; state.playtesting = false; renderStep3(); }).catch((e) => { state.playtesting = false; renderPlaytest(); toast(e.message, true); }); }
  renderPlaytest();
  renderDeck();
  renderPick();
  if (state.sel && altBody(state.sel) && (!state.alts || state.alts.name !== state.sel || state.alts.key !== deckKey())) loadAlts(state.sel);
  renderConcept();
  renderRevise();
  renderSide();
}

function renderHead() {
  const b = state.build, info = b.info, rep = b.report, n = looks().length;
  const themeLabel = (info.themes.find((t) => t.slug === b.theme) || {}).label || b.theme || "No specific theme";
  const nTag = (t) => b.deck.filter((e) => e.tag === t).length;
  const rev = b.revision ? `${b.revision.name} · ${SOURCE_LABEL[b.revision.source] || ""}${b.revision.unsaved ? " · unsaved changes" : ""}` : "Not saved";
  const to = b.bracket < 3 ? 3 : 4;
  $("#deckHead").innerHTML = `
    <div class="title">
      <h1>${esc(info.names.join(" + "))}</h1>
      <p class="meta">${esc(themeLabel)}, bracket ${b.bracket}, ${deckTotal()} cards. <span class="badge ${n ? "look" : ""}">${n ? `${COUNT_WORDS[n] || n} thing${n === 1 ? "" : "s"} to look at` : "Nothing left to look at"}</span></p>
      <p class="sub">${ciPips(info.color_identity)} &nbsp;${esc(rev)} · ${esc(b.bracket_name)} · ${esc(b.creativity_name)} · ${rep.game_changers.length} Game Changers${b.creativity ? ` · ${nTag("engine")} engine, ${nTag("spice")} spice` : ""} · ${b.pool_size} cards considered</p>
    </div>
    <div class="btns">
      <button class="primary" id="playtestBtn" title="Simulated games against Wizards precons, then flavor-first swaps for the holes found">Playtest 1,000 games</button>
      ${b.bracket < 4 ? `<button class="ghost" id="tune" title="Tuned mode: ordered swaps toward a stronger bracket">Tune to bracket ${to}</button>` : ""}
      <button class="ghost" id="copy">Export list</button>
    </div>
    <div class="deck-more">
      <button class="quiet" id="saveRev">${b.revision && !b.revision.unsaved ? "Saved" : "Save revision"}</button>
      <button class="quiet" id="rebuild">Start over</button>
      <button class="quiet" id="auditThis" title="Check this deck against the primer">Audit this deck</button>
      <button class="quiet" id="back2">Change theme and power</button>
      <button class="quiet" id="dl">Download .txt</button>
      <label class="sr" for="playtestTarget">Playtest target, percent of games on pace</label>
      <input id="playtestTarget" type="number" min="1" max="100" step="1" placeholder="Playtest target %" title="Target share of games on pace (blank: as good as 3 in 4 Wizards precons)">
    </div>`;
  $("#rebuild").onclick = () => startOver("");
  $("#saveRev").onclick = async () => {
    if (b.revision && !b.revision.unsaved) return toast("Already saved: make a change first");
    try {
      state.build = await api("/api/revisions/save", { build_id: b.build_id });
      renderStep3();
      toast("Saved as a revision: My decks");
    } catch (e) { toast(e.message, true); }
  };
  if ($("#tune")) $("#tune").onclick = async () => {
    if (!(await ask(`Tune this deck to bracket ${to}? It makes ordered swaps (mana, then card draw and interaction, then the engine, then Game Changers the bracket allows), fixes the counts to the bracket-${to} target, and saves it as a revision. Your pet cards and your own swaps stay.`, `Tune to ${to}`))) return;
    showLoading([`Reading what bracket-${to} decks play with this commander`, "Swapping in stages: mana, draw and interaction, engine, Game Changers", `Fixing the counts to the bracket-${to} target`]);
    try {
      state.build = await api("/api/tune", { build_id: b.build_id, bracket: to });
      renderStep3();
      toast(`Tuned to bracket ${to}: ${state.build.tuned.swaps.length} swaps, saved as a revision`);
    } catch (e) { toast(e.message, true); } finally { hideLoading(); }
  };
  $("#playtestBtn").onclick = async () => {
    const v = $("#playtestTarget").value.trim();
    const target = v ? Math.min(100, Math.max(1, +v)) / 100 : null;
    if (!(await ask(`Playtest this deck? A code model plays simulated games against WotC precons, looks for holes, and swaps flavor-first to fill them${target ? ` until ${Math.round(100 * target)}% of games are on pace` : " until it's as good as 3 in 4 WotC precons"}. Swaps are saved as a revision you can undo; your pet cards, picks and tuned cards stay.`, "Playtest"))) return;
    runPlaytest(target);
  };
  $("#back2").onclick = () => goto(2);
  $("#auditThis").onclick = () => auditDeck(b.decklist, Math.min(4, b.bracket));
  $("#copy").onclick = async () => {
    try { await navigator.clipboard.writeText(b.decklist); toast("Decklist copied: paste it into Moxfield or Archidekt"); }
    catch { toast("Couldn't access the clipboard; use Download instead", true); }
  };
  $("#dl").onclick = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([b.decklist + "\n"], { type: "text/plain" }));
    a.download = info.names[0].toLowerCase().replace(/[^a-z0-9]+/g, "-") + "-precon.txt";
    a.click();
  };
}

function renderTools() {
  const b = state.build, seg = (what, on, soft) => ([k, name]) => `<button type="button" class="seg${soft ? " soft" : ""}" data-${what}="${k}" aria-pressed="${on === k}">${name}</button>`;
  $("#deckTools").innerHTML = `<span>View</span>${VIEWS.map(seg("view", state.view)).join("")}
    <span class="next">Group by</span>${GROUPINGS.map(seg("group", state.group, true)).join("")}
    ${b.design || b.mode === "design" ? `<button type="button" class="quiet" id="whyDeck">Why this deck</button>` : ""}`;
  if ($("#whyDeck")) $("#whyDeck").onclick = () => $("#concept").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}
$("#deckTools").addEventListener("click", (ev) => {
  const t = ev.target.closest("[data-view], [data-group]");
  if (!t) return;
  const key = t.dataset.view ? "view" : "group";
  state[key] = t.dataset[key];
  try { localStorage.setItem(key === "view" ? "deckView" : "deckGroup", state[key]); } catch { /* private mode: not remembered */ }
  renderTools();
  renderDeck();
  const same = $(`#deckTools [data-${key}="${state[key]}"]`);
  if (same) same.focus({ preventScroll: true });
});

function deckGroups() {
  const b = state.build, L = looks(), sorted = (rows) => rows.sort((x, y) => x.mv - y.mv || x.name.localeCompare(y.name));
  const split = (defs, keyOf) => defs.map(([key, name]) => ({ key, name, rows: sorted(b.deck.filter((e) => keyOf(e) === key)) }));
  let groups;
  if (state.group === "type") groups = split(TYPES, (e) => e.type);
  else if (state.group === "mv") groups = split(MV_PILES, (e) => (e.slot === "land" ? "land" : String(Math.min(e.mv, 7))));
  else groups = split(PILES, (e) => e.slot).map((g) => Object.assign(g, { looks: L.filter((l) => l.slot === g.key), flag: L.some((l) => l.pile === g.key) }));
  return groups.filter((g) => g.rows.length || (g.looks || []).length);
}

function renderDeck() {
  const b = state.build, info = b.info, text = state.view === "text", on = (id) => `aria-pressed="${state.sel === id}"`;
  const count = (e) => (e.qty > 1 ? "×" + e.qty : e.slot === "land" ? "" : e.mv);
  const tags = (e) => `${TAG_WORD[e.tag] ? `<span class="tg">${TAG_WORD[e.tag]}</span>` : ""}${e.game_changer ? '<span class="tg">Game Changer</span>' : ""}${e.total != null ? designChip(e) : ""}`;
  const card = text
    ? (e) => `<button type="button" class="row ${state.swapped.has(e.name) ? "swapped" : ""}" data-name="${esc(e.name)}" data-img="${esc(img(e.image))}" ${on(e.name)}><span class="name">${esc(e.name)}${tags(e)}</span><span class="mv">${count(e)}</span></button>`
    : (e) => `<button type="button" class="tile" data-name="${esc(e.name)}" data-img="${esc(img(e.image))}" ${on(e.name)} aria-label="${esc(e.name)}"><span class="nm">${esc(e.name)}</span>${e.image ? `<img src="${esc(img(e.image))}" alt="" loading="lazy" decoding="async">` : ""}${e.qty > 1 ? `<span class="q">×${e.qty}</span>` : ""}</button>`;
  const look = (l) => text ? `<button type="button" class="row look" data-look="${esc(l.id)}" ${on(l.id)}><span class="name">${esc(l.label)}</span></button>`
    : `<button type="button" class="tile look" data-look="${esc(l.id)}" ${on(l.id)}><span class="nm">${esc(l.label)}</span></button>`;
  const leader = (c) => text
    ? `<button type="button" class="row" data-art-name="${esc(c.deck_name)}" data-img="${esc(img(c.image))}" title="Change art"><span class="name">${esc(c.name)}</span><span class="mv">${Math.round(c.cmc)}</span></button>`
    : `<button type="button" class="tile" data-art-name="${esc(c.deck_name)}" data-img="${esc(img(c.image))}" title="Change art" aria-label="${esc(c.name)}, change art"><span class="nm">${esc(c.name)}</span><img src="${esc(img(c.image))}" alt="" loading="lazy" decoding="async"></button>`;
  const wrap = (rows) => (text ? rows : `<div class="tiles">${rows}</div>`);
  const leaders = [info.commander, info.partner].filter(Boolean);
  $("#decklist").className = "decklist " + state.view;
  $("#decklist").innerHTML = `<section class="section"><h2><span>Commander</span><span>${leaders.length}</span></h2>${wrap(leaders.map(leader).join(""))}</section>` +
    deckGroups().map((g) => `<section class="section${g.flag ? " look" : ""}"><h2><span>${g.name}</span><span>${g.rows.reduce((a, e) => a + e.qty, 0)}</span></h2>${wrap(g.rows.map(card).join("") + (g.looks || []).map(look).join(""))}</section>`).join("");
  preload(b.deck.map((e) => img(e.image)));
}

function select(id) {
  state.sel = id || null;
  state.adding = null;
  document.querySelectorAll("#decklist [aria-pressed]").forEach((el) => el.setAttribute("aria-pressed", String((el.dataset.name || el.dataset.look) === state.sel)));
  renderPick();
  if (state.sel && altBody(state.sel)) loadAlts(state.sel);
  if (state.sel && matchMedia("(max-width: 900px)").matches) $("#pick").scrollIntoView({ behavior: "smooth", block: "start" });
}
$("#decklist").addEventListener("click", (ev) => {
  const t = ev.target.closest("[data-look], [data-name], [data-art-name]");
  if (!t) return;
  const adding = state.adding && state.adding.data && !state.adding.data.refused ? state.adding.data.card.name : null;
  if (adding && t.dataset.name) ask(`Put ${adding} in for ${t.dataset.name}?`, "Swap").then((yes) => yes && addIn(t.dataset.name));
  else if (t.dataset.artName) openArt(t.dataset.artName);
  else select(t.dataset.look || t.dataset.name);
});
$("#decklist").addEventListener("error", (ev) => { if (ev.target.tagName === "IMG") ev.target.remove(); }, true);  // the name shows instead
bindPreview($("#decklist"));
bindPreview($("#pick"));

// ------------------------------------------------------------------ the picked card and its swaps
// What to ask the server for: a card's own swaps, or cards for a job a yellow row says the deck is short of.
function altBody(id) {
  if (!id.startsWith("look:")) return { name: id };
  const l = looks().find((x) => x.id === id);
  return l && l.slot && l.slot !== "land" ? { role: l.slot } : null;
}

async function loadAlts(name) {
  const buildId = state.build.build_id, key = deckKey(), body = altBody(name);
  state.alts = { name, key };
  if (state.designing || state.revising) { state.alts.locked = "Claude is still working on this deck. Swaps unlock when it's done."; return renderPick(); }
  renderPick();
  let got;
  try { const r = await api("/api/alternatives", Object.assign({ build_id: buildId }, body)); got = { list: r.alternatives, cut: r.cut || null }; } catch (e) { got = { error: e.message }; }
  if (!state.build || state.build.build_id !== buildId || !state.alts || state.alts.name !== name || state.alts.key !== key) return;
  Object.assign(state.alts, got);
  renderPick();
}

function altsHtml(id, head, fine, none) {
  const a = state.alts;
  if (!a || a.name !== id || !(a.list || a.error || a.locked)) return `<p class="fine">Finding swaps…</p>`;
  if (a.locked || a.error) return `<p class="fine">${esc(a.locked || a.error)}</p>`;
  if (!a.list.length) return `<p class="fine">${esc(none)}</p>`;
  return `<h3>${esc(head)}</h3>
    <p class="fine">${esc(a.cut ? `Each one takes the place of ${a.cut}, the weakest theme card. ` : "")}${esc(fine)}</p>
    <div class="ideas">${a.list.map((x, i) => `<div class="idea" data-img="${esc(img(x.image))}">
      <div class="head"><strong>${esc(x.name)}</strong><span class="kind">${KIND[x.tag] || ""} ${mana(x.mana_cost)}</span></div>
      <p>${esc(x.why || "Fits the slot.")}</p>
      <p class="effect">${(x.impact || []).length ? impactLines(x.impact) : "No count leaves its range."}</p>
      <button type="button" class="swap-btn" data-swap="${i}">Swap in ${esc(x.name)}</button></div>`).join("")}</div>`;
}

// ------------------------------------------------------------------ adding a card by name
async function startAdd(name) {
  $("#topResults").hidden = true;
  $("#topSearch").value = "";
  if (!state.build || $("#step3").hidden) return;
  if (state.designing || state.revising || state.playtesting) return toast("The deck is still being worked on. Add a card once it's done.");
  const buildId = state.build.build_id, mine = (state.adding = { name });
  state.sel = null;
  document.querySelectorAll("#decklist [aria-pressed=true]").forEach((el) => el.setAttribute("aria-pressed", "false"));
  renderPick();
  if (matchMedia("(max-width: 900px)").matches) $("#pick").scrollIntoView({ behavior: "smooth", block: "start" });
  try {
    const data = await api("/api/add/options", { build_id: buildId, name });
    if (state.adding !== mine || state.build.build_id !== buildId) return;
    mine.data = data;
  } catch (e) {
    if (state.adding === mine) state.adding = null;
    toast(e.message, true);
  }
  renderPick();
}

function renderAdding() {
  const el = $("#pick"), a = state.adding, d = a.data;
  if (!d) { el.innerHTML = `<p class="job">Add a card</p><h2>${esc(a.name)}</h2><p class="fine">Checking it against this deck…</p>`; return; }
  const c = d.card, pile = (PILES.find(([k]) => k === d.slot) || [0, ""])[1], pileOf = (k) => (PILES.find(([x]) => x === k) || [0, ""])[1];
  el.innerHTML = `<p class="job ${d.refused ? "look" : ""}">${d.refused ? "Can't go in" : `Add a card · counts as ${esc(pile.toLowerCase())}`}</p>
    <h2 data-img="${esc(img(c.image))}">${esc(c.name)}</h2>
    <p class="fine">${esc(c.type_line)} ${mana(c.mana_cost)}</p>
    <p class="why rules">${esc(c.oracle_text)}</p>
    ${d.refused ? `<p class="why">${esc(c.name)} can't go in this deck: ${esc(d.refused)}.</p>` : d.cuts.length ? `<h3>What should it replace?</h3>
      <p class="fine">These are the weakest cards it could take the place of. Or click any card in the deck to cut that one.</p>
      <div class="ideas">${d.cuts.map((x) => `<div class="idea" data-img="${esc(img(x.image))}">
        <div class="head"><strong>${esc(x.name)}</strong><span class="kind">${esc(pileOf(x.slot))}</span></div>
        <p>${esc(x.why)}</p>
        <p class="effect">${x.impact.length ? impactLines(x.impact) : "No count leaves its range."}</p>
        <button type="button" class="swap-btn" data-cutfor="${esc(x.name)}">Cut ${esc(x.name)}</button></div>`).join("")}</div>`
      : `<p class="fine">Click any card in the deck to cut it for this one.</p>`}
    <div class="acts" style="margin-top:12px"><button type="button" class="ghost small" data-cancel>${d.refused ? "Close" : "Cancel"}</button></div>`;
}

async function addIn(cut) {
  const name = state.adding.data.card.name, buttons = $("#pick").querySelectorAll(".swap-btn");
  buttons.forEach((x) => (x.disabled = true));
  toast(`Adding ${name}… re-checking combos`);
  try {
    state.build = await api("/api/swap", { build_id: state.build.build_id, old: cut, new: name, reslot: true });
    state.adding = null;
    state.whyFor = state.build.why || null;
    state.swapped.add(name);
    state.sel = name;
    renderStep3();
    toast(`${cut} → ${name}`);
  } catch (e) { toast(e.message, true); buttons.forEach((x) => (x.disabled = false)); }
}

async function undoSwap(name) {
  try {
    const res = await api("/api/swap/undo", { build_id: state.build.build_id, name });
    state.build = res;
    state.swapped.delete(name);
    state.whyFor = null;
    state.sel = res.undone.back;
    renderStep3();
    toast(`${res.undone.back} is back in`);
  } catch (e) { toast(e.message, true); }
}

function renderPick() {
  const el = $("#pick"), b = state.build, L = looks();
  if (state.adding) return renderAdding();
  const l = state.sel && state.sel.startsWith("look:") ? L.find((x) => x.id === state.sel) : null;
  const e = state.sel && !l ? b.deck.find((x) => x.name === state.sel) : null;
  if (l) {
    el.innerHTML = `<p class="job look">Look here</p><h2>${esc(l.title)}</h2><p class="why">${esc(l.why)}</p>${l.note ? `<p class="fine">${esc(l.note)}</p>` : ""}
      ${altBody(l.id) ? altsHtml(l.id, `${(PILES.find(([k]) => k === l.slot) || [0, "Cards"])[1]} that fit this deck`, "", "Nothing unused in this deck's pool does that job. Add a card by name from the search at the top.")
        : l.how ? `<p class="fine">${esc(l.how)}</p>` : ""}
      ${L.length > 1 ? `<div class="acts"><button type="button" class="ghost small" data-look="">See all ${L.length}</button></div>` : ""}`;
    return;
  }
  if (!e) {
    state.sel = null;
    el.innerHTML = L.length
      ? `<p class="job look">Look here</p><h2>${COUNT_WORDS[L.length] || L.length} thing${L.length === 1 ? "" : "s"} to look at</h2>
        <ul class="looks">${L.map((x) => `<li><button type="button" data-look="${esc(x.id)}">${esc(x.label)}</button></li>`).join("")}</ul>
        <p class="fine">Or click any card to see why it's here and what could take its place.</p>`
      : `<p class="job">Nothing picked</p><h2>Pick a card</h2><p class="why">Click any card to see why it's here and what could take its place.</p>`;
    return;
  }
  const pile = (PILES.find(([k]) => k === e.slot) || [0, ""])[1], mine = e.tag === "pick" && e.replaced;
  const unsaved = !b.revision || b.revision.unsaved, a = e.art;
  el.innerHTML = `<p class="job">${esc(pile)}${e.label && e.slot === "synergy" && e.label !== "synergy" ? ` · ${esc(e.label)}` : ""}${TAG_WORD[e.tag] && !mine ? ` · ${TAG_WORD[e.tag]}` : ""}${e.total != null ? designChip(e) : ""}</p>
    <h2>${esc(e.name)}</h2>
    <p class="why">${mine ? `You swapped this in for ${esc(e.replaced)}, so nothing will cut it later. ` : ""}${esc(e.why.charAt(0).toUpperCase() + e.why.slice(1))}${e.replaced && !["proven", "pick"].includes(e.tag) ? ` <i>(instead of ${esc(e.replaced)})</i>` : ""}</p>
    ${impactLines(e.impact)}
    ${mine && unsaved ? `<p class="fine">Not saved yet. Save revision keeps it.</p>` : ""}
    ${whyAsk(e)}
    <p class="fine">${a ? `Art: ${esc(a.set_name)} #${esc(a.number)}, ${esc(a.artist || "unknown artist")}${a.by === "you" ? ", your pick" : ""}. ` : ""}${e.qty > 1 ? `${e.qty} copies. ` : ""}</p>
    <div class="acts">${e.can_undo ? `<button type="button" class="ghost small" id="pickUndo">Undo swap</button>` : ""}<button type="button" class="ghost small" id="pickArt">Change art</button>
      ${["engine", "spice", "design"].includes(e.tag) ? `<button type="button" class="ghost small ${e.vote > 0 ? "on" : ""}" data-vote="1" aria-pressed="${e.vote > 0}">More like this</button>
        <button type="button" class="ghost small ${e.vote < 0 ? "on" : ""}" data-vote="-1" aria-pressed="${e.vote < 0}">Less like this</button>` : ""}</div>
    ${altsHtml(e.name, ALT_HEAD[e.slot] || ALT_HEAD.synergy, b.mode === "design" ? "Unplayed candidates that do the same job, best design score first." : "Ranked by the same scoring the builder uses.", "No unused alternatives left for this slot.")}`;
  el.querySelectorAll(".whyask").forEach((box) => {
    const send = async (body) => {
      const w = state.whyFor;
      state.whyFor = null;
      renderPick();
      if (!body) return;
      try {
        const r = await api("/api/why", { build_id: state.build.build_id, cut: w.cut, add: w.add, ...body });
        toast(r.suggested.length ? `Suggested a lesson for all decks: “${r.suggested[0]}”. Accept it in What I've learned to use it.` : r.saved ? "Got it" : "Nothing saved");
      } catch (err) { toast(err.message, true); }
    };
    box.querySelectorAll("[data-chip]").forEach((chip) => (chip.onclick = () => {
      if (chip.dataset.chip === "other") { const t = box.querySelector(".whytext"); t.hidden = false; t.focus(); return; }
      send({ chip: chip.dataset.chip });
    }));
    box.querySelector(".whytext").onkeydown = (ev) => { if (ev.key === "Enter" && ev.target.value.trim()) send({ text: ev.target.value.trim() }); };
    box.querySelector(".skip").onclick = () => send(null);
  });
}
$("#pick").addEventListener("click", (ev) => {
  const t = ev.target.closest("[data-look], [data-swap], [data-vote], [data-cutfor], [data-cancel], #pickArt, #pickUndo");
  if (!t) return;
  if (t.dataset.swap) swapIn(+t.dataset.swap);
  else if (t.dataset.cutfor) addIn(t.dataset.cutfor);
  else if ("cancel" in t.dataset) { state.adding = null; renderPick(); }
  else if (t.id === "pickUndo") undoSwap(state.sel);
  else if (t.dataset.vote) vote(state.sel, +t.dataset.vote);
  else if (t.id === "pickArt") openArt(state.sel);
  else select(t.dataset.look);
});

async function swapIn(i) {
  const a = state.alts, alt = a.list[i], name = a.cut || a.name, buttons = $("#pick").querySelectorAll(".swap-btn");
  buttons.forEach((x) => (x.disabled = true));
  toast(`Swapping in ${alt.name}… re-checking combos`);
  try {
    state.build = await api("/api/swap", { build_id: state.build.build_id, old: name, new: alt.name, tag: alt.tag, reslot: !!a.cut });
    state.whyFor = state.build.why || null;
    state.swapped.add(alt.name);
    state.sel = alt.name;
    renderStep3();
    toast(`${name} → ${alt.name}`);
  } catch (e) { toast(e.message, true); buttons.forEach((x) => (x.disabled = false)); }
}

function renderSide() {
  const b = state.build, rep = b.report, prof = rep.profile;
  renderEngine(b.engine, b.design && b.design.engine);
  $("#compare-title").textContent = prof ? "Next to the tuned target" : "Next to a Wizards precon";
  $("#compare-hint").textContent = prof
    ? `${prof.label}: lands, ramp, draw, removal, wipes and avg mana value use its target (${prof.source}); creatures use Wizards' precons. Yellow is outside the range.`
    : "The typical range across 75 Wizards precons from 2023 on. Yellow is outside it.";
  $("#compare").innerHTML = rep.comparison.map((r) => `<div class="cmp ${r.flag === "ok" ? "" : "look"}"><span>${esc(r.metric)}</span><span><b>${r.value}</b> of ${rangeText(r.precon_range)}</span></div>`).join("");

  const max = Math.max(...rep.curve.map((c) => Math.max(c.count, c.target)), 1), mv = (c) => `${c.mv}${c.mv === 7 ? "+" : ""}`;
  $("#curve").setAttribute("role", "img");
  $("#curve").setAttribute("aria-label", "Cards by mana value: " + rep.curve.map((c) => `${c.count} at ${mv(c)}`).join(", "));
  $("#curve").innerHTML = rep.curve.map((c) => `
    <div class="bar" title="Mana value ${mv(c)}: ${c.count} cards (precon about ${c.target})">
      <span class="n">${c.count}</span>
      <div class="fill" style="height:${Math.round((c.count / max) * 100)}px"></div>
      <div class="tick" style="bottom:${Math.round((c.target / max) * 100) + 23}px"></div>
      <span class="lbl">${mv(c)}</span>
    </div>`).join("");

  $("#checks").innerHTML = ruleChecks().map(([k, t]) => `<div class="check ${k}">${esc(t)}</div>`).join("");
  $("#briefs").innerHTML = rep.new_card_slots.map((s) => `<li><b>${esc(s.name)}</b><span>${esc(s.brief)}</span></li>`).join("");
  $("#notes").innerHTML = b.skeleton.notes.map((n) => `<li>${esc(n)}</li>`).join("") +
    `<li>Targets: ${b.skeleton.lands} lands (${b.skeleton.basics} basic) · ${b.skeleton.ramp} ramp · ${b.skeleton.draw} draw · ${b.skeleton.removal} removal · ${b.skeleton.wipe} wipes · ${b.skeleton.creatures} creatures</li>`;
}

function whyAsk(e) {
  const w = state.whyFor;
  if (!w || w.add !== e.name) return "";
  return `<div class="whyask"><small>Why ${esc(w.cut)} → ${esc(w.add)}? It helps the next build.</small>
    ${w.chips.map((c) => `<button type="button" class="chip" data-chip="${esc(c.id)}">${esc(c.label)}</button>`).join("")}
    <button type="button" class="chip" data-chip="other">Something else…</button>
    <input type="text" class="whytext" placeholder="Say why, then Enter" maxlength="200" hidden>
    <button type="button" class="linkish skip">Skip</button></div>`;
}

async function vote(name, v) {
  try {
    await api("/api/vote", { build_id: state.build.build_id, name, vote: v });
    state.build.deck.find((e) => e.name === name).vote = v;
    renderStep3();
    toast(v > 0 ? `Noted: more like ${name}` : `Noted: less like ${name}`);
  } catch (e) { toast(e.message, true); }
}

function tagChip(tag) {
  return { engine: '<span class="chip-tag engine">engine</span>', spice: '<span class="chip-tag spice">spice</span>', pick: '<span class="chip-tag pick">your pick</span>' }[tag] || "";
}

const LEVER_LABELS = { enable: "Enable the trigger", grow: "Grow the number", cash_in: "Cash in the payoff",
  second_axis: "Second way to win", legendary: "Legendary bonus", flavor: "Flavor" };

function renderEngine(eng, claude) {
  if (claude) eng = { summary: { trigger: claude.trigger, scaling: claude.scaling, payoff: claude.payoff },
    levers: claude.levers.map((l) => ({ label: LEVER_LABELS[l.lever] || l.lever, idea: l.idea })), by: "Claude" };
  if (!eng) { $("#enginePanel").hidden = true; return; }
  const s = eng.summary || {};
  $("#enginePanel").hidden = false;
  const flow = [["Trigger", s.trigger], ["Scales with", s.scaling], ["Pays off", s.payoff]].filter(([, v]) => v);
  $("#engine").innerHTML = (flow.length
    ? `<div class="engine-flow">${flow.map(([k, v]) => `<div><small>${k}</small>${esc(v)}</div>`).join("")}</div>`
    : `<p class="hint">The rules text doesn't describe a clear trigger → payoff loop, so engine picks lean on lift and flavor.</p>`) +
    `<p class="hint">${eng.by === "Claude" ? "Claude's levers for this deck:" : "Levers the builder looks for:"}</p><ul class="levers">${(eng.levers || []).map((l) => `<li><b>${esc(l.label)}:</b> ${esc(l.idea)}</li>`).join("")}</ul>`;
}

// ------------------------------------------------------------------ my decks drawer
const SOURCE_LABEL = { original: "Original", manual: "Manual edit", revised: "Revised", started_over: "Started over" };

function impactLines(notes) {
  if (!notes || !notes.length) return "";
  return `<span class="impact">${notes.map((n) => `<span class="${esc(n.level)}">${esc(n.text)}</span>`).join("")}</span>`;
}

async function openDrawer(tab) {
  if (tab) state.drawerTab = tab;
  $("#drawer").hidden = false;
  document.querySelectorAll("#drawer .tab").forEach((t) => t.classList.toggle("sel", t.dataset.tab === state.drawerTab));
  $("#drawerBody").innerHTML = `<p class="hint">Loading…</p>`;
  try {
    if (state.drawerTab === "revs") renderRevisions(await api("/api/revisions"));
    else renderMemory(await api("/api/memory?build_id=" + encodeURIComponent(state.build ? state.build.build_id : "")));
  } catch (e) { $("#drawerBody").innerHTML = `<p class="hint">${esc(e.message)}</p>`; }
}

function renderRevisions(data) {
  const cur = state.build && state.build.revision ? state.build.revision.rev_id : null;
  if (!data.groups.length) {
    $("#drawerBody").innerHTML = `<p class="hint">No saved decks yet. Every build saves its original here; Save revision keeps your edits.</p>`;
    return;
  }
  const all = data.groups.flatMap((g) => g.revisions);
  $("#drawerBody").innerHTML = data.groups.map((g) => `
    <section class="rev-group"><h4>${g.image ? `<img src="${esc(small(g.image))}" alt="">` : ""}${esc(g.commander)}</h4>
    ${g.revisions.map((r) => `
      <div class="rev ${r.rev_id === cur ? "cur" : ""}" data-id="${esc(r.rev_id)}" role="button" tabindex="0">
        <div class="rev-main"><b>${esc(r.name)}</b>
          <small>${esc(SOURCE_LABEL[r.source] || r.source)}${r.comment ? `: “${esc(r.comment)}”` : ""}</small>
          <small>${r.diff.added.length ? `+${r.diff.added.length} / −${r.diff.cut.length} vs original · ` : ""}${esc(new Date(r.created * 1000).toLocaleString())}</small></div>
        <button type="button" class="star ${r.starred ? "on" : ""}" data-star="${esc(r.rev_id)}" title="Mark as best" aria-label="Mark as best">★</button>
        <button type="button" class="del" data-del="${esc(r.rev_id)}" title="Delete" aria-label="Delete revision">🗑</button>
      </div>`).join("")}</section>`).join("");
  $("#drawerBody").querySelectorAll(".rev").forEach((row) => {
    row.onclick = () => openRevision(row.dataset.id);
    row.onkeydown = (e) => { if (e.key === "Enter") openRevision(row.dataset.id); };
  });
  $("#drawerBody").querySelectorAll("[data-star]").forEach((b) => (b.onclick = async (e) => {
    e.stopPropagation();
    try { await api("/api/revisions/star", { rev_id: b.dataset.star }); openDrawer("revs"); } catch (err) { toast(err.message, true); }
  }));
  $("#drawerBody").querySelectorAll("[data-del]").forEach((b) => (b.onclick = async (e) => {
    e.stopPropagation();
    const r = all.find((x) => x.rev_id === b.dataset.del);
    const others = all.filter((x) => x.build_id === r.build_id && x.rev_id !== r.rev_id).length;
    const original = r.source === "original" || r.source === "started_over";
    if (!(await ask(original && others ? `Delete the original and its ${others} other revision${others === 1 ? "" : "s"}?` : "Delete this revision?", "Delete"))) return;
    try {
      const out = await api("/api/revisions/delete", { rev_id: r.rev_id, confirm: true });
      if (state.build && state.build.revision && out.deleted.includes(state.build.revision.rev_id)) {
        state.build.revision = null;
        if (!$("#step3").hidden) renderStep3();
      }
      openDrawer("revs");
    } catch (err) { toast(err.message, true); }
  }));
}

// Make Step 2's settings match a deck opened from the drawer, so Start over and "← Theme & power" use them.
function restoreSettings(b) {
  state.commander = b.info.names[0];
  state.partner = b.info.names[1] || null;
  state.info = b.info;
  state.theme = b.theme;
  state.bracket = b.bracket;
  state.mode = b.mode;
  if (b.mode !== "design") state.creativity = b.creativity;
  state.maxPrice = b.max_price || 0;
  $("#price").value = state.maxPrice;
  state.brief = Object.assign(emptyBrief(), b.deck_brief || {});
}

// The deck on screen has swaps no revision holds yet.
const hasUnsaved = () => !!state.build && !$("#step3").hidden && (!state.build.revision || state.build.revision.unsaved);

async function openRevision(revId) {
  if (hasUnsaved() && !(await ask("This deck has unsaved changes. Open the other revision anyway? (Save revision keeps them.)", "Open it"))) return;
  try {
    const res = await api("/api/revisions/open", { rev_id: revId });
    state.build = res;
    state.swapped = new Set();
    state.whyFor = null;
    state.designing = false;
    state.revising = false;
    state.playtesting = false;
    state.designError = null;
    restoreSettings(res);
    renderStep3();
    goto(3);
    $("#drawer").hidden = true;
    toast(`Opened “${res.revision.name}”`);
  } catch (e) { toast(e.message, true); }
}

function renderMemory(m) {
  const craft = (m.craft.length
    ? `<ul class="mem">${m.craft.map((l) => `<li><span>${esc(l.text)}<small>${l.status === "confirmed" ? "in use for every build" : "suggested, not used yet"} · from ${esc(l.commanders.join(", "))}</small></span>${l.status === "suggested" ? `<button type="button" class="ghost small" data-accept="${esc(l.key)}">Accept</button>` : ""}<button type="button" class="del" data-craft="${esc(l.key)}" title="Dismiss" aria-label="Dismiss this lesson">🗑</button></li>`).join("")}</ul>`
    : `<p class="hint">No craft lessons yet. When you give the same reason in decks for three different commanders, it's suggested here; it's only used once you accept it.</p>`) +
    ((m.dismissed || []).length ? `<ul class="mem plain">${m.dismissed.map((l) => `<li><span>${esc(l.text)}<small>dismissed</small></span><button type="button" class="ghost small" data-restore="${esc(l.key)}">Restore</button></li>`).join("")}</ul>` : "");
  const deck = !state.build ? `<p class="hint">Open a deck to see what it remembers.</p>` : `
    ${m.brief.length ? `<ul class="mem plain">${m.brief.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : `<p class="hint">No questionnaire answers for this deck.</p>`}
    ${m.deck.length ? `<ul class="mem">${m.deck.map((r) => `<li><span>${esc(r.text)}<small>${r.source === "comment" ? "from a comment" : `${esc(r.cut)} → ${esc(r.add)}`} · ${r.scope === "craft" ? "craft" : "this deck"}</small></span><button type="button" class="del" data-reason="${esc(r.id)}" title="Forget" aria-label="Forget">🗑</button></li>`).join("")}</ul>`
      : `<p class="hint">No reasons yet: swap a card and say why.</p>`}`;
  $("#drawerBody").innerHTML = `<h4>Craft memory · all decks</h4>${craft}<h4>This deck</h4>${deck}`;
  $("#drawerBody").querySelectorAll("[data-accept],[data-restore]").forEach((b) => (b.onclick = async () => {
    try {
      await api(b.dataset.accept ? "/api/memory/confirm" : "/api/memory/restore", { craft_key: b.dataset.accept || b.dataset.restore });
      openDrawer("memory");
    } catch (e) { toast(e.message, true); }
  }));
  $("#drawerBody").querySelectorAll("[data-craft],[data-reason]").forEach((b) => (b.onclick = async () => {
    try {
      await api("/api/memory/delete", b.dataset.craft ? { craft_key: b.dataset.craft } : { reason_id: b.dataset.reason });
      openDrawer("memory");
    } catch (e) { toast(e.message, true); }
  }));
}

$("#menuBtn").onclick = () => ($("#drawer").hidden ? openDrawer() : ($("#drawer").hidden = true));
$("#drawerClose").onclick = () => ($("#drawer").hidden = true);
document.querySelectorAll("#drawer .tab").forEach((t) => (t.onclick = () => openDrawer(t.dataset.tab)));

// ------------------------------------------------------------------ art picker (every printing's artwork, like Moxfield)
async function openArt(name) {
  const buildId = state.build.build_id;
  $("#modalBody").innerHTML = `<p class="hint">Loading every artwork of ${esc(name)}…</p>`;
  $("#modal").hidden = false;
  let data;
  try { data = await api("/api/arts", { build_id: buildId, name }); }
  catch (e) { $("#modal").hidden = true; return toast(e.message, true); }
  if (state.build.build_id !== buildId) return;
  const all = data.printings, cur = all.find((p) => p.current);
  const shownImg = cur ? cur.image : (findShown(name) || {}).image;
  const view = { sort: "fit", q: "" };
  const fact = (p) => `${p.set_name} (${p.year}) · ${p.artist || "unknown artist"}`;
  $("#modalBody").innerHTML = `
    <div class="swap-head">
      <img id="artBig" src="${esc(img(shownImg))}" alt="">
      <div><p class="eyebrow">Card art · ${all.length} artwork${all.length === 1 ? "" : "s"}${data.source === "scryfall" ? " · live from Scryfall" : ""}</p>
        <h3>${esc(name)}</h3>
        <p class="why">${cur ? `Now: ${esc(fact(cur))}${data.mine ? " · your pick" : " · auto-picked"}` : "Now: Scryfall's default printing"}</p>
        ${cur && cur.reasons.length ? `<ul class="art-why">${cur.reasons.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>` : ""}
        <p class="hint">Picks are ranked by facts about each printing: WotC's precon printing, the commander's set and universe, its artist, flavor text that names the commander or its tribe. Nothing here judges the picture itself, so trust your eye.</p>
        ${data.indexed ? "" : `<p class="hint">To auto-pick art for the whole deck, run <code>python3 scripts/fetch_arts.py</code> once.</p>`}
        <div class="art-tools">
          <input id="artFilter" type="search" placeholder="Filter: set, artist, year, borderless…" autocomplete="off">
          <select id="artSort" aria-label="Sort">
            <option value="fit">Best fit</option><option value="new">Newest</option><option value="old">Oldest</option><option value="artist">Artist A–Z</option>
          </select>
          ${data.mine ? `<button type="button" class="ghost small" id="artReset">Back to auto-pick</button>` : ""}
        </div>
      </div>
    </div>
    <div class="alts arts" id="artGrid"></div>`;
  const grid = $("#artGrid"), big = $("#artBig");
  const renderGrid = () => {
    const q = view.q.toLowerCase();
    let list = all.filter((p) => !q || [p.set_name, p.set, p.artist, p.year, ...p.badges].join(" ").toLowerCase().includes(q));
    if (view.sort === "new") list = [...list].sort((a, b) => b.year.localeCompare(a.year));
    if (view.sort === "old") list = [...list].sort((a, b) => a.year.localeCompare(b.year));
    if (view.sort === "artist") list = [...list].sort((a, b) => (a.artist || "").localeCompare(b.artist || ""));
    grid.innerHTML = list.length ? list.map((p) => `
      <button type="button" class="alt art ${p.current ? "cur" : ""}" data-id="${esc(p.id)}">
        <img src="${esc(small(p.image))}" alt="${esc(name)}, ${esc(p.set_name)}" loading="lazy">
        <b>${esc(p.set_name)}${p.best ? '<span class="chip-tag best">best fit</span>' : ""}${p.current ? '<span class="chip-tag pick">in deck</span>' : ""}</b>
        <small>${esc(p.year)} · #${esc(p.number)} · ${esc(p.artist || "")}</small>
        ${p.badges.length ? `<small class="badges">${p.badges.map(esc).join(" · ")}</small>` : ""}
        ${p.reasons.length && p.reasons[0] !== "Newest high-quality printing" ? `<small class="art-reason">${esc(p.reasons[0])}</small>` : ""}
      </button>`).join("") : `<p class="hint">No artwork matches “${esc(view.q)}”.</p>`;
  };
  renderGrid();
  $("#artFilter").oninput = (e) => { view.q = e.target.value; renderGrid(); };
  $("#artSort").onchange = (e) => { view.sort = e.target.value; renderGrid(); };
  grid.addEventListener("mouseover", (e) => { const t = e.target.closest(".art"); if (t) big.src = img(all.find((p) => p.id === t.dataset.id).image); });
  grid.addEventListener("mouseleave", () => (big.src = img(shownImg)));
  const send = async (body, done) => {
    if (state.designing) return toast("Claude is still designing this deck; change art once it's done.");
    grid.querySelectorAll(".art").forEach((x) => (x.disabled = true));
    try {
      state.build = await api("/api/art", Object.assign({ build_id: buildId, name }, body));
      $("#modal").hidden = true;
      renderStep3();
      toast(done);
    } catch (e) { toast(e.message, true); grid.querySelectorAll(".art").forEach((x) => (x.disabled = false)); }
  };
  grid.onclick = (e) => {
    const t = e.target.closest(".art");
    if (!t) return;
    const p = all.find((x) => x.id === t.dataset.id);
    const face = name === state.build.info.commander.deck_name;
    send({ id: p.id }, `${name}: ${p.set_name} art${face && data.indexed ? " · re-matched the other auto-picks to it" : ""}`);
  };
  if ($("#artReset")) $("#artReset").onclick = () => send({ reset: true }, `${name}: back to the auto-pick`);
}

// The deck entry (or commander) currently shown for this name.
function findShown(name) {
  const info = state.build.info;
  return [info.commander, info.partner].find((c) => c && c.deck_name === name) || state.build.deck.find((e) => e.name === name);
}

$("#modalClose").onclick = () => ($("#modal").hidden = true);
$("#modal").onclick = (e) => { if (e.target.id === "modal") $("#modal").hidden = true; };
document.addEventListener("keydown", (e) => { if (e.key === "Escape") { $("#modal").hidden = true; $("#drawer").hidden = true; } });

// Warm the browser cache so hover previews pop instantly.
const preloaded = new Set();
function preload(urls) {
  urls.filter((u) => u && !preloaded.has(u)).forEach((u) => { preloaded.add(u); const i = new Image(); i.decoding = "async"; i.src = u; });
}

// ------------------------------------------------------------------ card preview on hover
function bindPreview(root) {
  const p = $("#preview");
  if (window.matchMedia("(hover: none)").matches) return;
  root.addEventListener("mouseover", (e) => {
    const r = e.target.closest("[data-img]");
    if (r && r.dataset.img) { p.src = r.dataset.img; p.hidden = false; }
  });
  root.addEventListener("mouseout", (e) => { if (!e.relatedTarget || !e.relatedTarget.closest?.("[data-img]")) p.hidden = true; });
  root.addEventListener("mousemove", (e) => {
    const x = e.clientX + 24 + 250 > innerWidth ? e.clientX - 274 : e.clientX + 24;
    const y = Math.min(e.clientY - 60, innerHeight - 360);
    p.style.left = x + "px"; p.style.top = Math.max(10, y) + "px";
  });
}

// ------------------------------------------------------------------ loading overlay
function showLoading(steps) {
  $("#loadSteps").innerHTML = steps.map((s) => `<li>${esc(s)}</li>`).join("");
  $("#loading").hidden = false;
  const lis = [...$("#loadSteps").children];
  let i = 0;
  const tick = () => {
    lis.forEach((li, j) => { li.className = j < i ? "done" : j === i ? "on" : ""; });
    if (i < lis.length - 1) { i++; showLoading._t = setTimeout(tick, 900); }
  };
  clearTimeout(showLoading._t);
  tick();
}
function showStages(steps) {
  clearTimeout(showLoading._t);
  $("#loadSteps").innerHTML = steps.map((s) => `<li>${esc(s)}</li>`).join("");
  $("#loading").hidden = false;
  markStage(0);
}
function markStage(i, message) {
  const lis = [...$("#loadSteps").children];
  lis.forEach((li, j) => { li.className = j < i ? "done" : j === i ? "on" : ""; });
  if (message && lis[i]) lis[i].textContent = message;
}
function hideLoading() { clearTimeout(showLoading._t); $("#loading").hidden = true; }

api("/api/status").then((s) => { state.designer = s.designer; state.arts = s.arts || state.arts; }).catch(() => {});
try { state.autoPlaytest = localStorage.getItem("autoPlaytest") !== "0"; } catch { state.autoPlaytest = true; }
$("#autoPlaytest").checked = state.autoPlaytest;
$("#autoPlaytest").onchange = () => {
  state.autoPlaytest = $("#autoPlaytest").checked;
  try { localStorage.setItem("autoPlaytest", state.autoPlaytest ? "1" : "0"); } catch { /* private mode: not remembered */ }
};
if (!location.hash.startsWith("#audit")) {
  goto(1);
  $("#search").focus();
}
