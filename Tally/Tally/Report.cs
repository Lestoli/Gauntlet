using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using ECommons.DalamudServices;
using ClassJob = Lumina.Excel.Sheets.ClassJob;
using LuminaAction = Lumina.Excel.Sheets.Action;

namespace Tally;

/// <summary>
/// A pull's analysis page, in the spirit of xivanalysis: for every player, every GCD and oGCD they
/// pressed on a timeline, how many times each was used (and per minute), and what each did. Written
/// to a single HTML file and opened in the browser.
/// </summary>
public static class Report
{
    public static string Write(Pull pull, List<Pull> pulls)
    {
        var dir = Path.Combine(Svc.PluginInterface.GetPluginConfigDirectory(), "analysis");
        Directory.CreateDirectory(dir);
        var index = pulls.IndexOf(pull) + 1;
        var path = Path.Combine(dir, $"pull-{pull.Start:yyyyMMdd-HHmmss}.html");
        File.WriteAllText(path, Html(pull, index), Encoding.UTF8);
        return path;
    }

    private static string Html(Pull pull, int index)
    {
        var actions = Svc.Data.GetExcelSheet<LuminaAction>();
        var jobs = Svc.Data.GetExcelSheet<ClassJob>();
        var known = new Dictionary<uint, object>();
        object Describe(uint id)
        {
            var row = actions.GetRowOrDefault(id);
            var recast = row?.Recast100ms / 10.0 ?? 0;
            var gcd = row != null && (row.Value.CooldownGroup == 58 || row.Value.AdditionalCooldownGroup == 58);
            return new
            {
                name = row?.Name.ToString() is { Length: > 0 } n ? n : $"Action {id}",
                icon = row?.Icon ?? 0u,
                gcd,
                recast,
                charges = row?.MaxCharges ?? 0,
            };
        }

        var players = new List<object>();
        foreach(var c in pull.Combatants.Values.OrderBy(c => RoleOrder(c.JobId)).ThenByDescending(c => c.Damage))
        {
            foreach(var u in c.Uses) if(!known.ContainsKey(u.Action)) known[u.Action] = Describe(u.Action);
            var job = jobs.GetRowOrDefault(c.JobId);
            players.Add(new
            {
                name = c.Name,
                job = job?.Abbreviation.ToString() ?? "",
                jobId = c.JobId,
                damage = c.Damage,
                healing = c.Healing,
                dps = Math.Round(c.Damage / pull.Seconds),
                uptime = Math.Round(c.UptimePct, 1),
                gcds = c.Gcds,
                gcdSpeed = Math.Round(c.GcdEstimate, 2),
                clips = c.Clips,
                uses = c.Uses.Select(u => new object[] { Math.Round(u.At, 2), u.Action, u.Gcd ? 1 : 0, u.Cast ? 1 : 0 }).ToList(),
                skills = c.Skills.Values.Where(s => s.Damage > 0 || s.Healing > 0).OrderByDescending(s => s.Damage + s.Healing)
                    .Select(s => new { key = s.Key, name = s.Name, icon = s.Icon, damage = s.Damage, healing = s.Healing, hits = s.Hits, heals = s.Heals, crits = s.Crits, dh = s.DirectHits, tick = s.IsTick, pet = s.IsPet })
                    .ToList(),
            });
        }
        var data = JsonSerializer.Serialize(new
        {
            title = $"Pull {index} — {pull.ZoneName}",
            start = pull.Start.ToString("yyyy-MM-dd HH:mm:ss"),
            seconds = Math.Round(pull.Seconds, 1),
            actions = known.ToDictionary(k => k.Key.ToString(), k => k.Value),
            players,
        });
        return Page.Replace("/*DATA*/null", data);
    }

    private static int RoleOrder(uint job) => job switch
    {
        19 or 21 or 32 or 37 or 1 or 3 => 0,
        24 or 28 or 33 or 40 or 6 or 26 => 1,
        _ => 2,
    };

    private const string Page = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Tally analysis</title>
<style>
  :root { --bg:#14161b; --panel:#1c1f26; --line:#2b2f39; --text:#e6e8ee; --dim:#8a90a0; --gcd:#3d7bd9; --ogcd:#d9a03d; --cast:#5fb3a1; }
  * { box-sizing: border-box; }
  body { margin:0; font:14px/1.45 system-ui, "Segoe UI", sans-serif; background:var(--bg); color:var(--text); }
  header { padding:18px 24px 10px; border-bottom:1px solid var(--line); }
  h1 { margin:0; font-size:20px; font-weight:600; }
  .sub { color:var(--dim); font-size:13px; margin-top:2px; }
  .layout { display:grid; grid-template-columns:240px 1fr; min-height:calc(100vh - 70px); }
  nav { border-right:1px solid var(--line); padding:10px 0; }
  nav button { display:flex; width:100%; gap:8px; align-items:center; padding:8px 16px; background:none; border:0; color:var(--text); font:inherit; text-align:left; cursor:pointer; }
  nav button:hover { background:var(--panel); }
  nav button.on { background:var(--panel); box-shadow:inset 3px 0 0 var(--gcd); }
  nav .job { color:var(--dim); font-size:12px; width:34px; }
  nav .dps { margin-left:auto; color:var(--dim); font-variant-numeric:tabular-nums; font-size:12px; }
  main { padding:18px 24px; min-width:0; }
  .stats { display:flex; flex-wrap:wrap; gap:10px; margin-bottom:18px; }
  .stat { background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:8px 14px; }
  .stat b { display:block; font-size:18px; font-variant-numeric:tabular-nums; }
  .stat span { color:var(--dim); font-size:12px; }
  h2 { font-size:15px; margin:22px 0 8px; font-weight:600; }
  .timeline { position:relative; overflow-x:auto; background:var(--panel); border:1px solid var(--line); border-radius:8px; }
  .tl-inner { position:relative; height:140px; }
  .lane-label { position:sticky; left:0; z-index:2; width:56px; font-size:11px; color:var(--dim); background:var(--panel); padding-left:8px; }
  .lane { position:absolute; left:0; right:0; border-top:1px solid var(--line); }
  .tick { position:absolute; top:0; bottom:0; border-left:1px solid var(--line); color:var(--dim); font-size:10px; padding-left:3px; }
  .use { position:absolute; width:26px; height:26px; border-radius:5px; overflow:hidden; border:2px solid var(--gcd); background:#000; }
  .use.ogcd { width:22px; height:22px; border-color:var(--ogcd); }
  .use.cast { border-color:var(--cast); }
  .use img { width:100%; height:100%; display:block; }
  .use .fb { font-size:9px; padding:1px; color:#fff; line-height:1.05; }
  table { border-collapse:collapse; width:100%; background:var(--panel); border:1px solid var(--line); border-radius:8px; overflow:hidden; }
  th, td { padding:6px 10px; text-align:left; border-bottom:1px solid var(--line); font-variant-numeric:tabular-nums; }
  th { color:var(--dim); font-weight:500; font-size:12px; cursor:pointer; user-select:none; }
  td.num, th.num { text-align:right; }
  td .ico { width:22px; height:22px; vertical-align:middle; margin-right:8px; border-radius:4px; }
  .tag { font-size:11px; padding:1px 6px; border-radius:10px; }
  .tag.gcd { background:rgba(61,123,217,.2); color:#8db4f0; }
  .tag.ogcd { background:rgba(217,160,61,.2); color:#f0c98d; }
  .warn { color:#f08d8d; }
  .legend { color:var(--dim); font-size:12px; margin:6px 0; }
  .legend i { display:inline-block; width:10px; height:10px; border-radius:2px; margin:0 4px 0 12px; vertical-align:-1px; }
  input[type=range] { vertical-align:middle; }
</style>
</head>
<body>
<header><h1 id="title"></h1><div class="sub" id="sub"></div></header>
<div class="layout"><nav id="nav"></nav><main id="main"></main></div>
<script>
const D = /*DATA*/null;
const fmt = n => Math.round(n).toLocaleString();
const time = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
function iconUrl(icon) {
  const folder = String(Math.floor(icon / 1000) * 1000).padStart(6, '0'), id = String(icon).padStart(6, '0');
  return [`https://v2.xivapi.com/api/asset?path=ui/icon/${folder}/${id}_hr1.tex&format=png`, `https://xivapi.com/i/${folder}/${id}.png`];
}
function img(icon, name, cls) {
  // In the table the name is written beside the icon already; on the timeline it stands in for it.
  const stand = cls === 'ico' ? '<span class=&quot;ico&quot; style=&quot;display:inline-block&quot;></span>' : `<span class=&quot;fb&quot;>${name.replace(/['"]/g, '')}</span>`;
  if (!icon) return cls === 'ico' ? '<span class="ico" style="display:inline-block"></span>' : `<span class="fb">${name}</span>`;
  const [a, b] = iconUrl(icon);
  return `<img class="${cls || ''}" src="${a}" alt="" title="${name.replace(/"/g, '')}" onerror="if(this.dataset.f){this.outerHTML='${stand}'}else{this.dataset.f=1;this.src='${b}'}">`;
}
let scale = 14, current = 0;
document.getElementById('title').textContent = D.title;
document.getElementById('sub').textContent = `${D.start} · ${time(D.seconds)} · every GCD and oGCD each player pressed`;
const nav = document.getElementById('nav');
{
  const b = document.createElement('button');
  b.innerHTML = `<span class="job">ALL</span><span>Everyone</span><span class="dps">${fmt(D.players.reduce((a, p) => a + p.dps, 0))}</span>`;
  b.onclick = () => showAll();
  nav.appendChild(b);
}
D.players.forEach((p, i) => {
  const b = document.createElement('button');
  b.innerHTML = `<span class="job">${p.job}</span><span>${p.name}</span><span class="dps">${fmt(p.dps)}</span>`;
  b.onclick = () => show(i);
  nav.appendChild(b);
});
function show(i) {
  current = i;
  [...nav.children].forEach((b, j) => b.classList.toggle('on', i + 1 === j));
  const p = D.players[i], mins = Math.max(D.seconds / 60, 1 / 60);
  const counts = {};
  p.uses.forEach(([t, id, g]) => { (counts[id] ??= { id, gcd: !!g, n: 0, times: [] }).n++; counts[id].times.push(t); });
  const dmg = {}; p.skills.forEach(s => { if (!s.tick && !s.pet) dmg[s.key] = s; });
  const rows = Object.values(counts).sort((a, b) => (b.gcd - a.gcd) || (b.n - a.n));
  const gcdCount = p.uses.filter(u => u[2]).length, ogcdCount = p.uses.length - gcdCount;
  let html = `<div class="stats">
    <div class="stat"><b>${fmt(p.dps)}</b><span>DPS</span></div>
    <div class="stat"><b>${fmt(p.damage)}</b><span>damage</span></div>
    <div class="stat"><b>${gcdCount}</b><span>GCDs (${(gcdCount / mins).toFixed(1)}/min)</span></div>
    <div class="stat"><b>${ogcdCount}</b><span>oGCDs (${(ogcdCount / mins).toFixed(1)}/min)</span></div>
    <div class="stat"><b>${p.uptime}%</b><span>GCD uptime</span></div>
    <div class="stat"><b>${p.gcdSpeed || '–'}</b><span>est. GCD</span></div>
    <div class="stat"><b>${p.clips}</b><span>clips</span></div></div>`;
  html += `<h2>Timeline <span class="legend"><i style="background:var(--gcd)"></i>GCD<i style="background:var(--cast)"></i>cast GCD (at cast start)<i style="background:var(--ogcd)"></i>oGCD</span>
    <span class="legend" style="float:right">zoom <input type="range" min="5" max="40" value="${scale}" oninput="scale=+this.value;drawTimeline()"></span></h2>
    <div class="timeline" id="tl"></div>`;
  html += `<h2>Every action used</h2><table><thead><tr><th>Action</th><th>Type</th><th class="num">Uses</th><th class="num">Per min</th><th class="num">Shortest gap</th><th class="num">Recast</th><th class="num">Damage</th><th class="num">Per use</th></tr></thead><tbody>`;
  rows.forEach(r => {
    const a = D.actions[r.id] || { name: `Action ${r.id}`, icon: 0, recast: 0, charges: 0 };
    const t = r.times.slice().sort((x, y) => x - y);
    let gap = Infinity; for (let k = 1; k < t.length; k++) gap = Math.min(gap, t[k] - t[k - 1]);
    const tooFast = !r.gcd && a.recast > 2.5 && a.charges <= 1 && gap < a.recast - 1;
    const s = dmg[r.id];
    html += `<tr><td>${img(a.icon, a.name, 'ico')}${a.name}</td><td><span class="tag ${r.gcd ? 'gcd' : 'ogcd'}">${r.gcd ? 'GCD' : 'oGCD'}</span></td>
      <td class="num">${r.n}</td><td class="num">${(r.n / mins).toFixed(2)}</td>
      <td class="num ${tooFast ? 'warn' : ''}" title="${tooFast ? 'used again before its recast was up' : ''}">${isFinite(gap) ? gap.toFixed(1) + 's' : '–'}</td>
      <td class="num">${a.recast ? a.recast + 's' + (a.charges > 1 ? ` ×${a.charges}` : '') : '–'}</td>
      <td class="num">${s ? fmt(s.damage) : '–'}</td><td class="num">${s && r.n ? fmt(s.damage / r.n) : '–'}</td></tr>`;
  });
  html += `</tbody></table>`;
  const others = p.skills.filter(s => s.tick || s.pet);
  if (others.length) {
    html += `<h2>Damage over time and pets</h2><table><thead><tr><th>Source</th><th class="num">Ticks / hits</th><th class="num">Damage</th><th class="num">Healing</th></tr></thead><tbody>`;
    others.forEach(s => html += `<tr><td>${img(s.icon, s.name, 'ico')}${s.name}</td><td class="num">${s.hits || s.heals || 0}</td><td class="num">${fmt(s.damage)}</td><td class="num">${fmt(s.healing)}</td></tr>`);
    html += `</tbody></table>`;
  }
  document.getElementById('main').innerHTML = html;
  drawTimeline();
}
// Everyone's timelines stacked on one shared time axis: a GCD row and an oGCD row per player.
function showAll() {
  current = -1;
  [...nav.children].forEach((b, j) => b.classList.toggle('on', j === 0));
  document.getElementById('main').innerHTML = `<h2>Everyone <span class="legend"><i style="background:var(--gcd)"></i>GCD<i style="background:var(--cast)"></i>cast GCD (at cast start)<i style="background:var(--ogcd)"></i>oGCD</span>
    <span class="legend" style="float:right">zoom <input type="range" min="5" max="40" value="${scale}" oninput="scale=+this.value;drawAll()"></span></h2>
    <div class="timeline" id="tl"></div>`;
  drawAll();
}
function drawAll() {
  const tl = document.getElementById('tl'), rowH = 64, left = 150;
  const width = Math.ceil(D.seconds * scale) + left + 20, height = D.players.length * rowH + 22;
  let h = `<div class="tl-inner" style="width:${width}px;height:${height}px">`;
  for (let s = 0; s <= D.seconds; s += 10) h += `<div class="tick" style="left:${left + s * scale}px">${time(s)}</div>`;
  D.players.forEach((p, i) => {
    const top = 22 + i * rowH;
    h += `<div class="lane" style="top:${top}px"></div>`;
    h += `<div class="lane-label" style="position:absolute;top:${top + 4}px;width:${left - 8}px;z-index:3;cursor:pointer" onclick="show(${i})" title="Open ${p.name}">
      <b style="color:var(--text)">${p.job}</b> ${p.name}<br><span style="font-size:10px">${fmt(p.dps)} dps</span></div>`;
    let lastO = -9, row = 0;
    p.uses.forEach(([t, id, g, c]) => {
      const a = D.actions[id] || { name: `Action ${id}`, icon: 0 };
      let y = g ? top + 4 : top + 34;
      if (!g) { row = (t - lastO) * scale < 20 ? (row + 1) % 2 : 0; lastO = t; y += row * 12; }
      h += `<div class="use ${g ? '' : 'ogcd'} ${c ? 'cast' : ''}" style="left:${left + t * scale}px;top:${y}px;${g ? 'width:24px;height:24px' : 'width:18px;height:18px'}" title="${p.name} · ${time(t)} (${t.toFixed(1)}s) — ${a.name}">${img(a.icon, a.name)}</div>`;
    });
  });
  tl.innerHTML = h + '</div>';
}
function drawTimeline() {
  const p = D.players[current], tl = document.getElementById('tl');
  const width = Math.ceil(D.seconds * scale) + 80;
  let h = `<div class="tl-inner" style="width:${width}px">`;
  for (let s = 0; s <= D.seconds; s += 10) h += `<div class="tick" style="left:${60 + s * scale}px">${time(s)}</div>`;
  h += `<div class="lane" style="top:46px"></div><div class="lane" style="top:96px"></div>`;
  h += `<div class="lane-label" style="position:absolute;top:30px">GCD</div><div class="lane-label" style="position:absolute;top:80px">oGCD</div>`;
  let lastO = -9, row = 0;
  p.uses.forEach(([t, id, g, c]) => {
    const a = D.actions[id] || { name: `Action ${id}`, icon: 0 };
    const left = 60 + t * scale;
    let top = g ? 18 : 70;
    if (!g) { row = (t - lastO) * scale < 24 ? (row + 1) % 2 : 0; lastO = t; top += row * 24; }
    h += `<div class="use ${g ? '' : 'ogcd'} ${c ? 'cast' : ''}" style="left:${left}px;top:${top}px" title="${time(t)} (${t.toFixed(1)}s) — ${a.name}">${img(a.icon, a.name)}</div>`;
  });
  tl.innerHTML = h + '</div>';
}
if (D.players.length) showAll(); else document.getElementById('main').textContent = 'Nobody did anything this pull.';
</script>
</body>
</html>
""";
}
