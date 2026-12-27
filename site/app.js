(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  const GROUP_COLORS = {
    "Languages": "#2563eb",
    "ML and Deep Learning": "#7c3aed",
    "Generative AI": "#db2777",
    "MLOps and Cloud": "#0891b2",
    "Data Engineering": "#d97706",
    "Telecom": "#16a34a",
    "Practices": "#64748b",
  };
  // Skills ticked by default in "My skills". Change them by tapping.
  const DEFAULT_OWNED = ["Python", "Machine Learning", "PyTorch", "Transformers", "LLM", "RAG", "OFDM"];
  const MIN_WEEK_TOTAL = 8;   // ignore weeks with fewer postings than this when measuring trends
  const MIN_WEEKS = 6;        // need this many usable weeks to show a trend
  const FLAT = 5;             // changes below this many percent count as flat
  const TOP_SKILLS = 10;

  let D = null;
  const state = { country: "all", query: "", sort: "volume", open: null };
  let owned = new Set(DEFAULT_OWNED);

  try {
    const saved = JSON.parse(localStorage.getItem("owned-skills") || "null");
    if (Array.isArray(saved)) owned = new Set(saved);
  } catch (e) { /* storage not available, keep defaults */ }

  fetch("data.json")
    .then((r) => r.json())
    .then((data) => { D = data; init(); })
    .catch(() => {
      document.querySelector("main").innerHTML =
        '<p class="card">Could not load data.json. Run <code>python src/build_site.py</code> first.</p>';
    });

  function init() {
    $("demo-banner").hidden = !D.demo;
    $("footer-note").textContent = "Data updated: " + D.generated_at.replace("T", " ") + " UTC";

    const pills = [["all", "All countries"]].concat(Object.entries(D.countries));
    $("countries").innerHTML = pills
      .map(([c, name]) => `<button class="pill" data-c="${c}">${esc(name)}</button>`).join("");
    $("countries").addEventListener("click", (e) => {
      const b = e.target.closest("[data-c]");
      if (b) { state.country = b.dataset.c; render(); }
    });
    $("search").addEventListener("input", (e) => { state.query = e.target.value.trim().toLowerCase(); render(); });
    $("sort").addEventListener("click", (e) => {
      const b = e.target.closest("[data-sort]");
      if (b) { state.sort = b.dataset.sort; render(); }
    });
    $("roles").addEventListener("click", (e) => {
      const skill = e.target.closest("[data-skill]");
      if (skill) { toggleOwned(skill.dataset.skill); return; }
      const head = e.target.closest("[data-role]");
      if (head) {
        state.open = state.open === head.dataset.role ? null : head.dataset.role;
        renderRoles();
      }
    });
    $("chips").addEventListener("click", (e) => {
      const b = e.target.closest("[data-skill]");
      if (b) toggleOwned(b.dataset.skill);
    });
    render();
  }

  function toggleOwned(skill) {
    owned.has(skill) ? owned.delete(skill) : owned.add(skill);
    try { localStorage.setItem("owned-skills", JSON.stringify(Array.from(owned))); } catch (e) { /* ignore */ }
    renderRoles();
    renderChips();
  }

  /* ---------- data helpers ---------- */

  const codes = () => (state.country === "all" ? Object.keys(D.countries) : [state.country]);

  function addTo(target, source) {
    Object.entries(source || {}).forEach(([k, v]) => { target[k] = (target[k] || 0) + v; });
  }

  function weekTotals() {
    const t = {};
    codes().forEach((c) => addTo(t, D.week_totals[c]));
    return t;
  }

  function usableWeeks(totals) {
    return D.weeks.filter((w) => (totals[w] || 0) >= MIN_WEEK_TOTAL);
  }

  // Share of all postings, recent weeks versus the weeks before. Null if there is not enough history.
  function change(counts, totals, weeks) {
    if (weeks.length < MIN_WEEKS) return null;
    const k = Math.min(4, Math.floor(weeks.length / 2));
    const sum = (obj, ws) => ws.reduce((a, w) => a + (obj[w] || 0), 0);
    const recent = weeks.slice(-k), before = weeks.slice(-2 * k, -k);
    const rc = sum(counts, recent), pc = sum(counts, before);
    if (rc + pc < 10) return null; // too few postings to say anything
    const r = rc / sum(totals, recent);
    const p = pc / sum(totals, before);
    if (p === 0) return Infinity;
    return ((r - p) / p) * 100;
  }

  function badge(pct) {
    if (pct === null) return '<span class="badge" title="Not enough data yet">n/a</span>';
    if (pct === Infinity) return '<span class="badge up">New</span>';
    if (Math.abs(pct) < FLAT) return '<span class="badge">Flat</span>';
    const cls = pct > 0 ? "up" : "down";
    return `<span class="badge ${cls}">${pct > 0 ? "▲ +" : "▼ "}${Math.round(pct)}%</span>`;
  }

  function sparkline(counts, totals, weeks) {
    if (weeks.length < 3) return '<svg class="spark"></svg>';
    const vals = weeks.map((w) => (totals[w] ? (counts[w] || 0) / totals[w] : 0));
    // smooth a little so one odd week does not dominate
    const sm = vals.map((_, i) => {
      const a = vals.slice(Math.max(0, i - 1), i + 2);
      return a.reduce((x, y) => x + y, 0) / a.length;
    });
    const lo = Math.min(...sm), hi = Math.max(...sm), span = hi - lo || 1;
    const W = 96, H = 28, pad = 3;
    const pts = sm.map((v, i) => [
      (i / (sm.length - 1)) * W,
      H - pad - ((v - lo) / span) * (H - 2 * pad),
    ]);
    const d = pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" ");
    return `<svg class="spark" viewBox="0 0 ${W} ${H}" aria-hidden="true"><path d="${d}"/></svg>`;
  }

  function roleStats() {
    const totals = weekTotals();
    const weeks = usableWeeks(totals);
    const all = codes().reduce((a, c) => a + (D.totals[c] || 0), 0);
    return D.roles.map((role) => {
      let n = 0;
      const wk = {}, skills = {};
      codes().forEach((c) => {
        n += (D.role_counts[c] || {})[role] || 0;
        addTo(wk, (D.role_weeks[c] || {})[role]);
        addTo(skills, ((D.skills_by_role[c] || {})[role]) || {});
      });
      return { role, n, share: all ? (100 * n) / all : 0, wk, skills, change: change(wk, totals, weeks) };
    }).filter((r) => r.n > 0);
  }

  /* ---------- rendering ---------- */

  function render() {
    document.querySelectorAll("#countries .pill").forEach((b) => b.classList.toggle("on", b.dataset.c === state.country));
    document.querySelectorAll("#sort button").forEach((b) => b.classList.toggle("on", b.dataset.sort === state.sort));
    renderRoles();
    renderRising();
    renderChips();
  }

  function renderRoles() {
    const totals = weekTotals();
    const weeks = usableWeeks(totals);
    let rows = roleStats();
    if (state.query) rows = rows.filter((r) => r.role.toLowerCase().includes(state.query));
    if (state.sort === "growth") {
      const key = (c) => (c === null ? -1e9 : c === Infinity ? 1e6 : c);
      rows.sort((a, b) => key(b.change) - key(a.change));
    } else {
      rows.sort((a, b) => b.n - a.n);
    }
    const maxShare = Math.max(...rows.map((r) => r.share), 1);
    if (state.open === null && rows.length) state.open = rows[0].role;

    const hasTrend = weeks.length >= MIN_WEEKS;
    $("roles-hint").textContent = hasTrend
      ? "Growth compares the last weeks with the weeks before, as a share of all postings. Tap a role to see its skills."
      : "Not enough weeks of data for growth yet. Roles are ranked by number of postings. Tap a role to see its skills.";

    $("roles").innerHTML = rows.length
      ? rows.map((r, i) => roleCard(r, i + 1, maxShare, totals, weeks)).join("")
      : '<p class="empty">No role matches your search.</p>';
  }

  function roleCard(r, rank, maxShare, totals, weeks) {
    const open = state.open === r.role;
    return `<article class="role">
      <button class="role-head" data-role="${esc(r.role)}" aria-expanded="${open}">
        <span class="rank">${rank}</span>
        <span>
          <span class="role-name">${esc(r.role)}</span><br>
          <span class="role-meta">${r.n.toLocaleString()} postings, ${r.share.toFixed(0)}% of all</span>
          <span class="share-bar"><span style="width:${((r.share / maxShare) * 100).toFixed(0)}%"></span></span>
        </span>
        ${sparkline(r.wk, totals, weeks)}
        ${badge(r.change)}
      </button>
      ${open ? roleBody(r) : ""}
    </article>`;
  }

  function roleBody(r) {
    const top = Object.entries(r.skills)
      .map(([s, v]) => [s, (100 * v) / r.n])
      .sort((a, b) => b[1] - a[1])
      .slice(0, TOP_SKILLS);
    const have = top.filter(([s]) => owned.has(s)).length;

    // Job snippets are cut short, so exact shares are too low. Rank skills against each other instead.
    const topP = top.length ? top[0][1] : 1;
    const tiers = [
      ["Most requested", top.slice(0, 3)],
      ["Common", top.slice(3, 7)],
      ["Also seen", top.slice(7)],
    ];
    let html = `<div class="role-body">
      <div class="match">You have <strong>${have} of the top ${top.length}</strong> skills for this role. Tap a skill to mark it.</div>
      <p class="note">Bars compare skills with each other. Percentages are lower than reality because each posting is cut after 500 characters.</p>`;
    tiers.forEach(([label, list]) => {
      if (!list.length) return;
      html += `<h3>${label}</h3>` + list.map(([s, p]) => skillRow(s, p, topP)).join("");
    });
    html += countryTable(r.role, top.slice(0, 8).map((x) => x[0]));
    return html + "</div>";
  }

  function skillRow(s, p, maxP) {
    const color = GROUP_COLORS[D.skill_group[s]] || "#64748b";
    const have = owned.has(s);
    return `<button class="skill-row ${have ? "have" : ""}" data-skill="${esc(s)}" aria-pressed="${have}">
      <span class="tick">${have ? "✓" : ""}</span>
      <span class="skill-name"><span class="dot" style="background:${color}"></span>${esc(s)}</span>
      <span class="skill-bar"><span style="width:${((p / maxP) * 100).toFixed(0)}%;background:${color}"></span></span>
      <span class="pct">${p.toFixed(0)}%</span>
    </button>`;
  }

  function countryTable(role, skills) {
    const cs = Object.keys(D.countries);
    const share = (c, s) => {
      const n = (D.role_counts[c] || {})[role] || 0;
      return n ? (100 * (((D.skills_by_role[c] || {})[role] || {})[s] || 0)) / n : null;
    };
    let max = 0;
    skills.forEach((s) => cs.forEach((c) => { max = Math.max(max, share(c, s) || 0); }));
    let html = '<h3>By country</h3><div class="table-wrap"><table><tr><th>Skill</th>' +
      cs.map((c) => `<th>${esc(D.countries[c])}</th>`).join("") + "</tr>";
    skills.forEach((s) => {
      html += `<tr><td>${esc(s)}</td>`;
      cs.forEach((c) => {
        const p = share(c, s);
        if (p === null) { html += "<td>-</td>"; return; }
        const w = max ? Math.round((p / max) * 80) : 0;
        html += `<td class="cell" style="background:color-mix(in srgb, var(--accent) ${w}%, transparent)">${p.toFixed(0)}%</td>`;
      });
      html += "</tr>";
    });
    html += "<tr><td><em>Postings</em></td>" +
      cs.map((c) => `<td>${(((D.role_counts[c] || {})[role]) || 0).toLocaleString()}</td>`).join("") + "</tr>";
    return html + "</table></div>";
  }

  function renderRising() {
    const totals = weekTotals();
    const weeks = usableWeeks(totals);
    if (weeks.length < MIN_WEEKS) {
      $("rising-hint").textContent = "Needs more weeks of data.";
      $("rising").innerHTML = "";
      return;
    }
    $("rising-hint").textContent = "Change in the share of postings that mention the skill, in percentage points.";
    const names = new Set();
    codes().forEach((c) => Object.keys(D.skill_weeks[c] || {}).forEach((s) => names.add(s)));
    const k = Math.min(4, Math.floor(weeks.length / 2));
    const recent = weeks.slice(-k), before = weeks.slice(-2 * k, -k);
    const sum = (obj, ws) => ws.reduce((a, w) => a + (obj[w] || 0), 0);
    const rows = [];
    names.forEach((s) => {
      const wk = {};
      codes().forEach((c) => addTo(wk, (D.skill_weeks[c] || {})[s]));
      const r = (100 * sum(wk, recent)) / sum(totals, recent);
      const p = (100 * sum(wk, before)) / sum(totals, before);
      if (r < 2) return;
      rows.push({ s, wk, now: r, delta: r - p });
    });
    rows.sort((a, b) => b.delta - a.delta);
    $("rising").innerHTML = rows.slice(0, 10).map((x) => {
      const cls = x.delta >= 0.5 ? "up" : x.delta <= -0.5 ? "down" : "";
      const sign = x.delta > 0 ? "+" : "";
      return `<div class="rise-row">
        <span>${esc(x.s)} <span class="role-meta">${x.now.toFixed(0)}% now</span></span>
        ${sparkline(x.wk, totals, weeks)}
        <span class="badge ${cls}">${sign}${x.delta.toFixed(1)} pts</span>
      </div>`;
    }).join("");
  }

  function renderChips() {
    const overall = {};
    Object.values(D.skills).forEach((c) => addTo(overall, c));
    const names = Object.keys(overall).sort((a, b) => overall[b] - overall[a]).slice(0, 40);
    owned.forEach((s) => { if (!names.includes(s) && D.skill_group[s]) names.push(s); });
    $("chips").innerHTML = names
      .map((s) => `<button class="chip ${owned.has(s) ? "on" : ""}" data-skill="${esc(s)}">${esc(s)}</button>`).join("");
  }
})();
