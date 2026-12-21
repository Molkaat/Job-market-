(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const LINE_COLORS = ["#2563eb", "#dc2626", "#16a34a", "#d97706", "#7c3aed", "#0891b2", "#db2777", "#65a30d"];
  // Skills ticked by default in "My gap". Change them with the chips.
  const DEFAULT_OWNED = ["Python", "Machine Learning", "PyTorch", "Transformers", "LLM", "RAG", "OFDM"];

  let D = null;
  let charts = {};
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
    fill($("country"), [["all", "All countries"]].concat(Object.entries(D.countries)));
    fill($("role"), [["all", "All roles"]].concat(D.roles.map((r) => [r, r])));
    const groups = Array.from(new Set(Object.values(D.skill_group))).sort();
    fill($("group"), [["all", "All skill groups"]].concat(groups.map((g) => [g, g])));
    ["country", "role", "group"].forEach((id) => $(id).addEventListener("change", render));
    $("footer-note").textContent = "Data updated: " + D.generated_at.replace("T", " ") + " UTC";
    render();
  }

  function fill(select, pairs) {
    select.innerHTML = pairs.map(([v, t]) => `<option value="${v}">${t}</option>`).join("");
  }

  // Counts and number of postings for a country (or all) and a role (or all)
  function stats(country, role) {
    const codes = country === "all" ? Object.keys(D.countries) : [country];
    let n = 0;
    const counts = {};
    codes.forEach((c) => {
      let src, total;
      if (role === "all") {
        src = D.skills[c] || {};
        total = D.totals[c] || 0;
      } else {
        src = ((D.skills_by_role[c] || {})[role]) || {};
        total = ((D.role_counts[c] || {})[role]) || 0;
      }
      n += total;
      Object.entries(src).forEach(([s, v]) => { counts[s] = (counts[s] || 0) + v; });
    });
    return { n, counts };
  }

  function ranked(st, group, limit) {
    return Object.entries(st.counts)
      .filter(([s]) => group === "all" || D.skill_group[s] === group)
      .map(([s, v]) => [s, st.n ? (100 * v) / st.n : 0])
      .sort((a, b) => b[1] - a[1])
      .slice(0, limit);
  }

  function render() {
    const country = $("country").value, role = $("role").value, group = $("group").value;
    const st = stats(country, role);
    renderKpis(st);
    renderSkills(st, group);
    renderHeatmap(role, group);
    renderRoles(country);
    renderTrend();
    renderGap(st);
  }

  function renderKpis(st) {
    const items = [
      [st.n.toLocaleString(), "postings in this view"],
      [Object.keys(D.countries).length, "countries"],
      [Object.keys(D.skill_group).length, "skills found"],
    ];
    $("kpis").innerHTML = items
      .map(([n, l]) => `<div class="kpi"><div class="num">${n}</div><div class="label">${l}</div></div>`)
      .join("");
  }

  function drawChart(id, config) {
    if (typeof Chart === "undefined") return;
    if (charts[id]) charts[id].destroy();
    Chart.defaults.color = css("--muted");
    Chart.defaults.borderColor = css("--line");
    charts[id] = new Chart($(id), config);
  }

  function renderSkills(st, group) {
    const rows = ranked(st, group, 25);
    drawChart("skills-chart", {
      type: "bar",
      data: {
        labels: rows.map((r) => r[0]),
        datasets: [{ data: rows.map((r) => +r[1].toFixed(1)), backgroundColor: css("--accent"), borderRadius: 4 }],
      },
      options: {
        indexAxis: "y",
        maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: { callbacks: { label: (c) => c.parsed.x + "% of postings" } } },
        scales: { x: { ticks: { callback: (v) => v + "%" } }, y: { grid: { display: false } } },
      },
    });
  }

  function renderHeatmap(role, group) {
    const codes = Object.keys(D.countries);
    const per = {};
    codes.forEach((c) => { per[c] = stats(c, role); });
    const all = stats("all", role);
    const skills = ranked(all, group, 15).map((r) => r[0]);
    let max = 0;
    skills.forEach((s) => codes.forEach((c) => {
      const p = per[c].n ? (100 * (per[c].counts[s] || 0)) / per[c].n : 0;
      max = Math.max(max, p);
    }));
    let html = "<tr><th>Skill</th>" + codes.map((c) => `<th>${D.countries[c]}</th>`).join("") + "</tr>";
    skills.forEach((s) => {
      html += `<tr><td>${s}</td>`;
      codes.forEach((c) => {
        const p = per[c].n ? (100 * (per[c].counts[s] || 0)) / per[c].n : 0;
        const w = max ? Math.round((p / max) * 80) : 0;
        html += `<td class="cell" style="background:color-mix(in srgb, var(--accent) ${w}%, transparent)">${p.toFixed(0)}%</td>`;
      });
      html += "</tr>";
    });
    html += "<tr><td><em>Postings</em></td>" + codes.map((c) => `<td>${per[c].n.toLocaleString()}</td>`).join("") + "</tr>";
    $("heatmap").innerHTML = html;
  }

  function renderRoles(country) {
    const codes = country === "all" ? Object.keys(D.countries) : [country];
    const counts = {};
    codes.forEach((c) => Object.entries(D.role_counts[c] || {}).forEach(([r, v]) => { counts[r] = (counts[r] || 0) + v; }));
    const rows = Object.entries(counts).sort((a, b) => b[1] - a[1]);
    drawChart("roles-chart", {
      type: "bar",
      data: {
        labels: rows.map((r) => r[0]),
        datasets: [{ data: rows.map((r) => r[1]), backgroundColor: css("--accent"), borderRadius: 4 }],
      },
      options: {
        indexAxis: "y",
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { y: { grid: { display: false } } },
      },
    });
  }

  function renderTrend() {
    const t = D.trend;
    if (!t || t.months.length < 2) {
      if (charts["trend-chart"]) charts["trend-chart"].destroy();
      return;
    }
    const names = Object.keys(t.series);
    drawChart("trend-chart", {
      type: "line",
      data: {
        labels: t.months,
        datasets: names.map((s, i) => ({
          label: s,
          data: t.series[s],
          borderColor: LINE_COLORS[i % LINE_COLORS.length],
          backgroundColor: LINE_COLORS[i % LINE_COLORS.length],
          tension: 0.25,
          pointRadius: 2,
        })),
      },
      options: {
        maintainAspectRatio: false,
        plugins: { legend: { position: "bottom" } },
        scales: { y: { ticks: { callback: (v) => v + "%" } } },
      },
    });
  }

  function renderGap(st) {
    const everything = ranked(stats("all", "all"), "all", 30).map((r) => r[0]);
    $("chips").innerHTML = everything
      .map((s) => `<button class="chip ${owned.has(s) ? "on" : ""}" data-skill="${s}">${s}</button>`)
      .join("");
    $("chips").querySelectorAll(".chip").forEach((b) =>
      b.addEventListener("click", () => {
        const s = b.dataset.skill;
        owned.has(s) ? owned.delete(s) : owned.add(s);
        try { localStorage.setItem("owned-skills", JSON.stringify(Array.from(owned))); } catch (e) { /* ignore */ }
        renderGap(stats($("country").value, $("role").value));
      })
    );

    const top = ranked(st, "all", 20);
    const have = top.filter(([s]) => owned.has(s)).length;
    const missing = top.filter(([s]) => !owned.has(s)).slice(0, 10);
    let html = `<div class="gap-summary">You have <strong>${have} of the top ${top.length}</strong> skills in this view.</div>`;
    if (!missing.length) {
      html += "<p>No gap in the top skills for this view.</p>";
    } else {
      html += missing
        .map(([s, p]) => `<div class="gap-row"><span>${s}</span><div class="gap-bar"><span style="width:${p.toFixed(0)}%"></span></div><span class="pct">${p.toFixed(0)}%</span></div>`)
        .join("");
    }
    $("gap").innerHTML = html;
  }
})();
