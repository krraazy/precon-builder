"use strict";
// Audit mode. The server does all the counting (pcb/audit); this draws one payload and sends clicks back.
// The main picture is the deck laid out in piles by mana value, the way players do on a table.
(() => {
  const ROLES = [
    ["accelerator", "Yes", "The commander speeds things up. The deck still wins without it."],
    ["payoff", "It's my finisher", "I build first, then cast it to win."],
    ["core_engine", "No", "The deck needs it in play."],
  ];
  const PLANS = [
    ["P1", "An engine or a theme (most decks)"], ["P2", "Fast attackers or burn"], ["P3", "Big mana and big spells"],
    ["P4", "Lots of instants and sorceries"], ["P5", "Control or mill"], ["P6", "One big attacker, like commander damage"],
    ["P7", "A combo"],
  ];
  const ARCHETYPES = [["", "Something else"], ["aristocrats", "Aristocrats"]];
  const COVERS = [["card_advantage", "Draws cards"], ["ramp", "Makes mana"], ["targeted", "Removes threats"]];
  const REASONS = ["It fits the flavor", "I love this card", "My table is fine with it"];
  const MARK = { ON: "ok", LOW: "bad", HIGH: "warn", VIOLATION: "bad", NONE: "none", "NOT MEASURED": "none" };
  const SIGN = { ok: "✓", bad: "↓", warn: "↑", none: "" };

  let A = null;            // the audit on screen
  let asked = 0;           // the newest question for swap ideas
  let returnTo = null;     // what to focus when a dialog closes
  let busy = false;        // one change at a time
  let light = null;        // the category lit up in the piles
  let open = null;         // which categories and rows are open, kept through every re-audit
  let fresh = new Set();   // cards that just came in
  const blank = (bracket = 3) => ({ text: "", commander: "", settings: { bracket, role: "", module: "", profile: "", ladder: "A", overlap: {} } });
  let draft = blank();     // the start page's answers; every new deck starts from blank ones
  // Where the player is. An answer that comes back after they've moved on must not pull them back.
  const here = () => ($("#audit").hidden ? "elsewhere" : location.hash);

  const plural = (n, one, many) => `${n} ${n === 1 ? one : many || one + "s"}`;
  const mark = (row) => {
    const m = row.status === "VIOLATION" ? "bad" : row.said ? MARK[row.status] : "none";
    const sign = row.status === "VIOLATION" ? "✕" : SIGN[m];
    return row.said ? `<span class="au-mark ${m}"><i aria-hidden="true">${sign}</i>${esc(row.said)}</span>` : "";
  };
  // A strip wears its card's art over its colors, so it still reads while art loads or when Scryfall is down.
  function strip(name) {
    const c = A.cards[name], own = [...new Set((c.cost.match(/[WUBRG]/g) || []))];
    const tint = own.length ? own.map((x) => `color-mix(in srgb, var(--${x}) 42%, var(--panel2))`) : ["#4a4436"];
    const base = `linear-gradient(90deg, ${(tint.length > 1 ? tint : [tint[0], tint[0]]).join(", ")})`;
    return c.image ? `url('${esc(artCrop(c.image))}'), ${base}` : base;
  }
  // Card pictures that fail to load become a plain card with the same words on it.
  const picture = (c) => `<img src="${esc(img(c.image))}" alt="${esc(c.name)}" data-type="${esc(c.type_line || "")}" data-text="${esc(c.text || c.oracle_text || "")}">`;
  $("#modalBody").addEventListener("error", (e) => {
    const i = e.target;
    if (i.tagName !== "IMG" || !i.closest(".au-dialog")) return;
    const card = document.createElement("div");
    card.className = "au-noart";
    card.innerHTML = `<b>${esc(i.alt)}</b><small>${esc(i.dataset.type)}</small><p>${esc(i.dataset.text)}</p>`;
    i.replaceWith(card);
  }, true);

  // ---------------------------------------------------------------------------------------------- moving around
  function show(page) {
    if (!$("#audit").hidden && page === "start" || $("#audit").hidden) closeDialog();
    [1, 2, 3].forEach((n) => ($("#step" + n).hidden = true));
    $("#audit").hidden = false;
    $("#stepper").hidden = true;
    $("#navBuild").classList.remove("on");
    $("#navAudit").classList.add("on");
    $("#auditStart").hidden = page !== "start";
    $("#auditPage").hidden = page !== "page";
  }
  function toStart() {
    if (location.hash !== "#audit") history.pushState(null, "", "#audit");
    show("start");
    renderStart();
    scrollTo(0, 0);
  }
  function take(data, isNew) {
    if (isNew) { light = null; open = null; fresh = new Set(); }
    A = data;
    const at = "#audit/" + A.id;
    if (location.hash !== at) history.pushState(null, "", at);
    show("page");
    render();
    if (isNew) scrollTo(0, 0);
  }
  const closeDialog = () => { asked++; $("#modal").hidden = true; };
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
    closeDialog();
    const m = location.hash.match(/^#audit(?:\/([0-9a-f]{12}))?$/);
    if (!m) { if (!$("#audit").hidden) goto(lastStep()); return; }
    if (!m[1]) toStart(); else if (!A || A.id !== m[1]) openAudit(m[1]); else { show("page"); render(); }
  }
  window.addEventListener("popstate", route);
  $("#navAudit").onclick = () => (A && $("#audit").hidden ? take(A) : toStart());
  // Back to the step they were on
  const lastStep = () => +(document.querySelector("#stepper li.active") || { dataset: { step: 1 } }).dataset.step;
  $("#navBuild").onclick = () => goto(lastStep());
  // "Audit this deck" on a deck this app built
  window.auditDeck = (text, bracket) => {
    draft = Object.assign(blank(bracket), { text });
    toStart();
    toast("Answer the questions, then audit");
  };

  // One change: send it, draw what comes back. Everything on the page is locked while it runs.
  async function change(path, body, said) {
    if (busy) return false;
    busy = true;
    document.body.classList.add("au-busy");
    const before = new Set(Object.keys(A.cards)), from = here(), id = A.id;
    try {
      const data = await api(path, Object.assign({ id }, body));
      if (A && A.id === id) A = data;
      if (here() !== from) return true;  // saved, but they've gone somewhere else
      fresh = new Set(Object.keys(data.cards).filter((n) => !before.has(n)));
      returnTo = null;
      closeDialog();
      take(data);
      const head = $("#auditPage h2");  // the page was drawn again: keep keyboard users on it, where the result is
      head.tabIndex = -1;
      head.focus({ preventScroll: true });
      if (said) toast(said);
      return true;
    } catch (e) { toast(e.message, true); return false; } finally { busy = false; document.body.classList.remove("au-busy"); }
  }

  // ---------------------------------------------------------------------------------------------- the questions
  const choice = (name, options, now) => `<div class="au-choices" role="radiogroup">${options.map(([v, label, small]) => `
    <label class="au-choice"><input type="radio" name="${name}" value="${esc(v)}" ${String(now) === String(v) ? "checked" : ""}>
      <span><b>${esc(label)}</b>${small ? `<small>${esc(small)}</small>` : ""}</span></label>`).join("")}</div>`;

  function questions(s) {
    return `
      <fieldset><legend>How strong is your table?</legend>
        ${choice("bracket", BRACKETS.slice(0, 4).map((b) => [b.n, `Bracket ${b.n}`, b.name]), s.bracket)}</fieldset>
      <fieldset><legend>Does the deck still win if your commander dies two or three times?</legend>
        ${choice("role", ROLES, s.role)}</fieldset>
      <fieldset><legend>What kind of deck is it?</legend>
        ${choice("module", ARCHETYPES, s.module || "")}</fieldset>
      <details class="au-more"><summary>More about your deck</summary>
        <label class="au-field">How does it win?
          <select name="profile">${PLANS.map(([v, t]) => `<option value="${v}" ${(s.profile || "P1") === v ? "selected" : ""}>${esc(t)}</option>`).join("")}</select></label>
        <fieldset class="au-checks"><legend>Does your commander do any of these by itself, every turn?</legend>
          ${COVERS.map(([v, t]) => `<label><input type="checkbox" name="overlap" value="${v}" ${s.overlap && s.overlap[v] ? "checked" : ""}> ${esc(t)}</label>`).join("")}</fieldset>
        <label class="au-checks"><input type="checkbox" name="ladder" ${s.ladder === "B" ? "checked" : ""}>
          My commander costs three or less and isn't green, but I still want two-mana rocks</label>
      </details>`;
  }
  function answers(form) {
    const f = new FormData(form);
    return { bracket: +f.get("bracket"), role: f.get("role") || "", module: f.get("module") || "", profile: f.get("profile"),
      ladder: f.get("ladder") ? "B" : "A", overlap: Object.fromEntries(f.getAll("overlap").map((k) => [k, 1])) };
  }

  async function renderStart() {
    $("#auditStart").innerHTML = `
      <div class="au-start">
        <header><h2>Audit a deck</h2>
          <p>Bring any Commander deck. You'll see what it has, what it's missing, and what every fix would change.</p></header>
        <form id="auForm">
          <div class="au-list">
            <label for="auText">Your decklist</label>
            <textarea id="auText" spellcheck="false" placeholder="Paste a list from Moxfield, Archidekt or anywhere else, or paste an Archidekt link">${esc(draft.text)}</textarea>
            <div class="au-drop"><button type="button" class="ghost small" id="auFileBtn">Choose a file</button>
              <span>or drop one here. Text and CSV exports both work.</span>
              <input type="file" id="auFile" accept=".txt,.csv,.dek,text/plain,text/csv" hidden></div>
            <label class="au-field" id="auLead" ${draft.commander ? "" : "hidden"}>Your commander
              <input id="auCommander" list="auNames" autocomplete="off" value="${esc(draft.commander)}" placeholder="Only if the list doesn't say"></label>
            <datalist id="auNames"></datalist>
          </div>
          <div class="au-questions">${questions(draft.settings)}
            <p class="au-error" id="auError" role="alert" hidden></p>
            <button class="primary" type="submit">Audit this deck</button>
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
        if (here() === from) take(data, true);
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
    box.innerHTML = data.audits.length ? `<h3>Your decks</h3><ul class="au-saved">${data.audits.map((a) => `
      <li><button type="button" data-open="${a.id}"><img src="${esc(artCrop(a.image))}" alt="" loading="lazy">
        <span><b>${esc(a.name)}</b><small>${esc(a.name === a.commander ? "" : a.commander + ", ")}bracket ${a.bracket}${a.changes ? `, ${plural(a.changes, "change")}` : ""}</small></span></button>
        <button type="button" class="au-x" data-del="${a.id}" data-name="${esc(a.name)}" aria-label="Delete ${esc(a.name)}">×</button></li>`).join("")}</ul>` : "";
    box.querySelectorAll("[data-open]").forEach((b) => (b.onclick = () => openAudit(b.dataset.open)));
    box.querySelectorAll("[data-del]").forEach((b) => (b.onclick = async () => {
      if (!(await ask(`Delete the audit of ${b.dataset.name}? This can't be undone.`, "Delete"))) return;
      try {
        renderSaved(await api("/api/audit/delete", { id: b.dataset.del }));
        if (A && A.id === b.dataset.del) A = null;
      } catch (e) { toast(e.message, true); }
    }));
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

  // ---------------------------------------------------------------------------------------------- the audit
  function render() {
    const by = (g) => A.findings.filter((f) => f.group === g);
    const fix = by("fix"), look = by("look"), kept = by("kept");
    if (!open) {
      const hurt = new Set(fix.map((f) => f.key));
      open = new Set(A.categories.filter((c) => [c.main, ...c.subs].some((r) => hurt.has(r.key) || r.zones.some((z) => hurt.has(z.key)))).map((c) => c.key));
    }
    const lead = A.cards[A.commanders[0]], s = A.settings;
    const kind = A.archetype ? `${A.archetype.name}, ` : "";
    $("#auditPage").innerHTML = `
      <header class="au-head" style="--art:url('${esc(artCrop(lead.image))}')">
        <div class="au-who"><button type="button" class="au-name" data-card="${esc(A.commanders[0])}">${esc(A.commanders.join(" and "))}</button>
          <span>${kind}Bracket ${s.bracket}</span><button type="button" class="linkish" id="auSettings">Change</button></div>
        <h2 class="${A.verdict.state}">${esc(A.verdict.headline)}</h2>
        ${A.verdict.could_change.length ? `<p>This could change once you settle ${plural(A.verdict.could_change.length, "card")}. <button type="button" class="linkish" id="auToConfirm">Settle ${A.verdict.could_change.length === 1 ? "it" : "them"}</button></p>` : ""}
        <div class="au-actions">
          <button type="button" class="ghost small" id="auUndo" ${A.can_undo ? "" : "disabled"}>${A.can_undo ? "Undo " + esc(undoLabel()) : "Nothing to undo"}</button>
          <button type="button" class="ghost small" id="auCopy">Copy decklist</button>
          <button type="button" class="ghost small" id="auReport">Download audit</button>
          <button type="button" class="ghost small" id="auNew">Audit another deck</button></div>
      </header>
      ${findings("Fix these, or keep them on purpose", fix, "fix", 4)}
      ${piles()}
      <section class="au-sec"><h3>How it should play out</h3>
        <ol class="au-turns">${A.turns.map((t) => `<li><b>${esc(t.turn)}</b><span>${esc(t.do)}</span></li>`).join("")}</ol></section>
      ${A.archetype ? `<section class="au-sec"><h3>${esc(A.archetype.name)}</h3><p class="au-about">${esc(A.archetype.engine)}</p>
        <div class="au-rows">${A.archetype.parts.map(rowHtml).join("")}</div></section>` : ""}
      <section class="au-sec"><div class="au-sechead"><h3>Every category</h3><button type="button" class="linkish" id="auAll">${allOpen() ? "Close all" : "Open all"}</button></div>
        ${A.categories.map(category).join("")}</section>
      ${findings("Worth a look", look, "look", 3)}
      ${findings("Kept on purpose", kept, "kept", 20)}
      ${confirmHtml()}
      <section class="au-sec"><h3>Deck rules</h3><div class="au-rows">${A.rules.map(rowHtml).join("")}</div></section>
      <section class="au-sec"><h3>Not measured</h3><p class="au-about">These need real games, or your judgment:</p>
        <ul class="au-plain">${A.unmeasured.map((u) => `<li>${esc(u)}</li>`).join("")}</ul>
        ${cardDataHtml()}</section>`;
    wire();
  }
  // How fresh the card data is, and where it disagrees with the primer's own lists.
  function cardDataHtml() {
    const d = A.card_data, x = d.differs || {};
    const day = new Date(d.from + "T12:00:00").toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" });
    const said = [["new_game_changers", "are Game Changers now but aren't on the primer's list"], ["dropped_game_changers", "are on the primer's Game Changers list, but Scryfall doesn't list them"],
      ["legality", "have a different legality than the primer says"]].filter(([k]) => (x[k] || []).length);
    return `<p class="au-about">Checked against primer version ${esc(A.primer)}, with card data from ${esc(day)}. New cards arrive by themselves every day.</p>
      ${d.error ? `<p class="au-about">The last card update didn't work: ${esc(d.error)}</p>` : ""}
      ${said.map(([k, t]) => `<p class="au-about">The primer may need a patch: ${esc(x[k].join(", "))} ${t}.</p>`).join("")}`;
  }
  const undoLabel = () => {
    const c = A.changes[A.changes.length - 1];
    return c.cut && c.add ? `${c.cut} → ${c.add}` : c.add ? `adding ${c.add}` : c.cut ? `cutting ${c.cut}` : "the last change";
  };
  const allOpen = () => A.categories.every((c) => open.has(c.key));

  // ---------------------------------------------------------------------------------------------- findings
  function findings(title, list, group, first) {
    if (!list.length) return "";
    const item = (f) => `
      <li class="au-find ${group}">
        <div><p>${esc(f.text)}</p>${f.risk ? `<small>${esc(f.risk)}</small>` : ""}
          ${f.ask.length ? `<small>Depends on ${f.ask.map((n) => cardLink(n)).join(", ")}.</small>` : ""}</div>
        <div class="au-btns">
          ${f.kind === "unresolved" ? `${f.suggestions.map((n) => `<button type="button" class="ghost small" data-line="${esc(f.line)}" data-is="${esc(n)}">It's ${esc(n)}</button>`).join("")}
            <button type="button" class="ghost small" data-line="${esc(f.line)}">Remove the line</button>` : ""}
          ${f.can_fix ? `<button type="button" class="${group === "fix" ? "primary" : "ghost"} small" data-fix="${esc(f.key)}">See fixes</button>` : ""}
          ${f.can_keep ? `<button type="button" class="ghost small" data-keep="${esc(f.key)}">Keep it anyway</button>` : ""}
          ${group === "kept" ? `<button type="button" class="ghost small" data-unkeep="${esc(f.key)}">Stop keeping it</button>` : ""}</div>
      </li>`;
    const more = list.slice(first);
    return `<section class="au-sec au-finds ${group}"><h3>${esc(title)}</h3><ul>${list.slice(0, first).map(item).join("")}</ul>
      ${more.length ? `<details data-open="more:${group}" ${open.has("more:" + group) ? "open" : ""}><summary>${more.length} more</summary><ul>${more.map(item).join("")}</ul></details>` : ""}</section>`;
  }
  const cardLink = (n) => `<button type="button" class="au-card" data-card="${esc(n)}" data-img="${esc(img((A.cards[n] || {}).image))}">${esc(n)}</button>`;

  // ---------------------------------------------------------------------------------------------- the piles
  function lightable() {
    const rows = [];
    A.categories.filter((c) => c.key !== "lands").forEach((c) => {
      rows.push(c.main);
      if (c.key === "plan") rows.push(...c.subs.filter((r) => r.key === "protection" || r.key === "closers"));
    });
    return rows.concat(A.archetype ? A.archetype.parts : []);
  }
  function piles() {
    const c = A.curve, row = light && rowByKey(light);
    const lit = row ? new Set(row.cards.map((x) => x.name)) : null;
    const tallest = Math.max(...c.piles.map((p) => Math.max(p.have, p.ideal)), 1);
    const avg = c.notes.find((n) => n.key === "avg_mv");
    return `<section class="au-sec au-curve"><div class="au-sechead"><h3>Your mana curve</h3>
        <p>Average cost <b>${esc(avg.value)}</b>, aim for ${esc(avg.aim)}. The gold line marks the ideal for a ${c.commander_mv}-mana commander.</p></div>
      <div class="au-lights" role="group" aria-label="Show one category">
        <button type="button" data-light="" aria-pressed="${!light}">Everything</button>
        ${lightable().map((r) => `<button type="button" data-light="${esc(r.key)}" aria-pressed="${light === r.key}">${esc(r.label)}</button>`).join("")}</div>
      <div class="au-piles" style="--tall:${tallest}">${c.piles.map((p) => {
        const cards = lit ? [...p.cards].sort((a, b) => lit.has(b) - lit.has(a)) : p.cards;
        const n = lit ? p.cards.filter((x) => lit.has(x)).length : p.have;
        return `<div class="au-pile"><div class="au-stack">
          ${[...cards].reverse().map((x) => `<button type="button" class="au-strip ${lit && !lit.has(x) ? "dim" : ""} ${fresh.has(x) ? "fresh" : ""}" data-card="${esc(x)}"
            data-img="${esc(img(A.cards[x].image))}" style="background-image:${strip(x)}" aria-label="${esc(x)}"><span>${esc(x)}</span></button>`).join("")}
          ${lit ? "" : `<i class="au-ideal" style="--at:${p.ideal}"><em>${p.ideal}</em></i>`}</div>
          <div class="au-cost"><b>${n}</b><span>${p.label} mana</span></div></div>`;
      }).join("")}</div>
      ${row ? `<div class="au-lit">${zoneBars(row)}<p><b>${esc(row.label)}: ${esc(row.value)}</b>${aimText(row)} ${mark(row)}</p>${mvText(row)}</div>` : ""}
      <details class="au-notes" data-open="curve" ${open.has("curve") ? "open" : ""}><summary>Curve details</summary><div class="au-rows">${c.notes.map(rowHtml).join("")}</div></details>
    </section>`;
  }
  const zoneBars = (row) => row.zones.length ? `<div class="au-zonebars">${row.zones.map((z) => `
    <div class="${MARK[z.status]}" style="grid-column:${z.from}/${z.to + 1}"><b>${esc(z.have)}</b> ${aimFor(z)}</div>`).join("")}</div>` : "";
  const rowByKey = (k) => [...A.categories.flatMap((c) => [c.main, ...c.subs]), ...(A.archetype ? A.archetype.parts : []), ...A.curve.notes, ...A.rules].find((r) => r.key === k);

  // ---------------------------------------------------------------------------------------------- rows
  const aimFor = (x) => x.aim === "no target" ? "no target for this deck" : `aim for ${esc(x.aim)}`;
  const aimText = (r) => r.aim === "no target" ? "" : `, aim for ${esc(r.aim)}`;
  function spread(r) {
    if (!r.by_mv.length) return "";
    const top = Math.max(...r.by_mv, 1), inZone = (i) => r.zones.find((z) => i + 1 >= z.from && i + 1 <= z.to);
    const said = r.by_mv.map((n, i) => n ? `${n} at ${i === 5 ? "six or more" : i + 1}` : "").filter(Boolean).join(", ") || "none";
    return `<span class="au-spread" role="img" aria-label="Mana values: ${esc(said)}">${r.by_mv.map((n, i) => {
      const z = inZone(i);
      return `<span class="${z ? "z " + MARK[z.status] : ""}"><em>${n || ""}</em><i style="height:${n ? 3 + (n / top) * 21 : 0}px"></i><small>${i === 5 ? "6+" : i + 1}</small></span>`;
    }).join("")}</span>`;
  }
  const mvText = (r) => r.mv_target ? `<p class="au-mv"><b>Mana value target</b> ${esc(r.mv_target)}</p>` : "";
  const zoneText = (r) => r.zones.length ? `<ul class="au-zones">${r.zones.map((z) => `<li><span>${esc(z.span)}</span> ${esc(z.have)}, ${aimFor(z)} ${mark(z)}</li>`).join("")}</ul>` : "";
  function inside(r) {
    return `${zoneText(r)}
      ${r.odds ? `<p>${esc(r.odds.charAt(0).toUpperCase() + r.odds.slice(1))}.</p>` : ""}${r.note ? `<p>${esc(r.note)}</p>` : ""}
      ${r.ask.length ? `<p>This depends on ${r.ask.map(cardLink).join(", ")}.</p>` : ""}
      ${r.cards.length ? `<ul class="au-why">${r.cards.map((c) => {
        const name = A.cards[c.name] ? c.name : c.name.replace(/^\d+ /, "");
        return `<li>${A.cards[name] ? cardLink(name) : esc(c.name)} <span>${esc(c.why)}</span></li>`;
      }).join("")}</ul>` : `<p>No cards count here yet.</p>`}`;
  }
  const rowHtml = (r) => `<details class="au-row" data-open="${esc(r.key)}" ${open.has(r.key) ? "open" : ""}>
      <summary><span class="au-label">${esc(r.label)}${r.mv_target ? `<small>${esc(r.mv_target.replace(/\.$/, ""))}</small>` : ""}</span><span class="au-num"><b>${esc(r.value)}</b>${r.aim === "no target" ? "" : `<small>aim for ${esc(r.aim)}</small>`}</span>${mark(r) || "<span></span>"}${spread(r)}</summary>
      <div class="au-in">${inside(r)}</div></details>`;
  function category(c) {
    return `<details class="au-cat" data-open="${c.key}" ${open.has(c.key) ? "open" : ""}>
      <summary><span class="au-label"><b>${esc(c.title)}</b><small>${esc(c.about)}</small></span>
        <span class="au-num"><b>${esc(c.main.value)}</b><small>${aimFor(c.main)}</small></span>${mark(c.main)}${spread(c.main)}</summary>
      <div class="au-rows"><div class="au-sum">${mvText(c.main)}${zoneText(c.main)}${c.main.odds ? `<p>${esc(c.main.odds.charAt(0).toUpperCase() + c.main.odds.slice(1))}.</p>` : ""}${c.main.note ? `<p>${esc(c.main.note)}</p>` : ""}</div>
        ${c.subs.map(rowHtml).join("")}
        <details class="au-row" data-open="all:${c.key}" ${open.has("all:" + c.key) ? "open" : ""}><summary><span class="au-label">Every card here</span><span class="au-num"><small>${plural(c.main.cards.length, "card")}</small></span></summary>
          <div class="au-in">${inside(Object.assign({}, c.main, { mv_target: "", zones: [], odds: "", note: "" }))}</div></details></div></details>`;
  }

  function confirmHtml() {
    if (!A.confirm.length) return "";
    return `<section class="au-sec" id="auConfirm"><h3>Cards only you can settle</h3>
      <p class="au-about">I'm not sure how these work in your deck. Your answer counts for every deck you audit.</p>
      <ul class="au-asks">${A.confirm.flatMap((c) => c.jobs.map((j) => `<li><div><p>${cardLink(c.name)}: does it count as ${esc(j.ask)}?</p>
        <small>Why I ask: ${esc(j.why)}.${c.decides ? " Your answer changes a result." : ""}</small></div>
        <div class="au-btns"><button type="button" class="ghost small" data-tag="${esc(j.key)}" data-of="${esc(c.name)}" data-yes="1">Yes</button>
          <button type="button" class="ghost small" data-tag="${esc(j.key)}" data-of="${esc(c.name)}">No</button></div></li>`)).join("")}</ul></section>`;
  }

  // ---------------------------------------------------------------------------------------------- clicks
  function wire() {
    const root = $("#auditPage"), all = (s, fn) => root.querySelectorAll(s).forEach(fn);
    all("[data-card]", (b) => (b.onclick = (e) => { e.preventDefault(); openCard(b.dataset.card); }));
    all("[data-fix]", (b) => (b.onclick = () => openFix(b.dataset.fix)));
    all("[data-keep]", (b) => (b.onclick = () => openKeep(b.dataset.keep)));
    all("[data-unkeep]", (b) => (b.onclick = () => change("/api/audit/keep", { key: b.dataset.unkeep, keep: false })));
    all("[data-line]", (b) => (b.onclick = () => change("/api/audit/line", { line: b.dataset.line, name: b.dataset.is || null })));
    all("[data-tag]", (b) => (b.onclick = () => change("/api/audit/tag", { card: b.dataset.of, key: b.dataset.tag, value: !!b.dataset.yes }, "Got it. I'll remember that.")));
    all("[data-light]", (b) => (b.onclick = () => {
      light = b.dataset.light || null;
      root.querySelector(".au-curve").outerHTML = piles();
      wire();
      root.querySelector(`[data-light="${CSS.escape(light || "")}"]`).focus({ preventScroll: true });
    }));
    all("details[data-open]", (d) => (d.ontoggle = () => {
      open[d.open ? "add" : "delete"](d.dataset.open);
      $("#auAll").textContent = allOpen() ? "Close all" : "Open all";
    }));
    $("#auAll").onclick = () => {
      const to = !allOpen();
      all(".au-cat", (d) => (d.open = to));
    };
    $("#auUndo").onclick = () => change("/api/audit/undo", {}, "Undone");
    $("#auNew").onclick = () => { draft = blank(); toStart(); };
    $("#auSettings").onclick = openSettings;
    if ($("#auToConfirm")) $("#auToConfirm").onclick = () => $("#auConfirm").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    $("#auCopy").onclick = async () => {
      try { await navigator.clipboard.writeText(A.decklist); toast("Decklist copied. It pastes into Moxfield or Archidekt."); }
      catch { download(A.decklist, "deck"); }
    };
    $("#auReport").onclick = async () => {
      try { download((await api("/api/audit/report", { id: A.id })).text, "audit"); } catch (e) { toast(e.message, true); }
    };
  }
  bindPreview($("#auditPage"));
  function download(text, what) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text + "\n"], { type: "text/plain" }));
    a.download = `${A.name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}-${what}.txt`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  // ---------------------------------------------------------------------------------------------- dialogs
  function dialog(html) {
    if ($("#modal").hidden) returnTo = document.activeElement;
    $("#preview").hidden = true;
    $("#modalBody").innerHTML = `<div class="au-dialog">${html}</div>`;
    $("#modal").hidden = false;
    const first = $("#modalBody").querySelector("h3");
    if (first) { first.tabIndex = -1; first.focus(); }
  }
  new MutationObserver(() => { if ($("#modal").hidden && returnTo && returnTo.isConnected) { returnTo.focus({ preventScroll: true }); returnTo = null; } })
    .observe($("#modal"), { attributes: true, attributeFilter: ["hidden"] });

  function ideaHtml(i, n) {
    const pic = (name, card, verb) => name ? `<figure>${picture(card)}<figcaption>${verb} <b>${esc(name)}</b></figcaption></figure>` : "";
    const shown = i.effects.filter((e) => e.change !== "same"), rest = i.effects.filter((e) => e.change === "same");
    const line = (e) => `<li class="${e.change}"><span>${esc(e.label)}</span> ${esc(e.before)} → ${esc(e.after)}${e.change === "worse" ? ` <em>aim for ${esc(e.aim)}</em>` : ""}</li>`;
    return `<li class="au-idea ${i.clean ? "" : "cost"}"><div class="au-pics">${pic(i.cut, A.cards[i.cut], "Cut")}${pic(i.add, i.add_card, "Add")}</div>
      <div class="au-does"><p>${i.clean ? (i.combos_checked ? "Nothing else gets worse." : "No count gets worse, but I couldn't check it for two-card combos.") : "This has a cost."} ${esc(i.curve)}</p>
        <ul>${shown.map(line).join("")}${rest.slice(0, shown.length ? 2 : 4).map(line).join("")}</ul>
        ${i.flavor ? `<p class="au-flavor">${esc(i.flavor.charAt(0).toUpperCase() + i.flavor.slice(1))}.</p>` : ""}
        <button type="button" class="primary small" data-idea="${n}">${i.cut && i.add ? "Swap" : i.add ? "Add it" : "Cut it"}</button>
        ${i.price ? `<small>about $${(+i.price).toFixed(2)}</small>` : ""}</div></li>`;
  }
  // Loads ideas into `box`. A newer question, or a closed dialog, drops an old answer.
  async function loadIdeas(box, body, none) {
    const mine = ++asked;
    box.innerHTML = `<p class="au-wait">Trying changes on your deck…</p>`;
    try {
      const id = A.id, { ideas } = await api("/api/audit/ideas", Object.assign({ id }, body));
      if (mine !== asked || A.id !== id || !box.isConnected) return;
      box.innerHTML = ideas.length ? `<ul class="au-ideas">${ideas.map(ideaHtml).join("")}</ul>` : `<p>${esc(none)}</p>`;
      box.querySelectorAll("[data-idea]").forEach((b) => (b.onclick = () => {
        const i = ideas[+b.dataset.idea];
        change("/api/audit/swap", { cut: i.cut, add: i.add }, i.cut && i.add ? `${i.cut} → ${i.add}` : i.add ? `Added ${i.add}` : `Cut ${i.cut}`);
      }));
    } catch (e) { if (mine === asked && box.isConnected) box.innerHTML = `<p class="au-error">${esc(e.message)}</p>`; }
  }

  function openFix(key) {
    const f = A.findings.find((x) => x.key === key);
    dialog(`<h3>${esc(f.text)}</h3>${f.risk ? `<p>${esc(f.risk)}</p>` : ""}<div id="auIdeas"></div>`);
    loadIdeas($("#auIdeas"), { key }, "I couldn't find one change that helps. Click any card on the page to try your own.");
  }

  function openKeep(key) {
    const f = A.findings.find((x) => x.key === key);
    dialog(`<h3>Keep it anyway?</h3><p>${esc(f.text)} ${esc(f.risk)}</p>
      <p>It stays on the page with its real number. If the number gets worse, I'll ask again.${f.kind === "violation" ? " This breaks a bracket rule, so tell your table before you play." : ""}</p>
      <div class="au-btns">${REASONS.map((r) => `<button type="button" class="ghost" data-reason="${esc(r)}">${esc(r)}</button>`).join("")}</div>
      <form id="auReason"><label class="au-field">Or say why in your own words<input maxlength="200" placeholder="You can leave this blank"></label><button class="primary small" type="submit">Keep it</button></form>`);
    $("#modalBody").querySelectorAll("[data-reason]").forEach((b) => (b.onclick = () => change("/api/audit/keep", { key, reason: b.dataset.reason }, "Kept on purpose")));
    $("#auReason").onsubmit = (e) => { e.preventDefault(); change("/api/audit/keep", { key, reason: e.target.querySelector("input").value.trim() }, "Kept on purpose"); };
  }

  function openCard(name) {
    const c = A.cards[name], leads = A.commanders.includes(name);
    const has = new Set(c.jobs.map((j) => j.key)), said = c.answers || {};
    dialog(`<div class="au-cardhead"><div>${picture(c)}</div><div>
        <h3>${esc(name)}</h3>${c.written ? `<p>Written as ${esc(c.written)} in your list.</p>` : ""}
        <h4>What it counts as</h4>
        ${c.jobs.length ? `<ul class="au-jobs">${c.jobs.map((j) => `<li><div><b>${esc(j.label)}</b><small>${esc(j.why)}${j.sure ? "" : ". I'm not sure about this one"}</small></div>
          ${j.key in said ? `<button type="button" class="linkish" data-ans="${esc(j.key)}" data-v="">Take back</button>` : `<button type="button" class="linkish" data-ans="${esc(j.key)}" data-v="no">It doesn't</button>`}</li>`).join("")}</ul>` : `<p>Nothing the audit tracks.</p>`}
        ${Object.entries(said).filter(([, v]) => !v).map(([k]) => `<p class="au-no">You said it isn't ${esc((A.job_names[k] || k).toLowerCase())}. <button type="button" class="linkish" data-ans="${esc(k)}" data-v="">Take back</button></p>`).join("")}
        <label class="au-field">It also counts as<select id="auAlso"><option value="">Choose a job</option>${A.jobs_here.filter((k) => !has.has(k)).map((k) => [k, A.job_names[k]]).map(([k, t]) => `<option value="${esc(k)}">${esc(t)}</option>`).join("")}</select></label>
      </div></div>
      ${leads ? `<p>This is your commander, so it stays.</p>` : `<h4>Replace it</h4>
        <form id="auOwn" class="au-own"><input list="auOwnNames" autocomplete="off" aria-label="A card of your own" placeholder="Type any card to see what it would change"><datalist id="auOwnNames"></datalist>
          <button class="ghost small" type="submit">Try it</button><button class="ghost small" type="button" id="auCut">Just cut it</button></form><div id="auIdeas"></div>`}`);
    const answer = (key, v) => change("/api/audit/tag", { card: name, key, value: v }, "Got it. I'll remember that.");
    $("#modalBody").querySelectorAll("[data-ans]").forEach((b) => (b.onclick = () => answer(b.dataset.ans, b.dataset.v === "no" ? false : null)));
    $("#auAlso").onchange = (e) => e.target.value && answer(e.target.value, true);
    if (leads) return;
    const own = $("#auOwn").querySelector("input");
    suggestNames(own, $("#auOwnNames"));
    $("#auOwn").onsubmit = (e) => { e.preventDefault(); if (own.value.trim()) loadIdeas($("#auIdeas"), { card: name, add: own.value.trim() }, ""); };
    $("#auCut").onclick = () => change("/api/audit/swap", { cut: name, add: null }, `Cut ${name}`);
    loadIdeas($("#auIdeas"), { card: name }, "No replacement helps this deck. Type a card of your own.");
  }

  function openSettings() {
    dialog(`<h3>About this deck</h3><form id="auSet" class="au-questions">${questions(A.settings)}<button class="primary" type="submit">Audit again</button></form>`);
    $("#auSet").onsubmit = (e) => { e.preventDefault(); change("/api/audit/settings", answers(e.target)); };
  }

  if (location.hash.startsWith("#audit")) route();
})();
