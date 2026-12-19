"use strict";
// Audit mode. The server does all the counting (pcb/audit); this draws one payload and sends clicks back.
// The overview says what's off in one sentence, then walks through every category: its number, where that sits
// against the target, where its cards sit on the curve, and the cards themselves. Yellow always means "look here".
// A fix opens in place; other details slide in from the side, one question at a time.
(() => {
  const ROLES = [
    ["accelerator", "Yes", "The commander speeds things up. The deck still wins without it."],
    ["payoff", "It's my finisher", "I build first, then cast it to win."],
    ["core_engine", "No", "The deck needs it in play."],
  ];
  const PLANS = [
    ["P1", "An engine or a theme", "Most decks"], ["P2", "Fast attackers or burn", ""], ["P3", "Big mana and big spells", ""],
    ["P4", "Lots of instants and sorceries", ""], ["P5", "Control or mill", ""], ["P6", "One big attacker", "Like commander damage"],
    ["P7", "A combo", ""],
  ];
  const ARCHETYPES = [["", "Something else", ""], ["aristocrats", "Aristocrats", "Adds targets for sacrificing creatures"]];
  const COVERS = [["card_advantage", "Draws cards"], ["ramp", "Makes mana"], ["targeted", "Removes threats"]];
  const REASONS = ["It fits the flavor", "I love this card", "My table is fine with it"];
  const TABS = [["overview", "Overview"], ["curve", "Curve"], ["cards", "Cards"], ["checks", "Checks"]];
  // Short names for the page. Anything not listed keeps the audit's own label.
  const NAMES = {
    cards: "Card draw", mass: "Board control", plan: "Game plan",
    colorless_lands: "Lands without a color", color_sources: "Lands that can cast your commander", real_lands_for_mdfcs: "Lands, counting spell-lands",
    ramp_scaling: "Ramp that keeps growing", card_advantage: "Card draw", ca_engine: "Draw from your engine", ca_independent: "Draw that works on its own",
    ca_rebuild: "Draw after a wipe", ca_cheap: "Draw at three mana or less", ca_big: "Draw at four mana or more",
    targeted_instant: "Instant-speed removal", targeted_cheap: "Cheap removal", targeted_artench: "Artifact and enchantment answers",
    targeted_land: "Land answers", targeted_graveyard: "Graveyard answers", targeted_catchall: "Three- and four-mana catch-alls", resets_cheap: "Cheap resets",
    protection: "Protection", protection_cheap: "Cheap protection", recursion: "Ways to bring cards back", closers: "Ways to finish",
    closers_team: "Ways to finish as a team", two_job: "Cards with two jobs", avg_mv: "Average cost", two_mv_peak: "Two mana is your tallest stack",
    crowded: "Crowded costs", proactive: "Early plays", fast_mana: "Fast mana", extra_turns: "Extra turns", land_denial: "Land destruction",
  };
  const NEEDS = { targeted_graveyard: "graveyard answers", finishers: "cards that win", closers: "ways to finish" };  // after "2 more"
  const GROUPS = [  // where a card goes on the Cards tab: the first job that fits
    ["Ramp", ["ramp_early", "ramp_scaling"]], ["Card draw", ["ca_engine", "ca_independent", "ca_rebuild"]], ["Board control", ["mass"]],
    ["Removal", ["targeted"]], ["Protection", ["protection", "recursion"]], ["Game plan", ["plan"]],
  ];
  const FILTERS = { ramp: ["ramp_early", "ramp_scaling", "ramp_explosive"], draw: ["ca_engine", "ca_independent", "ca_rebuild"], removal: ["targeted"], mass: ["mass"], plan: ["plan"] };
  const FIRST = ["card_advantage", "mass", "ramp", "targeted", "plan", "lands"];  // the biggest gaps come up first
  const LEGAL = ["size", "singleton", "color_identity", "legality"];
  const SHOWS = [["text", "Text"], ["compact", "Text compact"], ["grid", "Image grid"], ["stacks", "Image stacks"]];
  const LIMIT = 12;        // cards shown in a category before "Show the other N"
  const COUNT = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve"];

  let A = null;            // the audit on screen
  let tab = "overview";
  let stack = [];          // what's open in the side panel, newest last
  let opener = null;       // what to focus when the panel closes
  let busy = false;        // one change at a time
  let asked = 0;           // the newest question for swap ideas
  let ideas = null;        // { body, list, at, error } for the panel on top
  let parked = [];         // ideas of the panels underneath, so Back returns to the one you were looking at
  let view = {};           // filters and what's unfolded, for this deck
  let showAs = "text";     // how every category shows its cards
  let more = {};           // categories showing all their cards
  let seen = new Set();    // categories already scrolled into view, so they don't animate twice
  let inline = null;       // the fix open in place: { key, list, at, error }
  let io = null;
  try { const v = localStorage.getItem("auShow"); if (SHOWS.some(([k]) => k === v)) showAs = v; } catch { /* not remembered */ }
  const fresh = () => ({ curve: "", cards: "", q: "", notes: false, bracket: 0, roles: false, effects: false, keep: false });
  const blank = (bracket = 3) => ({ text: "", commander: "", settings: { bracket, role: "", module: "", profile: "", ladder: "A", overlap: {} } });
  let draft = blank();     // the start page's answers; every new deck starts from blank ones
  const root = $("#audit"), page = $("#auditPage"), sheet = $("#auSheet");
  // Where the player is, tabs aside. An answer that comes back after they've moved on must not pull them back.
  const here = () => (root.hidden ? "elsewhere" : location.hash.split("/").slice(0, 2).join("/"));

  // ---------------------------------------------------------------------------------------------- words
  const plural = (n, one, many) => `${n} ${n === 1 ? one : many || one + "s"}`;
  const cap = (s) => s && s[0].toUpperCase() + s.slice(1);
  const low = (s) => s && s[0].toLowerCase() + s.slice(1);
  const join = (a) => a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1];
  const name = (r) => NAMES[r.key] || r.label;
  const title = (c) => NAMES[c.key] || c.title;
  const aimText = (r) => r.aim === "no target" ? "No set target" : r.aim === "yes" ? "" : r.aim === "none" ? "Aim for none" : /^up to/.test(r.aim) ? cap(r.aim) : `Aim for ${r.aim}`;
  const unit = (r) => /%$/.test(r.value) ? "%" : "";
  const word = (text, fix) => `<span class="au-said">${fix ? `<mark>${esc(text)}</mark>` : esc(text)}</span>`;
  const finding = (key) => A.findings.find((f) => f.key === key);
  const state = (r) => word(...saidOf(r));
  function saidOf(r) {  // the one word or two next to a number, and whether it needs the player
    const f = finding(r.key), fix = !!f && f.group === "fix";
    const said = f && f.group === "kept" ? "Kept" : r.status === "NOT MEASURED" ? "Not checked" : r.status === "VIOLATION" ? (r.key === "size" ? `${r.gap} off` : "Over")
      : r.key === "two_mv_peak" ? (r.status === "ON" ? "Good" : "Not yet") : r.status === "LOW" ? `${r.gap}${unit(r)} short` : r.status === "HIGH" ? `${r.gap}${unit(r)} extra`
      : r.aim === "no target" ? "" : "Good";
    return [said, fix];
  }

  // ---------------------------------------------------------------------------------------------- the numbers
  const groups = () => {  // every pile on the overview, with every number that belongs to it
    const tutors = A.rules.find((r) => r.key === "tutors") || A.curve.notes.find((r) => r.key === "tutors");
    const lands = A.categories.filter((c) => c.key === "lands"), rest = A.categories.filter((c) => c.key !== "lands");
    const out = [...lands, ...rest].map((c) => ({ key: c.key, name: title(c), about: c.about, main: c.main, rows: [c.main, ...c.subs, ...c.also, ...(c.key === "plan" && tutors ? [tutors] : [])] }));
    if (A.archetype) out.push({ key: "archetype", name: A.archetype.name, about: A.archetype.engine, main: A.archetype.parts[0], rows: [...A.archetype.parts, ...A.archetype.also] });
    return out;
  };
  const everyRow = () => [...groups().flatMap((g) => g.rows), ...A.curve.notes, ...A.rules];
  const rowOf = (key) => everyRow().find((r) => r.key === key);
  const fixes = () => A.findings.filter((f) => f.group === "fix");
  const inOrder = () => {
    const at = (f) => f.kind === "unresolved" ? -2 : f.kind === "violation" ? -1 : FIRST.includes(f.key) ? FIRST.indexOf(f.key) : 9;
    return fixes().sort((a, b) => at(a) - at(b));
  };
  const isLand = (c) => c.type === "Land";
  const plain = (n) => A.cards[n] ? n : n.replace(/^\d+ /, "");  // rows name basics as "3 Forest"
  const cardsIn = (r) => r.cards.map((c) => ({ name: plain(c.name), why: c.why })).filter((c) => A.cards[c.name]);
  const jobs = (c) => c.jobs.map((j) => j.key);
  const total = (names) => names.reduce((n, x) => n + A.cards[x].qty, 0);

  // ---------------------------------------------------------------------------------------------- cards
  // The name sits under the picture, so a card still reads while art loads or when Scryfall is down.
  const face = (c) => `<span class="cd"><b>${esc(c.name)}</b>${c.image ? `<img src="${esc(img(c.image))}" alt="" loading="lazy" decoding="async">` : ""}</span>`;
  const cardBtn = (n, cls = "") => `<button type="button" class="au-card ${cls}" data-do="card" data-v="${esc(n)}" aria-label="${esc(n)}">${face(A.cards[n])}${A.cards[n].qty > 1 ? `<em>×${A.cards[n].qty}</em>` : ""}</button>`;
  root.addEventListener("error", (e) => { if (e.target.tagName === "IMG" && e.target.closest(".cd")) e.target.remove(); }, true);

  const CHEVRON = `<svg class="chev" width="8" height="14" viewBox="0 0 8 14" aria-hidden="true"><path d="M1 1l6 6-6 6"/></svg>`;
  const lineRow = (r, strong) => `<button type="button" class="au-row${strong ? " strong" : ""}" data-do="metric" data-v="${esc(r.key)}">
    <span><b>${esc(name(r))}</b><small>${esc(aimText(r))}</small></span><i>${esc(cap(r.value))}</i>${state(r)}</button>`;

  // ---------------------------------------------------------------------------------------------- moving around
  const at = () => `#audit/${A.id}${tab === "overview" ? "" : "/" + tab}`;
  function show(which) {
    if (root.hidden || which === "start") shut();
    [1, 2, 3].forEach((n) => ($("#step" + n).hidden = true));
    root.hidden = false;
    $("#stepper").hidden = true;
    $("#navBuild").classList.remove("on");
    $("#navAudit").classList.add("on");
    $("#auditStart").hidden = which !== "start";
    if (which !== "page") $("#auTop").innerHTML = "";
    page.hidden = which !== "page";
  }
  function toStart() {
    if (location.hash !== "#audit") history.pushState(null, "", "#audit");
    show("start");
    renderStart();
    scrollTo(0, 0);
  }
  function take(data, isNew) {
    A = data;
    if (isNew) { view = fresh(); stack = []; more = {}; seen = new Set(); inline = null; }
    if (location.hash !== at()) history.pushState(null, "", at());
    show("page");
    render();
    if (isNew) scrollTo(0, 0);
  }
  async function openAudit(id) {
    const from = here();
    showLoading(["Opening your audit"]);
    try {
      const data = await api("/api/audit/open", { id });
      if (here() === from) take(data, true);
    } catch (e) {
      if (here() !== from) return;
      if (location.hash !== "#audit") history.replaceState(null, "", "#audit");  // so Back doesn't return to a deleted deck
      toStart();
      toast(e.message, true);
    } finally { hideLoading(); }
  }
  function route() {
    shut();
    const m = location.hash.match(/^#audit(?:\/([0-9a-f]{12})(?:\/(curve|cards|checks))?)?$/);
    if (!m) { if (!root.hidden) goto(lastStep()); return; }
    if (!m[1]) return toStart();
    tab = m[2] || "overview";
    if (!A || A.id !== m[1]) openAudit(m[1]); else { show("page"); render(); scrollTo(0, 0); }
  }
  window.addEventListener("popstate", route);
  $("#navAudit").onclick = () => (A && root.hidden ? take(A) : toStart());
  // Back to the step they were on
  const lastStep = () => +(document.querySelector("#stepper li.active") || { dataset: { step: 1 } }).dataset.step;
  $("#navBuild").onclick = () => goto(lastStep());
  // "Audit this deck" on a deck this app built
  window.auditDeck = (text, bracket) => {
    draft = Object.assign(blank(bracket), { text });
    toStart();
    toast("Answer the questions, then audit");
  };

  // One change: send it, draw what comes back. A second click waits for the first.
  async function change(path, body, said, undo) {
    if (busy) return false;
    busy = true;
    document.body.classList.add("au-busy");
    const from = here(), id = A.id;
    try {
      const data = await api(path, Object.assign({ id }, body));
      if (!A || A.id !== id) return true;  // saved, but another deck is open now
      A = data;
      const fixing = inline && inline.key;
      inline = null;
      if (here() !== from) return true;    // saved, but they've gone somewhere else
      ideas = null;
      parked = parked.map(() => null);
      Object.assign(view, { keep: false, effects: false });
      stack = stack.filter((s) => s.t !== "line" && (s.t !== "card" || s.card || A.cards[s.v]) && (s.t !== "metric" || rowOf(s.v)));
      if (fixing && fixes().some((f) => f.key === fixing && f.can_fix)) loadInline(fixing);  // still short: the next idea
      render();
      if (said) say(said, undo);
      return true;
    } catch (e) { toast(e.message, true); return false; } finally { busy = false; document.body.classList.remove("au-busy"); }
  }
  function say(text, undo) {
    const t = $("#auToast");
    t.innerHTML = `<span>${esc(text)}</span>${undo ? `<button type="button" data-do="undo">Undo</button>` : ""}`;
    t.classList.add("on");
    clearTimeout(say.t);
    say.t = setTimeout(() => t.classList.remove("on"), undo ? 6000 : 3000);
  }

  // ---------------------------------------------------------------------------------------------- start
  const choice = (key, options, chosen) => `<div class="au-choices">${options.map(([v, label, small]) => `
    <label class="au-choice"><input type="radio" name="${key}" value="${esc(v)}" ${String(chosen) === String(v) ? "checked" : ""}>
      <span><b>${esc(label)}</b>${small ? `<small>${esc(small)}</small>` : ""}</span></label>`).join("")}</div>`;

  function answers(form) {
    const f = new FormData(form);
    return { bracket: +f.get("bracket"), role: f.get("role") || "", module: f.get("module") || "", profile: f.get("profile"),
      ladder: f.get("ladder") ? "B" : "A", overlap: Object.fromEntries(f.getAll("overlap").map((k) => [k, 1])) };
  }

  async function renderStart() {
    const s = draft.settings;
    $("#auditStart").innerHTML = `
      <div class="au-start">
        <h1>Audit a deck</h1>
        <p class="au-lead">Bring any Commander deck. You'll see what it has, what it's missing, and what every fix would change.</p>
        <form id="auForm">
          <div class="au-list">
            <label for="auText">Your decklist</label>
            <textarea id="auText" spellcheck="false" placeholder="Paste a list from Moxfield, Archidekt or anywhere else, or paste an Archidekt link">${esc(draft.text)}</textarea>
            <div class="au-drop"><button type="button" class="au-btn quiet" id="auFileBtn">Choose a file</button>
              <span>or drop one here. Text and CSV exports both work.</span>
              <input type="file" id="auFile" accept=".txt,.csv,.dek,text/plain,text/csv" hidden></div>
            <label class="au-field" id="auLead" ${draft.commander ? "" : "hidden"}>Your commander
              <input id="auCommander" list="auNames" autocomplete="off" value="${esc(draft.commander)}" placeholder="Only if the list doesn't say"></label>
            <datalist id="auNames"></datalist>
          </div>
          <div class="au-questions">
            <fieldset><legend>How strong is your table?</legend>${choice("bracket", BRACKETS.slice(0, 4).map((b) => [b.n, `Bracket ${b.n}`, b.name]), s.bracket)}</fieldset>
            <fieldset><legend>Does the deck still win if your commander dies two or three times?</legend>${choice("role", ROLES, s.role)}</fieldset>
            <fieldset><legend>What kind of deck is it?</legend>${choice("module", ARCHETYPES, s.module || "")}</fieldset>
            <details class="au-fold"><summary>More about your deck</summary><div>
              <label class="au-field">How does it win?<select name="profile">${PLANS.map(([v, t]) => `<option value="${v}" ${(s.profile || "P1") === v ? "selected" : ""}>${esc(t)}</option>`).join("")}</select></label>
              <fieldset><legend>Does your commander do any of these by itself, every turn?</legend>
                ${COVERS.map(([v, t]) => `<label class="au-check"><input type="checkbox" name="overlap" value="${v}" ${s.overlap && s.overlap[v] ? "checked" : ""}> ${esc(t)}</label>`).join("")}</fieldset>
              <label class="au-check"><input type="checkbox" name="ladder" ${s.ladder === "B" ? "checked" : ""}> My commander costs three or less and isn't green, but I still want two-mana rocks</label></div></details>
            <p class="au-error" id="auError" role="alert" hidden></p>
            <button class="au-btn" type="submit">Audit this deck</button>
          </div>
        </form>
        <section id="auSaved"></section>
      </div>`;
    const form = $("#auForm"), text = $("#auText");
    const readFile = async (file) => {
      if (!file) return;
      if (file.size > 200000) return toast("That file is too big to be a decklist.", true);
      text.value = await file.text();
      toast(`Loaded ${file.name}`);
    };
    $("#auFileBtn").onclick = () => $("#auFile").click();
    $("#auFile").onchange = (e) => readFile(e.target.files[0]);
    const zone = document.querySelector(".au-list");
    zone.ondragover = (e) => { e.preventDefault(); zone.classList.add("over"); };
    zone.ondragleave = () => zone.classList.remove("over");
    zone.ondrop = (e) => { if (!e.dataTransfer.files.length) return; e.preventDefault(); zone.classList.remove("over"); readFile(e.dataTransfer.files[0]); };
    suggestNames($("#auCommander"), $("#auNames"));
    form.onsubmit = async (e) => {
      e.preventDefault();
      draft = { text: text.value, commander: $("#auCommander").value, settings: answers(form) };
      $("#auError").hidden = true;
      const from = here();
      showLoading(["Reading every card", "Counting each category", "Checking for two-card combos"]);
      try {
        const data = await api("/api/audit/start", Object.assign({ text: draft.text, commander: draft.commander }, draft.settings));
        if (here() === from) { tab = "overview"; take(data, true); }
      } catch (err) {
        if (here() !== from || !$("#auError")) return;
        $("#auError").textContent = err.message;
        $("#auError").hidden = false;
        if (/commander/i.test(err.message) && !/dies two/.test(err.message)) { $("#auLead").hidden = false; $("#auCommander").focus(); }
      } finally { hideLoading(); }
    };
    renderSaved(await api("/api/audits").catch(() => ({ audits: [] })));
  }

  function renderSaved(data) {
    const box = $("#auSaved");
    if (!box) return;
    box.innerHTML = data.audits.length ? `<h2>Your decks</h2><ul class="au-saved">${data.audits.map((a) => `
      <li><button type="button" data-do="open" data-v="${a.id}"><img src="${esc(artCrop(a.image))}" alt="" loading="lazy">
        <b>${esc(a.name)}</b><small>${esc(a.name === a.commander ? "" : a.commander + ", ")}Bracket ${a.bracket}${a.changes ? `, ${plural(a.changes, "change")}` : ""}</small></button>
        <button type="button" class="au-link" data-do="delete" data-v="${a.id}" data-name="${esc(a.name)}" aria-label="Delete ${esc(a.name)}">Delete</button></li>`).join("")}</ul>` : "";
  }

  function suggestNames(input, list) {
    let timer;
    input.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(async () => {
        const { names } = await api("/api/audit/cards?q=" + encodeURIComponent(input.value)).catch(() => ({ names: [] }));
        list.innerHTML = names.map((n) => `<option value="${esc(n)}">`).join("");
      }, 150);
    });
  }

  // ---------------------------------------------------------------------------------------------- the page
  function render() {
    const tabs = `<nav class="au-tabs" aria-label="Parts of the audit">${TABS.map(([k, t]) => `<button type="button" data-do="tab" data-v="${k}" ${tab === k ? 'aria-current="page"' : ""}>${t}</button>`).join("")}
      <span class="end"><button type="button" data-do="share">Share</button><button type="button" data-do="settings">Settings</button></span></nav>`;
    page.innerHTML = `${tab === "overview" ? hero() : ""}${tabs}<div class="au-body" data-tab="${tab}">${{ overview, curve, cards, checks }[tab]()}</div>`;
    $("#auTop").innerHTML = `${A.can_undo ? `<button type="button" class="top-btn line" data-do="undo">Undo last change</button>` : ""}<button type="button" class="top-btn" data-do="copy">Export list</button>`;
    renderSheet();
    watch();
  }
  const heading = (h, lead) => `<div class="au-title"><h1>${esc(h)}</h1><p class="au-lead">${esc(lead)}</p></div>`;

  // Categories animate in once, the first time they scroll into view. Nothing is hidden before that.
  function watch() {
    if (io) io.disconnect();
    const els = [...page.querySelectorAll(".au-cat:not(.seen)")];
    if (!els.length) return;
    const show = (el, lively) => {
      seen.add(el.dataset.cat);
      if (lively) el.querySelectorAll(".au-item").forEach((x, i) => (x.style.animationDelay = Math.min(i * 28, 420) + "ms"));
      el.classList.add("seen");
      if (lively) el.classList.add("reveal");
    };
    if (typeof IntersectionObserver === "undefined") return els.forEach((el) => show(el, false));
    io = new IntersectionObserver((entries) => entries.forEach((e) => { if (e.isIntersecting) { io.unobserve(e.target); show(e.target, true); } }), { rootMargin: "0px 0px -12% 0px" });
    els.forEach((el) => io.observe(el));
  }

  // ---------------------------------------------------------------------------------------------- overview
  function gap(f) {  // a yellow button for a finding that belongs to no category
    const r = f.key && rowOf(f.key);
    let n = "!", t = f.text;
    if (f.kind === "unresolved") { n = "?"; t = `I couldn't read “${f.line}”`; }
    else if (r && f.kind !== "violation") [n, t] = ["", flagText(f)];
    return `<button type="button" class="au-gap" data-do="${f.kind === "unresolved" ? "line" : "metric"}" data-v="${esc(f.kind === "unresolved" ? f.line : f.key)}">${n ? `<b>${esc(n)}</b>` : ""}<span>${esc(t)}</span></button>`;
  }
  function flagText(f) {  // what's off, in a few words
    const r = rowOf(f.key);
    if (!r || f.kind === "violation") return f.text;
    const what = NEEDS[f.key] || low(name(r));
    if (unit(r) || f.key === "avg_mv" || r.status === "NOT MEASURED" || !r.gap) return `${name(r)}: ${r.value}, aim for ${r.aim}`;
    return r.status === "HIGH" ? `${cap(what)}: ${r.gap} over` : `Room for ${r.gap} more ${what}`;
  }
  function hero() {
    const n = fixes().length, s = A.settings, gs = groups(), bad = new Set(fixes().map((f) => f.key));
    const good = gs.filter((g) => !g.rows.some((r) => bad.has(r.key))).length, allShort = fixes().every((f) => f.kind === "low"), many = COUNT[n] || n;
    const plan = A.archetype ? A.archetype.name : PLANS.find(([k]) => k === s.profile)[1];
    const mark = allShort ? `${many} ${n === 1 ? "gap" : "gaps"} to fill` : `${many} ${n === 1 ? "thing" : "things"} to fix`;
    const rest = good ? `, and ${low(COUNT[good] || String(good))} ${good === 1 ? "category that is already where it should be" : "categories that are already where they should be"}` : "";
    return `<section class="au-hero"><p class="pre">Audit for <button type="button" class="au-link" data-do="settings">bracket ${s.bracket}, ${esc(low(plan))}</button>, ${plural(total(Object.keys(A.cards)), "card")}, checked against your primer</p>
      <h1>${esc(A.commanders.join(" and "))}</h1>
      <p class="say">${n ? `${n < 3 ? "Close. " : ""}<button type="button" data-do="next">${esc(mark)}</button> before this plays like a bracket ${s.bracket} deck${esc(rest)}.` : esc(A.verdict.headline)}</p></section>`;
  }

  function band(r) {  // where a number sits against its target, in percent of the bar
    const v = parseFloat(r.value), nums = (r.aim.match(/[\d.]+/g) || []).map(Number);
    if (!nums.length || isNaN(v)) return null;
    const lo = /^up to/.test(r.aim) ? 0 : nums[0], hi = /or more/.test(r.aim) ? null : nums[nums.length - 1];
    const max = Math.max(v, lo, hi || 0) * 1.2 || 1;
    return { left: (lo / max) * 100, width: (((hi == null ? max : hi) - lo) / max) * 100, at: (v / max) * 100 };
  }
  function verdict(g) {
    const m = g.main, f = finding(m.key), [said] = saidOf(m);
    if (f && f.group === "kept") return `Kept on purpose${f.reason ? `: “${f.reason}”` : ""}. ${g.about}`;
    if (f && f.risk) return `${said ? cap(said) + ". " : ""}${f.risk}`;
    return `${said && said !== "Good" ? cap(said) + ". " : m.aim === "no target" ? "" : "In range. "}${g.about}`;
  }
  function flag(f) {
    const open = !!inline && inline.key === f.key;
    return `<div class="au-flag"><div class="top"><strong>${esc(flagText(f))}</strong>
      ${f.can_fix ? `<button type="button" class="au-btn" data-do="fix" data-v="${esc(f.key)}" aria-expanded="${open}">${open ? "Hide the fix" : "See a fix"}</button>`
        : `<button type="button" class="au-btn" data-do="metric" data-v="${esc(f.key)}">See why</button>`}</div>
      ${open ? `<div class="au-fix">${fixHtml(f)}</div>` : ""}</div>`;
  }
  async function loadInline(key) {
    const id = A.id, mine = (inline = { key, at: 0 });
    let got;
    try { got = { list: (await api("/api/audit/ideas", { id, key })).ideas }; } catch (e) { got = { error: e.message }; }
    if (inline !== mine || !A || A.id !== id) return;
    Object.assign(inline, got);
    if (root.hidden || tab !== "overview") return;
    const b = document.activeElement;
    if (b && page.contains(b) && b.dataset.do) redraw(b); else render();
  }
  function fixHtml(f) {
    const keepBtn = f.can_keep ? `<button type="button" class="au-btn under" data-do="fixkeep" data-v="${esc(f.key)}">Keep it as it is</button>` : "";
    if (!inline.list && !inline.error) return `<p class="au-wait">Trying changes on your deck…</p>`;
    if (inline.error) return `<p class="au-error">${esc(inline.error)}</p>`;
    if (!inline.list.length) return `<p>I couldn't find one change that helps. Open any card to try your own.</p><div class="au-acts">${keepBtn}</div>`;
    const i = inline.list[inline.at], label = (e) => NAMES[e.key] || e.label;
    const link = (n) => `<button type="button" class="au-link" data-do="${A.cards[n] ? "card" : "peek"}" data-v="${esc(n)}">${esc(n)}</button>`;
    const fx = i.effects.filter((e) => e.change !== "same").filter((e, k) => k < 3 || e.change === "worse")
      .map((e, k) => { const t = `${esc(k ? low(label(e)) : label(e))} ${esc(e.before)} to ${esc(e.after)}`; return e.change === "worse" ? `<mark>${t}</mark>` : t; });
    return `<p class="title">${i.cut && i.add ? `Add ${link(i.add)}, cut ${link(i.cut)}` : i.add ? `Add ${link(i.add)}` : `Cut ${link(i.cut)}`}${i.price ? `, $${(+i.price).toFixed(2)}` : ""}</p>
      <p>${fx.length ? cap(join(fx)) + ". " : ""}${i.clean ? (i.combos_checked ? "Nothing else gets worse." : "No count gets worse, but I couldn't check it for two-card combos.") : "Something else gets worse. It's marked in yellow."} ${esc(i.curve)}${i.flavor ? ` ${esc(cap(i.flavor))}.` : ""}</p>
      <div class="au-acts"><button type="button" class="au-btn" data-do="fixswap">${i.cut && i.add ? "Make this swap" : i.add ? "Add it" : "Cut it"}</button>
        ${inline.list.length > 1 ? `<button type="button" class="au-btn line" data-do="fixnext">Show another idea</button>` : ""}${keepBtn}</div>`;
  }
  function cardList(g, names, why) {
    const m = g.main, c = (n) => A.cards[n], mv = (n) => (isLand(c(n)) ? "" : c(n).mv), nm = (n) => (c(n).qty > 1 ? `${n}, ${c(n).qty} copies` : n);
    if (!names.length) return `<p>${m.value === "0" ? "No card in your deck does this yet." : "This number comes from the whole deck, not single cards."}</p>`;
    const cut = showAs === "text" || showAs === "grid", shown = cut && !more[g.key] ? names.slice(0, LIMIT) : names, rest = names.length - shown.length;
    let html;
    if (showAs === "text") html = `<ul class="au-cards text">${shown.map((n) => `<li class="au-item"><button type="button" data-do="card" data-v="${esc(n)}">
      <span class="cd mini" aria-hidden="true">${c(n).image ? `<img src="${esc(img(c(n).image, "small"))}" alt="" loading="lazy" decoding="async">` : ""}</span>
      <span class="what"><b>${esc(nm(n))}</b><small>${esc(cap(why[n] || ""))}</small></span><span class="mv">${mv(n)}</span></button></li>`).join("")}</ul>`;
    else if (showAs === "compact") html = `<ul class="au-cards compact">${shown.map((n) => `<li class="au-item"><button type="button" data-do="card" data-v="${esc(n)}"><span class="nm">${esc(nm(n))}</span><span class="mv">${mv(n)}</span></button></li>`).join("")}</ul>`;
    else if (showAs === "grid") html = `<div class="au-grid">${shown.map((n) => cardBtn(n, "au-item")).join("")}</div>`;
    else {
      const by = new Map();
      shown.forEach((n) => { const k = isLand(c(n)) ? "Lands" : c(n).mv >= 6 ? "Six or more mana" : `${c(n).mv} mana`; by.set(k, (by.get(k) || []).concat(n)); });
      html = `<div class="au-stacks">${[...by].map(([k, list]) => `<div class="au-stackcol"><p>${k}</p>${list.map((n) => cardBtn(n, "au-item")).join("")}</div>`).join("")}</div>`;
    }
    return html + (cut && (rest || more[g.key]) && names.length > LIMIT ? `<button type="button" class="au-link" data-do="more" data-v="${g.key}">${more[g.key] ? "Show fewer" : `Show the other ${rest}`}</button>` : "");
  }
  function section(g, flags) {
    const m = g.main, b = band(m), bad = flags.some((f) => f.key === m.key), list = cardsIn(m), why = Object.fromEntries(list.map((c) => [c.name, c.why]));
    const names = [...new Set(list.map((c) => c.name))];
    if (g.key !== "lands") names.sort((x, y) => A.cards[x].mv - A.cards[y].mv || x.localeCompare(y));
    const top = Math.max(...m.by_mv, 1), zone = (i) => m.zones.some((z) => i + 1 >= z.from && i + 1 <= z.to);
    return `<section class="au-cat${seen.has(g.key) ? " seen" : ""}" id="cat-${g.key}" data-cat="${g.key}">
      <div class="au-side"><h2>${esc(g.name)}</h2>
        <button type="button" class="au-count" data-do="metric" data-v="${esc(m.key)}" aria-label="${esc(g.name)}: ${esc(m.value)}. See the details">${esc(cap(m.value))}</button>
        <p class="au-verdict">${esc(verdict(g))}</p>
        ${b ? `<div class="au-band" aria-hidden="true"><i class="zone" style="left:${b.left.toFixed(1)}%;width:${b.width.toFixed(1)}%"></i><i class="au-mark${bad ? " look" : ""}" style="--at:${b.at.toFixed(1)}%"></i></div>
          <p class="au-fineprint">Your primer asks for ${esc(m.aim)} for this deck.</p>` : m.aim === "no target" ? `<p class="au-fineprint">The primer sets no target for this one.</p>` : ""}
        ${m.by_mv.length ? `<h3>Where they sit on your curve</h3>
          <div class="au-mini" role="img" aria-label="${esc(m.by_mv.map((n, i) => `${n} at ${i === 5 ? "six or more" : i + 1}`).join(", "))}">${m.by_mv.map((n, i) => `<span class="${zone(i) ? "in-zone" : ""}"><i style="--h:${n ? Math.round((n / top) * 44) : 0}px"></i><small>${i === 5 ? "6+" : i + 1}</small></span>`).join("")}</div>
          ${m.zones.map((z) => `<p class="au-fineprint">${esc(cap(z.span))}: ${esc(z.have)}, ${z.aim === "no target" ? "no target" : `aim for ${esc(z.aim)}`}</p>`).join("")}<p class="au-fineprint">${esc(m.mv_target)}</p>` : ""}
        ${g.rows.length > 1 ? `<button type="button" class="au-link" data-do="list" data-v="${g.key}">All ${g.rows.length} numbers for ${esc(low(g.name))}</button>` : ""}</div>
      <div class="au-main">${flags.map(flag).join("")}${cardList(g, names, why)}</div></section>`;
  }
  function overview() {
    const gs = groups(), order = inOrder();
    const placed = new Set(gs.flatMap((g) => g.rows.map((r) => r.key))), loose = order.filter((f) => !placed.has(f.key));
    const mine = (g) => { const keys = new Set(g.rows.map((r) => r.key)); return order.filter((f) => f.key && keys.has(f.key)); };
    const ask = A.confirm.flatMap((c) => c.jobs.map((j) => ({ c, j }))), q = ask[0];
    const look = A.findings.filter((f) => f.group === "look").length, kept = A.findings.filter((f) => f.group === "kept").length;
    const crowded = A.curve.piles.some((p) => p.crowded), avg = A.curve.notes.find((r) => r.key === "avg_mv");
    const note = (h, p, act, k, v = "") => `<div><h2>${esc(h)}</h2><p>${esc(p)}</p><button type="button" class="au-link" data-do="${k}" data-v="${v}">${esc(act)}</button></div>`;
    return `<nav class="au-cats" aria-label="Categories">${gs.map((g) => `<button type="button" class="${mine(g).length ? "look" : ""}" data-do="jump" data-v="${g.key}"><span>${esc(g.name)}</span><b>${esc(g.main.value)}</b></button>`).join("")}</nav>
      ${loose.length ? `<section class="au-loose" aria-label="Also to fix">${loose.map(gap).join("")}</section>` : ""}
      <div class="au-show"><span>Show cards as</span>${SHOWS.map(([k, t]) => `<button type="button" data-do="show" data-v="${k}" aria-pressed="${showAs === k}">${t}</button>`).join("")}</div>
      ${gs.map((g) => section(g, mine(g))).join("")}
      <section class="au-notes">
        ${q ? `<div class="au-asking">${cardBtn(q.c.name)}<div><h2>Is ${esc(q.c.name)} ${esc(q.j.ask)}?</h2><p>${esc(cap(q.j.why))}, but I'm not sure. ${q.c.decides ? "Your answer changes a result." : "Your answer counts for every deck."}${ask.length > 1 ? ` ${ask.length - 1} more after this.` : ""}</p>
          <div class="au-acts"><button type="button" class="au-btn line" data-do="tag" data-card="${esc(q.c.name)}" data-v="${esc(q.j.key)}" data-is="yes">Yes</button>
            <button type="button" class="au-btn line" data-do="tag" data-card="${esc(q.c.name)}" data-v="${esc(q.j.key)}" data-is="no">No</button></div></div></div>` : ""}
        ${note(crowded ? "Some mana costs are crowded" : "Your mana curve looks good", `Your average card costs ${avg.value} mana.`, "See the curve", "tab", "curve")}
        ${look ? note(`${plural(look, "number")} to keep an eye on`, "Not a problem. Good places to cut from.", "See them", "list", "_look") : ""}
        ${kept ? note(`${kept} kept on purpose`, "You can change your mind any time.", "See them", "list", "_kept") : ""}
      </section>`;
  }

  // ---------------------------------------------------------------------------------------------- curve
  const pileName = (p) => p.mv === 1 ? "0–1" : p.label;
  const COST = ["", "one", "two", "three", "four", "five", "six or more"];
  function segments(key, options, chosen) {
    return `<div class="au-seg" role="group">${options.map(([v, t]) => `<button type="button" data-do="${key}" data-v="${v}" aria-pressed="${String(chosen) === String(v)}">${esc(t)}</button>`).join("")}</div>`;
  }
  function curve() {
    const c = A.curve, over = c.piles.filter((p) => p.crowded), avg = c.notes.find((r) => r.key === "avg_mv");
    const tall = Math.max(...c.piles.map((p) => Math.max(p.have, p.ideal)), 1), want = FILTERS[view.curve];
    const off = c.notes.filter((r) => r.status !== "ON"), notes = view.notes || !off.length ? c.notes : off;
    const own = over.some((p) => p.mv === Math.min(6, c.commander_mv));
    const head = over.length ? `${cap(join(over.map((p) => COST[p.mv])))} mana ${over.length > 1 ? "are" : "is"} crowded` : "Your curve looks good";
    const text = `${over.length ? `You have ${join(over.map((p) => p.have))} cards there. ${join(over.map((p) => p.ideal))} would be ideal. ` : ""}${own ? "Your commander costs that much too, so they all fight for the same turn. " : ""}Your average card costs ${avg.value} mana${avg.status === "ON" ? ", right on target" : `. Aim for ${avg.aim}`}.`;
    return `${heading(head, text)}
      ${segments("curve", [["", "All"], ["ramp", "Ramp"], ["draw", "Draw"], ["removal", "Removal"], ["plan", "Plan"]], view.curve)}
      <div class="au-chart" style="--tall:${tall}">${c.piles.map((p) => {
        const hit = want ? p.cards.filter((n) => jobs(A.cards[n]).some((j) => want.includes(j))).length : p.have;
        const block = (i) => want ? (i < hit ? "hit" : "dim") : p.crowded && i >= p.ideal ? "over" : "";
        return `<button type="button" data-do="list" data-v="_pile" data-mv="${p.mv}" aria-label="${pileName(p)} mana: ${p.have} cards, ideal ${p.ideal}">
          <span class="au-col" style="--top:${Math.max(p.have, p.ideal)};--ideal:${p.ideal}"><b>${hit}</b><i class="ideal"></i>${Array.from({ length: p.have }, (_, i) => `<i class="${block(i)}"></i>`).join("")}</span>
          <small>${pileName(p)}<span> mana</span></small></button>`;
      }).join("")}</div>
      <p class="au-key">Each block is one card. The line is the ideal for this deck${over.length ? `, and <mark>yellow</mark> is what's over it` : ""}.</p>
      <h2>Your first turns</h2>
      <ol class="au-turns">${A.turns.map((t) => `<li><small>${esc(t.turn)}</small><b>${esc(t.do)}</b></li>`).join("")}</ol>
      <h2>Details</h2><div class="au-rows">${notes.map((r) => lineRow(r)).join("")}
        ${off.length && off.length < c.notes.length ? `<button type="button" class="au-row link" data-do="notes">${view.notes ? "Show less" : `Show all ${c.notes.length}`}</button>` : ""}</div>`;
  }

  // ---------------------------------------------------------------------------------------------- cards
  const groupOf = (c) => isLand(c) ? "Lands" : (GROUPS.find(([, want]) => jobs(c).some((j) => want.includes(j))) || ["Everything else"])[0];
  function cards() {
    return `<div class="au-title split"><h1 id="auCount"></h1><input type="search" id="auFind" aria-label="Search your cards" placeholder="Search" value="${esc(view.q)}"></div>
      <div class="au-chips" role="group" aria-label="Show">${[["", "All"], ["ramp", "Ramp"], ["draw", "Card draw"], ["removal", "Removal"], ["mass", "Board control"], ["plan", "Game plan"], ["lands", "Lands"]]
        .map(([v, t]) => `<button type="button" data-do="filter" data-v="${v}" aria-pressed="${view.cards === v}">${t}</button>`).join("")}</div><div id="auGrid">${grid()}</div>`;
  }
  function grid() {
    const q = view.q.trim().toLowerCase(), want = FILTERS[view.cards];
    const names = Object.keys(A.cards).filter((n) => {
      const c = A.cards[n];
      return (view.cards === "lands" ? isLand(c) : !want || jobs(c).some((j) => want.includes(j))) && (!q || `${n} ${c.type_line} ${c.text}`.toLowerCase().includes(q));
    }).sort((a, b) => A.commanders.includes(b) - A.commanders.includes(a) || A.cards[a].mv - A.cards[b].mv || a.localeCompare(b));
    const by = new Map();
    names.forEach((n) => { const g = view.cards ? "" : A.commanders.includes(n) ? "Game plan" : groupOf(A.cards[n]); by.set(g, (by.get(g) || []).concat(n)); });
    const order = [...GROUPS.map(([g]) => g), "Everything else", "Lands", ""];
    setTimeout(() => { if ($("#auCount")) $("#auCount").textContent = plural(total(names), "card"); });
    return [...by].sort((a, b) => order.indexOf(a[0]) - order.indexOf(b[0])).map(([g, list]) => `<section>${g ? `<h2>${g} <span>${total(list)}</span></h2>` : ""}<div class="au-grid">${list.map((n) => cardBtn(n)).join("")}</div></section>`).join("") || `<p>No cards match that search.</p>`;
  }

  // ---------------------------------------------------------------------------------------------- checks
  function checks() {
    const mine = A.settings.bracket, b = view.bracket || mine, broken = A.rules.filter((r) => r.status === "VIOLATION");
    const legal = A.rules.filter((r) => LEGAL.includes(r.key) && r.status === "VIOLATION"), limits = Object.entries(A.brackets);
    const tooMuch = limits.some(([, x]) => x[b - 1].over && x !== A.brackets.tutors);
    const head = legal.length ? "This list isn't legal yet" : b !== mine ? (tooMuch ? `Too strong for Bracket ${b}` : `Fits Bracket ${b} too`) : broken.length ? `Over the limits for Bracket ${mine}` : `Legal and fair for Bracket ${mine}`;
    const text = `${legal.length ? legal.map((r) => `${r.label}: ${r.value}.`).join(" ") : "100 cards, no extra copies, nothing banned, all in your colors."}${b !== mine ? ` You're comparing. Your deck is set to Bracket ${mine}.` : ""}`;
    const row = ([k, x]) => {
      const r = rowOf(k), t = x[b - 1], said = r.status === "NOT MEASURED" ? "Not checked" : t.over ? "Too many" : t.short ? "Low" : "OK", kept = (finding(k) || {}).group === "kept" && b === mine;
      return `<button type="button" class="au-row" data-do="metric" data-v="${k}"><span><b>${esc(name(r))}</b><small>${esc(t.aim === "no target" ? "No limit" : t.aim === "none" ? "None allowed" : /^up/.test(t.aim) ? cap(t.aim) : `Usually ${t.aim}`)}</small></span>
        <i>${esc(r.status === "NOT MEASURED" ? "?" : r.value)}</i>${word(kept ? "Kept" : said, (t.over || t.short) && !kept)}</button>`;
    };
    const done = A.tests.filter((t) => t.result).length;
    return `${heading(head, text)}${segments("bracket", [1, 2, 3, 4].map((n) => [n, `Bracket ${n}`]), b)}
      <div class="au-rows">${legal.map((r) => lineRow(r)).join("")}${limits.map(row).join("")}</div>
      <h2>What if it goes wrong?</h2><p class="au-sub">Six situations to play through before you call it done. ${done ? `${done} of 6 answered.` : "Open one and note how it went."} They don't change the result.</p>
      <div class="au-rows">${A.tests.map((t) => `<button type="button" class="au-row" data-do="test" data-v="${t.key}"><span><b>${esc(t.title)}</b></span>${word(t.result ? (t.result === "holds" ? "Holds up" : "Falls apart") : "", t.result === "fails")}${CHEVRON}</button>`).join("")}</div>
      ${cardData()}`;
  }
  // How fresh the card data is, and where it disagrees with the primer's own lists.
  function cardData() {
    const d = A.card_data, x = d.differs || {};
    const day = new Date(d.from + "T12:00:00").toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" });
    const said = [["new_game_changers", "are Game Changers now but aren't on the primer's list"], ["dropped_game_changers", "are on the primer's Game Changers list, but Scryfall doesn't list them"],
      ["legality", "have a different legality than the primer says"]].filter(([k]) => (x[k] || []).length);
    return `<div class="au-fine"><p>Checked against primer version ${esc(A.primer)}, with card data from ${esc(day)}. New cards arrive by themselves every day.</p>
      ${d.error ? `<p>The last card update didn't work: ${esc(d.error)}</p>` : ""}${said.map(([k, t]) => `<p>The primer may need a patch: ${esc(x[k].join(", "))} ${t}.</p>`).join("")}</div>`;
  }

  // ---------------------------------------------------------------------------------------------- the side panel
  function push(s) {
    if (!stack.length) opener = document.activeElement;
    parked.push(ideas);
    stack.push(s);
    reset();
    renderSheet();
  }
  function reset() { ideas = null; asked++; Object.assign(view, { roles: false, effects: false, keep: false }); }
  function back() { stack.pop(); reset(); ideas = parked.pop() || null; renderSheet(); }
  function shut() {
    if (!stack.length) return;
    stack = [];
    parked = [];
    reset();
    renderSheet();
    if (opener && opener.isConnected) opener.focus({ preventScroll: true });
  }
  function renderSheet() {
    const s = stack[stack.length - 1], was = sheet.dataset.at || "";
    sheet.classList.toggle("on", !!s);
    $("#auScrim").classList.toggle("on", !!s);
    page.inert = !!s;
    sheet.inert = !s;
    document.body.classList.toggle("au-locked", !!s);
    sheet.dataset.at = s ? JSON.stringify(s) : "";
    if (!s) return;  // what was there stays while it slides away
    const draw = { list: listSheet, metric: metricSheet, card: cardSheet, settings: settingsSheet, share: shareSheet, test: testSheet, line: lineSheet }[s.t];
    const keep = was === sheet.dataset.at && sheet.querySelector(".in") ? sheet.querySelector(".in").scrollTop : 0;
    const open = was === sheet.dataset.at ? [...sheet.querySelectorAll("details[open]")].map((d) => d.dataset.fold) : [];
    sheet.innerHTML = `<div class="au-bar">${stack.length > 1 ? `<button type="button" class="au-link" data-do="back">${CHEVRON}Back</button>` : "<span></span>"}<button type="button" class="au-link" data-do="close"><b>Done</b></button></div><div class="in">${draw(s)}</div>`;
    sheet.querySelectorAll("details").forEach((d) => (d.open = open.includes(d.dataset.fold)));
    sheet.querySelector(".in").scrollTop = keep;
    const h = sheet.querySelector("h1");
    h.tabIndex = -1;
    if (!sheet.contains(document.activeElement)) h.focus({ preventScroll: true });
  }
  const fold = (key, label, inside) => `<details class="au-fold" data-fold="${key}"><summary>${esc(label)}</summary><div>${inside}</div></details>`;
  const cardRows = (list) => `<div class="au-why">${list.map((c) => `<button type="button" data-do="card" data-v="${esc(c.name)}">${face(A.cards[c.name])}<span><b>${esc(c.name)}</b><small>${esc(cap(c.why || ""))}</small></span></button>`).join("")}</div>`;

  function listSheet(s) {
    if (s.v === "_pile") {
      const p = A.curve.piles.find((x) => x.mv === s.mv), names = [...new Set(p.cards)];
      return `<h1>${pileName(p)} mana</h1><p>${plural(p.have, "card")}. The ideal is ${p.ideal}.</p>${cardRows(names.map((n) => ({ name: n, why: A.cards[n].type_line })))}`;
    }
    const g = groups().find((x) => x.key === s.v);
    if (g) {
      const at = (r) => { const f = finding(r.key); return r === g.main ? -1 : f ? ["fix", "look", "kept"].indexOf(f.group) : 3; };
      return `<h1>${esc(g.name)}</h1><p>${esc(g.about)}</p><div class="au-rows">${g.rows.slice().sort((a, b) => at(a) - at(b)).map((r) => lineRow(r, r === g.main)).join("")}</div>`;
    }
    const kept = s.v === "_kept", list = A.findings.filter((f) => f.group === (kept ? "kept" : "look")).map((f) => rowOf(f.key));
    return `<h1>${kept ? "Kept on purpose" : "Worth a look"}</h1><p>${kept ? "If one of these gets worse, I'll bring it up again." : "More than the deck needs. Trim these when you need room for a fix."}</p><div class="au-rows">${list.map((r) => lineRow(r)).join("") || "<p>Nothing here any more.</p>"}</div>`;
  }

  function spread(r) {  // where a category's cards sit on the curve, and the primer's mana value target
    const top = Math.max(...r.by_mv, 1), zone = (i) => r.zones.find((z) => i + 1 >= z.from && i + 1 <= z.to);
    return `<div class="au-spread" role="img" aria-label="${esc(r.by_mv.map((n, i) => `${n} at ${i === 5 ? "six or more" : i + 1}`).join(", "))}">${r.by_mv.map((n, i) => `<span class="${zone(i) ? "in-zone" : ""}"><em>${n || ""}</em><i style="height:${n ? 4 + (n / top) * 52 : 0}px"></i><small>${i === 5 ? "6+" : i + 1}</small></span>`).join("")}</div>
      ${r.zones.map((z) => `<p>${esc(cap(z.span))}: <b>${esc(z.have)}</b>, ${z.aim === "no target" ? "no target" : `aim for ${esc(z.aim)}`}</p>`).join("")}<p>${esc(r.mv_target)}</p>`;
  }
  function metricSheet(s) {
    const r = rowOf(s.v), f = finding(s.v), left = fixes().length, off = f && f.group !== "kept", list = cardsIn(r), loose = r.cards.filter((c) => !A.cards[plain(c.name)]);
    const why = [...r.why, r.aim === "no target" || r.aim === "yes" ? "" : `So for this deck: ${low(aimText(r))}`].filter(Boolean);
    if (off && f.can_fix && !ideas) loadIdeas({ key: s.v });
    return `<h1>${esc(name(r))}</h1>
      <div class="au-big"><b>${esc(cap(r.value))}</b><span>${state(r)}<small>${esc(aimText(r))}</small></span></div>
      <p>${esc(f ? (f.group === "kept" ? `You kept this on purpose${f.reason ? `: “${f.reason}”` : ""}. If it gets worse, I'll bring it up again.` : f.risk) : r.status === "NOT MEASURED" ? "" : r.aim === "no target" ? "The primer sets no target for this one." : "This one's on target.")}</p>
      ${r.note ? `<p>${esc(r.note)}</p>` : ""}
      ${r.ask.length ? `<p>This depends on ${r.ask.map((n) => `<button type="button" class="au-link" data-do="card" data-v="${esc(n)}">${esc(n)}</button>`).join(", ")}.</p>` : ""}
      ${!off && left ? `<button type="button" class="au-btn wide" data-do="next">Next, ${left} to go</button>` : ""}
      ${off && f.can_fix ? `<div id="auIdea">${ideaHtml("I couldn't find one change that helps. Open any card to try your own.")}</div>` : ""}
      ${off && f.can_keep ? keepHtml(f) : ""}${f && f.group === "kept" ? `<button type="button" class="au-btn quiet wide" data-do="unkeep" data-v="${esc(r.key)}">Stop keeping it</button>` : ""}
      <div class="au-folds">
        ${fold("cards", list.length || loose.length ? `See the ${plural(list.length + loose.length, "card")}` : "Cards counted", list.length || loose.length ? cardRows(list) + loose.map((c) => `<p>${esc(c.name)}: ${esc(c.why)}</p>`).join("") : `<p>${r.value === "0" ? "No card in your deck does this yet." : "This number comes from the whole deck, not single cards."}</p>`)}
        ${r.by_mv.length ? fold("spread", "Where they sit on your curve", spread(r)) : ""}
        ${why.length || r.odds ? fold("why", "Where this target comes from", `${why.map((w) => `<p>${esc(w)}.</p>`).join("")}${r.odds ? `<p>${esc(cap(r.odds))}.</p>` : ""}`) : ""}</div>`;
  }
  function keepHtml(f) {
    if (!view.keep) return `<button type="button" class="au-btn quiet wide" data-do="keep">Leave it as it is</button>`;
    return `<form id="auKeep" class="au-keep"><h2>Why keep it?</h2>${f.kind === "violation" ? "<p>This breaks a bracket rule, so tell your table before you play.</p>" : ""}
      <div class="au-chips">${REASONS.map((r) => `<button type="button" data-do="reason" data-v="${esc(r)}">${esc(r)}</button>`).join("")}</div>
      <label class="au-field">Or in your own words<input maxlength="200" placeholder="You can leave this blank"></label><button class="au-btn wide" type="submit">Keep it</button></form>`;
  }

  // One idea at a time. A newer question, or a closed panel, drops an old answer.
  async function loadIdeas(body) {
    const mine = ++asked, id = A.id;
    ideas = { body, at: 0 };
    let got;
    try { got = { list: (await api("/api/audit/ideas", Object.assign({ id }, body))).ideas }; } catch (e) { got = { error: e.message }; }
    if (mine !== asked || !A || A.id !== id) return;
    ideas = Object.assign({ body, at: 0 }, got);
    drawIdea();
  }
  const drawIdea = () => { if ($("#auIdea")) $("#auIdea").innerHTML = ideaHtml(ideas.body.key ? "I couldn't find one change that helps. Open any card to try your own." : "No replacement helps this deck. Type a card of your own."); };
  function ideaHtml(none) {
    if (!ideas || !ideas.list && !ideas.error) return `<p class="au-wait">Trying changes on your deck…</p>`;
    if (ideas.error) return `<p class="au-error">${esc(ideas.error)}</p>`;
    if (!ideas.list.length) return `<p>${esc(none)}</p>`;
    const i = ideas.list[ideas.at], moved = i.effects.filter((e) => e.change !== "same"), fx = view.effects ? i.effects : (moved.length ? moved : i.effects).filter((e, n) => n < 3 || e.change === "worse");
    const label = (e) => NAMES[e.key] || e.label;
    const pic = (c, n, word, cls) => n ? `<button type="button" class="${cls}" data-do="${A.cards[n] ? "card" : "other"}" data-v="${esc(n)}">${face(c)}<small>${word}</small><b>${esc(n)}</b></button>` : "";
    return `<section class="au-idea"><div class="head"><h2>${i.cut && i.add ? "Try this swap" : i.add ? "Try adding this" : "Try cutting this"}</h2>${ideas.list.length > 1 ? `<button type="button" class="au-link" data-do="another">Another idea</button>` : ""}</div>
      <div class="pics">${pic(A.cards[i.cut], i.cut, "Take out", "out")}${pic(i.add_card, i.add, `Put in${i.price ? `, $${(+i.price).toFixed(2)}` : ""}`, "")}</div>
      <ul>${fx.map((e) => `<li class="${e.change}"><span>${esc(label(e))}</span><span>${esc(e.before)} to <b>${esc(e.after)}</b></span></li>`).join("")}</ul>
      ${i.effects.length > fx.length || view.effects ? `<button type="button" class="au-link" data-do="effects">${view.effects ? "Show less" : `See all ${i.effects.length} changes`}</button>` : ""}
      <p>${i.clean ? (i.combos_checked ? "Nothing else gets worse." : "No count gets worse, but I couldn't check it for two-card combos.") : "Something else gets worse. It's marked in yellow."} ${esc(i.curve)}</p>
      ${i.flavor ? `<p>${esc(cap(i.flavor))}.</p>` : ""}
      <button type="button" class="au-btn wide" data-do="swap">${i.cut && i.add ? "Make this swap" : i.add ? "Add it" : "Cut it"}</button></section>`;
  }

  function cardSheet(s) {
    const c = s.card || A.cards[s.v], mine = !s.card;
    const line = [c.type_line, c.price || c.price_usd ? `$${(+(c.price || c.price_usd)).toFixed(2)}` : ""].filter(Boolean).join(", ");
    const top = `<div class="au-face">${face(c)}</div><h1>${esc(c.name)}</h1><p class="au-sub">${esc(line)}${mine && c.written ? `. Written as ${esc(c.written)} in your list` : ""}</p><p class="rules">${esc(c.text || c.oracle_text || "")}</p>`;
    if (!mine) return top;
    const said = c.answers || {}, has = new Map(c.jobs.map((j) => [j.key, j])), leads = A.commanders.includes(s.v);
    const first = [...has.keys(), ...Object.keys(said).filter((k) => !has.has(k) && A.job_names[k])], rest = A.jobs_here.filter((k) => !first.includes(k));
    const role = (k) => {
      const j = has.get(k), note = k in said ? "Your answer" : j ? (j.sure ? cap(j.why) : `Not sure: ${j.why}`) : "";
      return `<div class="au-role"><span><b>${esc(A.job_names[k])}</b><small>${esc(note)}${k in said ? ` <button type="button" class="au-link" data-do="forget" data-v="${esc(k)}">Take it back</button>` : ""}</small></span>
        <button type="button" role="switch" aria-checked="${!!j}" aria-label="${esc(A.job_names[k])}" data-do="role" data-v="${esc(k)}"><i></i></button></div>`;
    };
    return `${top}<h2>What it does for your deck</h2><div class="au-rows">${first.map(role).join("")}${view.roles ? rest.map(role).join("") : ""}
        <button type="button" class="au-row link" data-do="roles">${view.roles ? "Show less" : first.length ? "Add another role" : "Give it a role"}</button></div>
      <p class="au-sub">Your answers count for every deck you audit.</p>
      ${leads ? "" : `<h2>Replace it</h2><form id="auOwn" class="au-own"><input list="auOwnNames" autocomplete="off" aria-label="A card of your own" placeholder="Type any card"><datalist id="auOwnNames"></datalist><button class="au-btn quiet" type="submit">Try it</button></form>
        <div id="auIdea">${ideas ? ideaHtml("No replacement helps this deck. Type a card of your own.") : `<button type="button" class="au-btn quiet wide" data-do="suggest">Suggest a replacement</button>`}</div>
        <button type="button" class="au-link" data-do="cut" data-v="${esc(s.v)}">Cut it without a replacement</button>`}`;
  }

  function settingsSheet() {
    const s = A.settings, tick = `<svg width="17" height="13" viewBox="0 0 17 13" aria-hidden="true"><path d="M1.5 7l4.5 4.5L15.5 1.5"/></svg>`;
    const set = (h, key, options, on) => `<h2>${esc(h)}</h2><div class="au-rows">${options.map(([v, label, small]) => `<button type="button" class="au-row pick" data-do="set" data-k="${key}" data-v="${esc(v)}" aria-pressed="${on(v)}"><span><b>${esc(label)}</b>${small ? `<small>${esc(small)}</small>` : ""}</span>${tick}</button>`).join("")}</div>`;
    const green = A.commanders.some((c) => /G/.test(A.cards[c].cost));
    return `<h1>Settings</h1><p>Your targets change with these.</p>
      ${set("How strong is your table?", "bracket", BRACKETS.slice(0, 4).map((b) => [b.n, `Bracket ${b.n}`, b.name]), (v) => s.bracket === +v)}
      ${set("Does the deck still win if your commander dies two or three times?", "role", ROLES, (v) => s.role === v)}
      ${set("How does the deck win?", "profile", PLANS, (v) => s.profile === v)}
      ${set("What kind of deck is it?", "module", ARCHETYPES, (v) => (s.module || "") === v)}
      ${set("Does your commander do any of these by itself, every turn?", "overlap", COVERS, (v) => !!s.overlap[v])}
      ${A.curve.commander_mv <= 3 && !green ? set("Do you want two-mana rocks anyway?", "ladder", [["B", "Yes", "A cheap commander usually wants one-mana ramp and lands"], ["A", "No", ""]], (v) => s.ladder === v) : ""}`;
  }

  const shareSheet = () => `<h1>Share</h1><p>The list pastes into Moxfield or Archidekt.</p>
    <button type="button" class="au-btn wide" data-do="copy">Copy decklist</button><button type="button" class="au-btn quiet wide" data-do="report">Download the audit</button>
    ${A.can_undo ? `<h2>Last change</h2><p>${esc(cap(lastChange()))}</p><button type="button" class="au-btn quiet wide" data-do="undo">Undo it</button>` : ""}`;
  const lastChange = () => {
    const c = A.changes[A.changes.length - 1];
    return c.cut && c.add ? `${c.add} replaced ${c.cut}` : c.add ? `added ${c.add}` : c.cut ? `cut ${c.cut}` : "removed a line I couldn't read";
  };

  function testSheet(s) {
    const t = A.tests.find((x) => x.key === s.v);
    return `<h1>${esc(t.title)}</h1><p class="au-lead">${esc(t.question)}</p><div class="au-rows">${t.numbers.map(rowOf).filter(Boolean).map((r) => lineRow(r)).join("")}</div>
      <form id="auTest"><div class="au-two">${[["holds", "It holds up"], ["fails", "It falls apart"]].map(([v, l]) => `<button type="button" class="au-btn ${t.result === v ? "" : "quiet"}" data-do="result" data-v="${v}" aria-pressed="${t.result === v}">${l}</button>`).join("")}</div>
      <label class="au-field">Notes<textarea maxlength="500" rows="4">${esc(t.note)}</textarea></label><button class="au-btn quiet wide" type="submit">Save notes</button></form>`;
  }

  function lineSheet(s) {
    const f = A.findings.find((x) => x.kind === "unresolved" && x.line === s.v);
    return `<h1>I couldn't read this line</h1><p class="au-quote">${esc(f.line)}</p>${f.suggestions.length ? `<h2>Did you mean one of these?</h2>` : ""}
      ${f.suggestions.map((n) => `<button type="button" class="au-btn quiet wide" data-do="settle" data-v="${esc(n)}">${esc(n)}</button>`).join("")}
      <form id="auLine" class="au-own"><input list="auOwnNames" autocomplete="off" aria-label="The card's name" placeholder="Type the card's name"><datalist id="auOwnNames"></datalist><button class="au-btn" type="submit">Use it</button></form>
      <button type="button" class="au-link" data-do="settle" data-v="">Remove the line</button>`;
  }

  // ---------------------------------------------------------------------------------------------- clicks
  const top = () => stack[stack.length - 1] || {};
  const scrollUp = () => { const el = sheet.querySelector(".in"); if (el) el.scrollTo({ top: 0, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); };
  const answer = (card, key, value) => change("/api/audit/tag", { card, key, value }, "Got it. I'll remember that.");
  const test = (result) => change("/api/audit/test", { key: top().v, result, note: sheet.querySelector("textarea").value });
  function swap() {
    const i = ideas.list[ideas.at];
    change("/api/audit/swap", { cut: i.cut, add: i.add }, i.add ? `${i.add} is in` : `${i.cut} is out`, true).then((ok) => {
      if (!ok) return;
      if (top().t === "card" && !top().card && !A.cards[top().v]) back();
      scrollUp();
    });
  }
  const DO = {
    start: toStart, build: () => goto(lastStep()), open: (b) => { tab = "overview"; openAudit(b.dataset.v); },
    delete: async (b) => {
      if (!(await ask(`Delete the audit of ${b.dataset.name}? This can't be undone.`, "Delete"))) return;
      try { renderSaved(await api("/api/audit/delete", { id: b.dataset.v })); if (A && A.id === b.dataset.v) A = null; } catch (e) { toast(e.message, true); }
    },
    tab: (b) => { tab = b.dataset.v; if (location.hash !== at()) history.pushState(null, "", at()); render(); scrollTo(0, 0); },
    list: (b) => push({ t: "list", v: b.dataset.v, mv: +b.dataset.mv || 0 }), metric: (b) => push({ t: "metric", v: b.dataset.v }), test: (b) => push({ t: "test", v: b.dataset.v }),
    line: (b) => push({ t: "line", v: b.dataset.v }), settings: () => push({ t: "settings" }), share: () => push({ t: "share" }), card: (b) => push({ t: "card", v: b.dataset.v }),
    other: () => push({ t: "card", v: ideas.list[ideas.at].add, card: ideas.list[ideas.at].add_card }), back, close: shut,
    next: () => {
      const f = inOrder()[0];
      if (!f) return shut();
      if (!stack.length) opener = document.activeElement;
      stack = [f.kind === "unresolved" ? { t: "line", v: f.line } : { t: "metric", v: f.key }];
      parked = [null];
      reset();
      renderSheet();
    },
    undo: () => { $("#auToast").classList.remove("on"); change("/api/audit/undo", {}, "Undone"); },
    tag: (b) => answer(b.dataset.card, b.dataset.v, b.dataset.is === "yes"), role: (b) => answer(top().v, b.dataset.v, b.getAttribute("aria-checked") !== "true"), forget: (b) => answer(top().v, b.dataset.v, null),
    roles: () => { view.roles = !view.roles; renderSheet(); }, notes: () => { view.notes = !view.notes; render(); },
    curve: (b) => { view.curve = b.dataset.v; redraw(b); }, bracket: (b) => { view.bracket = +b.dataset.v; redraw(b); }, filter: (b) => { view.cards = b.dataset.v; redraw(b); },
    another: () => { ideas.at = (ideas.at + 1) % ideas.list.length; view.effects = false; drawIdea(); }, effects: () => { view.effects = !view.effects; drawIdea(); }, swap,
    suggest: () => { loadIdeas({ card: top().v }); drawIdea(); }, cut: (b) => change("/api/audit/swap", { cut: b.dataset.v, add: null }, `${b.dataset.v} is out`, true),
    jump: (b) => { const el = document.getElementById("cat-" + b.dataset.v); if (el) el.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" }); },
    show: (b) => { showAs = b.dataset.v; try { localStorage.setItem("auShow", showAs); } catch { /* not remembered */ } redraw(b); },
    more: (b) => { more[b.dataset.v] = !more[b.dataset.v]; redraw(b); },
    fix: (b) => { if (inline && inline.key === b.dataset.v) inline = null; else loadInline(b.dataset.v); redraw(b); },
    fixnext: (b) => { inline.at = (inline.at + 1) % inline.list.length; redraw(b); },
    fixswap: () => { const i = inline.list[inline.at]; change("/api/audit/swap", { cut: i.cut, add: i.add }, i.add ? `${i.add} is in` : `${i.cut} is out`, true); },
    fixkeep: (b) => { push({ t: "metric", v: b.dataset.v }); view.keep = true; renderSheet(); },
    peek: () => { const i = inline.list[inline.at]; push({ t: "card", v: i.add, card: i.add_card }); },
    keep: () => { view.keep = true; renderSheet(); }, reason: (b) => keep(b.dataset.v), unkeep: (b) => change("/api/audit/keep", { key: b.dataset.v, keep: false }),
    result: (b) => test(b.getAttribute("aria-pressed") === "true" ? null : b.dataset.v),
    settle: (b) => change("/api/audit/line", { line: top().v, name: b.dataset.v || null }, b.dataset.v ? `${b.dataset.v} is in` : "Line removed", true),
    set: (b) => {
      const s = JSON.parse(JSON.stringify(A.settings)), { k, v } = b.dataset;
      if (k === "overlap") { if (s.overlap[v]) delete s.overlap[v]; else s.overlap[v] = 1; } else s[k] = k === "bracket" ? +v : v;
      view.bracket = 0;
      change("/api/audit/settings", s);
    },
    copy: async () => { try { await navigator.clipboard.writeText(A.decklist); say("Decklist copied"); } catch { download(A.decklist, "deck"); } },
    report: async () => { try { download((await api("/api/audit/report", { id: A.id })).text, "audit"); } catch (e) { toast(e.message, true); } },
  };
  const keep = (reason) => change("/api/audit/keep", { key: top().v, reason }, "Kept on purpose");
  function redraw(b) {  // the page is drawn again: keep keyboard users on the button they pressed
    render();
    const same = page.querySelector(`[data-do="${b.dataset.do}"]${b.dataset.v == null ? "" : `[data-v="${CSS.escape(b.dataset.v)}"]`}`);
    if (same) same.focus({ preventScroll: true });
  }
  root.addEventListener("click", (e) => {
    const b = e.target.closest("[data-do]");
    if (b && root.contains(b)) DO[b.dataset.do](b);
  });
  $("#auTop").addEventListener("click", (e) => {  // this page's buttons in the shared top bar
    const b = e.target.closest("[data-do]");
    if (b) DO[b.dataset.do](b);
  });
  root.addEventListener("submit", (e) => {
    const own = e.target.querySelector("input"), text = own ? own.value.trim() : "";
    if (!["auOwn", "auLine", "auKeep", "auTest"].includes(e.target.id)) return;
    e.preventDefault();
    if (e.target.id === "auKeep") keep(text);
    else if (e.target.id === "auTest") change("/api/audit/test", { key: top().v, result: A.tests.find((t) => t.key === top().v).result, note: e.target.querySelector("textarea").value }, "Notes saved");
    else if (text && e.target.id === "auLine") change("/api/audit/line", { line: top().v, name: text }, `${text} is in`, true);
    else if (text) { view.effects = false; loadIdeas({ card: top().v, add: text }); drawIdea(); }
  });
  let typing;
  root.addEventListener("input", (e) => {
    if (e.target.id === "auFind") { view.q = e.target.value; $("#auGrid").innerHTML = grid(); }
    if (e.target.getAttribute("list") !== "auOwnNames") return;
    clearTimeout(typing);
    typing = setTimeout(async () => {
      const { names } = await api("/api/audit/cards?q=" + encodeURIComponent(e.target.value)).catch(() => ({ names: [] }));
      if ($("#auOwnNames")) $("#auOwnNames").innerHTML = names.map((n) => `<option value="${esc(n)}">`).join("");
    }, 150);
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && stack.length && $("#ask").hidden) (stack.length > 1 ? back : shut)(); });

  function download(text, what) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text + "\n"], { type: "text/plain" }));
    a.download = `${A.name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}-${what}.txt`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  if (location.hash.startsWith("#audit")) route();
})();
