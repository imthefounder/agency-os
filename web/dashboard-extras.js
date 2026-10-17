/* ------------------------------------------------------------------
   MegHA OS — dashboard extras (behaviour)
   Additive layer. Loaded by index.html; delete the script tag to remove.

   Adds three surfaces, none of which touch the existing UI:
     * Troubleshooting — the real answers to the real failures
     * Customize       — how to change the workplace by asking, safely
     * Change log      — a guided, local record of every change made
   Also pins the theme to light if anything tries to switch it.
   ------------------------------------------------------------------ */
(function () {
  "use strict";

  /* ---- 0. LIGHT THEME, ENFORCED ---------------------------------- */
  function pinLight() {
    var el = document.documentElement;
    if (el.getAttribute("data-theme") !== "light") el.setAttribute("data-theme", "light");
  }
  pinLight();
  document.addEventListener("DOMContentLoaded", function () {
    pinLight();
    try {
      new MutationObserver(pinLight).observe(document.documentElement, {
        attributes: true, attributeFilter: ["data-theme"]
      });
    } catch (e) { /* observer unsupported: CSS lock still applies */ }
  });

  /* ---- 1. CONTENT ------------------------------------------------- */
  // The address she is reading this on. The supervisor opens 8765 and steps up
  // to the next free port when that one is taken - so a hard-coded "8765" is
  // wrong on exactly the machines where she has gone looking for help. The page
  // in front of her came from the right address: use that one.
  function here() {
    try {
      var o = String(window.location.origin || "");
      if (o && o.indexOf("null") === -1) return o.replace(/^https?:\/\//, "");
    } catch (e) { /* no location: fall back to the default */ }
    return "127.0.0.1:8765";
  }

  var TROUBLESHOOT = [
    ["The dashboard will not open",
     "The address is <code>" + here() + "</code> - the one this page came from. If you have closed it and nothing answers there now, the server is not running: start it again with the launcher. It opens on <b>127.0.0.1:8765</b>, and when 8765 is already taken by another copy it steps up to the next free port instead of failing - which is why the address is not always 8765. Read it out of your browser's bar."],
    ["\u201cPython is not installed\u201d or nothing happens",
     "Install Python from python.org and tick <b>Add Python to PATH</b> during setup. On Windows use <code>python</code> where a guide says <code>python3</code>."],
    ["No model key — is it broken?",
     "No. With no key it runs in <b>demo mode</b> honestly: it says so rather than pretending. Add a key to the <code>.env</code> file and check it with <code>python megha.py providers</code>."],
    ["A run failed, or an agent did nothing",
     "Open the run in the journal and read the failing lane. Failures are recorded, not hidden. Re-running is safe \u2014 nothing is ever deleted."],
    ["It looks stuck",
     "Wait for the current run to finish rather than starting another. If it stays stuck, refresh the page; the journal keeps the record."],
    ["Something asked for approval and I missed it",
     "Approvals do not replay on their own. Open the request in the approvals list and action it there."],
    ["Is my data safe? Will it delete my work?",
     "Nothing is ever deleted. The system archives; it does not remove. Every run is written to the journal."],
    ["The whole thing misbehaves",
     "Run <code>python megha.py doctor</code>. It checks the roster, the keys, the folders and the journal and tells you exactly what is wrong."]
  ];

  var CUSTOMISE = [
    "You can change almost anything here by asking for it in plain English \u2014 you never edit code.",
    "Ask, and the workplace proposes the change, shows you what it will touch, waits for your yes, makes it, checks it, then writes it to the change log below."
  ];

  var ASK_EXAMPLES = [
    ["Change how it looks", "\u201cmake the buttons burgundy\u201d \u00b7 \u201cput the logo top-left\u201d"],
    ["Add a specialist", "\u201cadd an agent that tracks trademarks\u201d"],
    ["Teach it a playbook", "\u201cwhen I say morning brief, do X, then Y, then Z\u201d"],
    ["Improve the system itself", "\u201cenhance the dashboard\u201d \u00b7 \u201cmake the runs faster\u201d"]
  ];

  var SAFE_RULES = [
    "Nothing is deleted \u2014 changes are added and archived.",
    "You see the plan before it happens.",
    "Every change is written to the log below with its undo.",
    "One change at a time, so you always know what did it."
  ];

  /* ---- 2. CHANGE LOG (local, on this machine) -------------------- */
  var LOG_KEY = "megha.customisation.log.v1";

  function readLog() {
    try { var r = localStorage.getItem(LOG_KEY); return r ? JSON.parse(r) : []; }
    catch (e) { return []; }
  }
  function writeLog(rows) {
    try { localStorage.setItem(LOG_KEY, JSON.stringify(rows)); } catch (e) {}
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  /* ---- 3. BUILD THE UI -------------------------------------------- */
  function build() {
    if (document.getElementById("mx-launch")) return;   // already injected

    var launch = document.createElement("button");
    launch.id = "mx-launch";
    launch.type = "button";
    launch.innerHTML = '<span class="mx-q">?</span> Help &amp; Customize';

    var overlay = document.createElement("div");
    overlay.id = "mx-overlay";

    var modal = document.createElement("div");
    modal.id = "mx-modal";
    modal.setAttribute("role", "dialog");
    modal.setAttribute("aria-label", "Help and customization");
    modal.innerHTML =
      '<div id="mx-head"><h2>Help &amp; Customize</h2>' +
      '<button id="mx-close" type="button" aria-label="Close">\u2715</button></div>' +
      '<div id="mx-tabs">' +
        '<button type="button" data-pane="trouble" class="mx-on">Troubleshooting</button>' +
        '<button type="button" data-pane="cust">Customize</button>' +
        '<button type="button" data-pane="log">Change log</button>' +
      '</div>' +
      '<div id="mx-body"></div>';

    document.body.appendChild(launch);
    document.body.appendChild(overlay);
    document.body.appendChild(modal);

    var openedAt = 0;
    function close() { overlay.classList.remove("mx-open"); modal.classList.remove("mx-open"); }
    function open(pane) {
      openedAt = Date.now();
      render(pane || "trouble");
      overlay.classList.add("mx-open"); modal.classList.add("mx-open");
    }
    launch.addEventListener("click", function () { open("trouble"); });
    // A single click can land its mouseup on the backdrop that the same gesture
    // just revealed. Ignore backdrop clicks for a moment after opening.
    overlay.addEventListener("click", function () { if (Date.now() - openedAt > 300) close(); });
    document.getElementById("mx-close").addEventListener("click", close);
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") close(); });

    modal.querySelector("#mx-tabs").addEventListener("click", function (e) {
      var b = e.target.closest("button[data-pane]");
      if (!b) return;
      modal.querySelectorAll("#mx-tabs button").forEach(function (x) { x.classList.remove("mx-on"); });
      b.classList.add("mx-on");
      render(b.getAttribute("data-pane"));
    });

    function render(pane) {
      var body = document.getElementById("mx-body");
      if (pane === "trouble") {
        var h = '<div class="mx-tip"><b>Start here:</b> if anything looks wrong, run ' +
                '<code>python megha.py doctor</code> \u2014 it checks the whole system and tells you what broke.</div>';
        TROUBLESHOOT.forEach(function (row) {
          h += "<h3>" + esc(row[0]) + "</h3><p>" + row[1] + "</p>";
        });
        body.innerHTML = h;
      } else if (pane === "cust") {
        var c = "";
        CUSTOMISE.forEach(function (p) { c += "<p>" + esc(p) + "</p>"; });
        c += '<div class="mx-tip"><b>The whole idea:</b> say what you want in plain words. ' +
             'It proposes the change, shows the plan, waits for your yes, makes it, verifies it, and logs it below.</div>';
        c += "<h3>Things you can ask for</h3>";
        ASK_EXAMPLES.forEach(function (row) {
          c += "<p><b>" + esc(row[0]) + "</b><br><span style='color:var(--muted)'>" + esc(row[1]) + "</span></p>";
        });
        c += "<h3>Why you cannot break it</h3><ul>";
        SAFE_RULES.forEach(function (r) { c += "<li>" + esc(r) + "</li>"; });
        c += "</ul><h3>If a change is wrong</h3><p>Ask for the undo in the same plain language \u2014 " +
             "\u201cundo the last change\u201d. The undo is written next to the change in the log.</p>";
        body.innerHTML = c;
      } else {
        body.innerHTML =
          '<p>Write down each change you make. This log stays on this machine only.</p>' +
          '<div style="display:grid;gap:6px">' +
            '<input id="mx-what" placeholder="What did you change?" style="padding:9px;border:1px solid var(--line);border-radius:6px">' +
            '<input id="mx-why" placeholder="Why (optional)" style="padding:9px;border:1px solid var(--line);border-radius:6px">' +
            '<input id="mx-undo" placeholder="How to undo it" style="padding:9px;border:1px solid var(--line);border-radius:6px">' +
            '<div><button id="mx-add" type="button">Add to log</button> ' +
            '<button id="mx-export" type="button" class="ghost">Export</button></div>' +
          '</div><div id="mx-logbody"></div>';
        document.getElementById("mx-add").addEventListener("click", function () {
          var w = document.getElementById("mx-what");
          if (!w.value.trim()) { w.focus(); return; }
          var rows = readLog();
          rows.unshift({
            at: new Date().toISOString().slice(0, 16).replace("T", " "),
            what: w.value.trim(),
            why: document.getElementById("mx-why").value.trim(),
            undo: document.getElementById("mx-undo").value.trim()
          });
          writeLog(rows);
          w.value = document.getElementById("mx-why").value = document.getElementById("mx-undo").value = "";
          drawLog();
        });
        document.getElementById("mx-export").addEventListener("click", function () {
          var rows = readLog();
          var txt = rows.map(function (r) {
            return r.at + " \u2014 " + r.what + (r.why ? " (" + r.why + ")" : "") +
                   (r.undo ? "\n    undo: " + r.undo : "");
          }).join("\n");
          var blob = new Blob([txt || "(empty)"], { type: "text/plain" });
          var a = document.createElement("a");
          a.href = URL.createObjectURL(blob);
          a.download = "megha-change-log.txt";
          a.click();
        });
        drawLog();
      }
    }

    function drawLog() {
      var rows = readLog();
      var host = document.getElementById("mx-logbody");
      if (!host) return;
      if (!rows.length) { host.innerHTML = '<p class="mx-empty">No changes logged yet.</p>'; return; }
      var t = "<table><thead><tr><th>When</th><th>What changed</th><th>How to undo</th><th></th></tr></thead><tbody>";
      rows.forEach(function (r, i) {
        t += "<tr><td>" + esc(r.at) + "</td><td>" + esc(r.what) +
             (r.why ? "<br><span class='mx-empty'>" + esc(r.why) + "</span>" : "") +
             "</td><td>" + esc(r.undo || "\u2014") + "</td>" +
             "<td class='mx-row-actions'><button type='button' data-del='" + i + "' class='ghost'>remove</button></td></tr>";
      });
      t += "</tbody></table>";
      host.innerHTML = t;
      host.querySelectorAll("button[data-del]").forEach(function (b) {
        b.addEventListener("click", function () {
          var rows2 = readLog();
          rows2.splice(parseInt(b.getAttribute("data-del"), 10), 1);
          writeLog(rows2); drawLog();
        });
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", build);
  } else {
    build();
  }
})();

/* ==================================================================
   Part two: the strategic layer.
     * a briefing on the Command page - what needs you, at a glance
     * a Vault page - the workplace's own knowledge base
   Both read the same local APIs the rest of the dashboard uses, and
   neither writes anything to the server.
   ================================================================== */
(function () {
  "use strict";

  function j(path) {
    return fetch(path).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }
  function pj(path, body) {
    return fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body)
    }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function n(v) { return (v === null || v === undefined || v === "") ? "\u2013" : Number(v).toLocaleString(); }

  /* ---- the briefing -------------------------------------------------- */
  function brief(root) {
    if (!root || root.querySelector("#mx-brief")) return;
    var head = root.querySelector(".head");
    if (!head) return;
    var strip = document.createElement("div");
    strip.id = "mx-brief";
    strip.className = "mx-brief";
    strip.innerHTML = '<div class="mx-brief-load">Reading the workplace\u2026</div>';
    if (head.nextSibling) root.insertBefore(strip, head.nextSibling);
    else root.appendChild(strip);

    Promise.all([j("/api/insights"), j("/api/approvals"), j("/api/vault"), j("/api/agents")])
      .then(function (res) {
        // the user may have navigated away while these were in flight; the
        // strip is gone, so there is nothing to paint and nothing to report
        if (!document.getElementById("mx-brief")) return;
        var ins = res[0] || {}, ap = res[1] || {}, va = res[2] || {}, ag = res[3] || {};
        var pending = (ap.pending || []).length;
        var agents = Array.isArray(ag) ? ag : (ag.agents || []);
        var sectors = {};
        agents.forEach(function (a) { sectors[a.sector || "other"] = 1; });
        var runs = ins.runs || 0, by = ins.by_status || {}, clean = by.ok || 0;
        var pct = runs ? Math.round(100 * clean / runs) : null;

        var verdict;
        if (pending) {
          verdict = "<b>" + pending + " approval" + (pending === 1 ? "" : "s") +
            "</b> waiting on you. Nothing leaves this machine until you say so.";
        } else if (!runs) {
          verdict = "Nothing is waiting on you, and nothing has run yet. Give it a job above and it will pick the team.";
        } else {
          verdict = "Nothing is waiting on you. <b>" + n(runs) + "</b> run" +
            (runs === 1 ? "" : "s") + " recorded" + (pct !== null ? ", " + pct + "% clean" : "") + ".";
        }

        var cards = [
          ["Needs you", pending ? String(pending) : "clear", pending ? "in approvals" : "nothing waiting", pending ? "warn" : "ok"],
          ["Runs recorded", n(runs), runs ? clean + " clean" : "none yet", ""],
          ["On staff", n(agents.length), Object.keys(sectors).length + " sectors", ""],
          ["Vault pages", va.pages ? n(va.pages) : "\u2013",
            va.state
              ? ((va.broken || []).length
                  ? (va.broken || []).length + " broken link" + ((va.broken || []).length === 1 ? "" : "s")
                  : va.state) + " \u00b7 " + (va.orphan_rate || 0) + "% orphans"
              : "not set up",
            va.state === "healthy" ? "ok" : "warn"]
        ];
        strip.innerHTML =
          '<div class="mx-verdict">' + verdict + "</div>" +
          '<div class="mx-cards">' + cards.map(function (c) {
            return '<div class="mx-card ' + c[3] + '"><u>' + esc(c[0]) + "</u><b>" + esc(c[1]) +
                   "</b><s>" + esc(c[2]) + "</s></div>";
          }).join("") + "</div>";
      });
  }

  /* ---- the Vault page ------------------------------------------------ */
  function pageVault(root) {
    root.innerHTML =
      '<div class="head"><h1>Vault</h1><div class="sub">The workplace\u2019s own knowledge base \u2014 markdown pages joined by links. Read it here; its agents maintain it.</div></div>' +
      '<div class="grid-3" id="v-kpis"></div>' +
      '<div class="grid-2" style="margin-top:1.1rem">' +
        '<section class="panel"><header><h3>Needs attention</h3><span class="right faint" id="v-sub"></span></header><div class="body" id="v-todo"></div></section>' +
        '<section class="panel"><header><h3>Most linked</h3></header><div class="body" id="v-hubs"></div></section>' +
      "</div>" +
      '<section class="panel" style="margin-top:1.1rem"><header><h3>How it stays healthy</h3></header><div class="body" id="v-how"></div></section>';

    j("/api/vault").then(function (v) {
      // abandoned render: the page was left before the fetch came back
      if (!root.querySelector("#v-kpis")) return;
      if (!v || v.error) {
        root.querySelector("#v-kpis").innerHTML = "";
        root.querySelector("#v-todo").innerHTML = '<div class="empty">No vault on this machine yet.</div>';
        root.querySelector("#v-hubs").innerHTML = "";
        root.querySelector("#v-how").innerHTML = "";
        return;
      }
      var kpis = [
        ["Pages", n(v.pages), "in the vault"],
        ["Links", n(v.links), (v.avg_degree || 0) + " per page, average"],
        ["Orphan rate", (v.orphan_rate || 0) + "%", "pages nothing links to"],
        ["Words", n(v.words), "written down so far"],
        ["Broken links", n((v.broken || []).length), "pointing nowhere"],
        ["Stubs", n((v.stubs || []).length), "under 40 words"]
      ];
      root.querySelector("#v-kpis").innerHTML = kpis.map(function (k) {
        return '<div class="kpi"><u>' + esc(k[0]) + "</u><b>" + esc(k[1]) + "</b><s>" + esc(k[2]) + "</s></div>";
      }).join("");

      var c = root.querySelector("#c-vault");
      if (c) c.textContent = v.pages || "";
      root.querySelector("#v-sub").textContent = v.state ? (v.state + " \u00b7 " + (v.why || "")) : "";

      var todo = [];
      if ((v.broken || []).length) {
        todo.push(["Broken links", (v.broken || []).map(function (b) { return b[0] + " \u2192 [[" + b[1] + "]]"; })]);
      }
      if ((v.orphans || []).length) todo.push(["Orphans \u2014 nothing links to these", v.orphans]);
      if ((v.stubs || []).length) todo.push(["Stubs \u2014 started, never finished", v.stubs]);
      root.querySelector("#v-todo").innerHTML = todo.length ? todo.map(function (t) {
        return "<h3>" + esc(t[0]) + ' <span class="tag">' + t[1].length + "</span></h3><ul class='mx-list'>" +
          t[1].slice(0, 25).map(function (x) { return "<li class='mono'>" + esc(x) + "</li>"; }).join("") + "</ul>";
      }).join("") : '<div class="empty">Nothing needs attention. Every page is linked, and linked to.</div>';

      root.querySelector("#v-hubs").innerHTML = (v.most_linked || []).length
        ? "<table><tbody>" + v.most_linked.map(function (h) {
            return "<tr><td class='mono'>" + esc(h[0]) + "</td><td class='muted right'>" + h[1] + " in</td></tr>";
          }).join("") + "</tbody></table>"
        : '<div class="empty">No links yet.</div>';

      root.querySelector("#v-how").innerHTML =
        "<p>Five agents maintain it, and the split is the point: the ones that analyse it <b>cannot write to it</b>. " +
        "Only the ingestor (new pages) and the linker (links) may change anything, and the curator may only <i>propose</i> removals.</p>" +
        "<p class='muted'>The number to watch is the <b>orphan rate</b> \u2014 the share of pages nothing links to. A rising orphan rate means ingesting is running without linking, " +
        "which is how a knowledge base quietly stops being useful while still looking busy. The cure is a linking pass, not more notes.</p>" +
        "<p class='faint' style='font-size:12px'>From a terminal: <span class='mono'>python megha.py vault</span> prints this report; " +
        "<span class='mono'>--json</span> gives the raw numbers; <span class='mono'>--log \"\u2026\"</span> records a maintenance pass.</p>";
    });
  }

  /* ---- 6. MARKDOWN, RENDERED PROPERLY ----------------------------- */
  // The deliverable used to be shown as preformatted text: faithful, and
  // unreadable. Everything is escaped FIRST, so the only markup that can exist
  // in the output is the markup added below - a deliverable cannot inject
  // anything into the page.
  function mdToHtml(src) {
    var lines = esc(src).split(/\r?\n/);
    var out = [], list = null, para = [];
    function flush() { if (para.length) { out.push("<p>" + para.join(" ") + "</p>"); para = []; } }
    function shut() { if (list) { out.push("</" + list + ">"); list = null; } }
    function inline(s) {
      return s
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
        .replace(/(^|[\s(])\*([^*\n]+)\*/g, "$1<em>$2</em>")
        .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
    }
    for (var i = 0; i < lines.length; i++) {
      var t = lines[i].trim();
      if (!t) { flush(); shut(); continue; }
      var h = t.match(/^(#{1,4})\s+(.*)$/);
      if (h) {
        flush(); shut();
        var lv = h[1].length + 1;
        out.push("<h" + lv + ">" + inline(h[2]) + "</h" + lv + ">");
        continue;
      }
      if (/^(-{3,}|\*{3,}|_{3,})$/.test(t)) { flush(); shut(); out.push("<hr>"); continue; }
      if (/^&gt;\s?/.test(t)) {
        flush(); shut();
        out.push("<blockquote>" + inline(t.replace(/^&gt;\s?/, "")) + "</blockquote>");
        continue;
      }
      if (/^[-*+]\s+/.test(t)) {
        flush();
        if (list !== "ul") { shut(); out.push("<ul>"); list = "ul"; }
        out.push("<li>" + inline(t.replace(/^[-*+]\s+/, "")) + "</li>");
        continue;
      }
      if (/^\d+[.)]\s+/.test(t)) {
        flush();
        if (list !== "ol") { shut(); out.push("<ol>"); list = "ol"; }
        out.push("<li>" + inline(t.replace(/^\d+[.)]\s+/, "")) + "</li>");
        continue;
      }
      para.push(inline(t));
    }
    flush(); shut();
    return out.join("\n");
  }

  /* ---- 7. THE DELIVERABLE, MADE READABLE --------------------------- */
  function renderDeliverable() {
    // Two places show a deliverable and they share no id: the live job panel
    // uses #deliv, the Runs page renders div.deliverable with no id at all.
    var nodes = document.querySelectorAll(".deliverable");
    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i];
      if (el.getAttribute("data-mx") === "1") continue;
      var pre = el.querySelector("pre");
      var raw = pre ? pre.textContent : el.textContent;
      if (!raw || !raw.replace(/\s/g, "")) continue;
      el.setAttribute("data-mx", "1");
      el.className = "deliverable mx-prose";
      el.innerHTML = mdToHtml(raw);
    }
  }

  /* ---- 8. PAGES: click a page, change it, save it ------------------ */
  // Nothing in the workplace was clickable before this: you could read it and
  // not touch it. These are her notes, docs and vault pages, opened in place.
  function pagePages(root) {
    root.innerHTML =
      '<div class="head"><h1>Pages</h1><div class="sub">Every page in your workplace you can open and change \u2014 notes, docs, the vault. Saving keeps the previous version.</div></div>' +
      '<div class="grid-2 mx-pages">' +
        '<section class="panel"><header><h3>Open a page</h3><span class="right faint" id="pg-sub"></span></header>' +
          '<div class="body"><input id="pg-q" class="mx-input" placeholder="Search by name or folder\u2026" autocomplete="off"><div id="pg-list" class="mx-files"></div></div>' +
        '</section>' +
        '<section class="panel" id="pg-panel"><header><h3 id="pg-title">Nothing open yet</h3>' +
          '<span class="right"><span class="faint" id="pg-meta"></span> ' +
          '<button id="pg-full" class="mx-icon" title="Full screen (Esc to close)">\u26f6</button></span></header>' +
          '<div class="body" id="pg-body"><div class="empty">Pick a page on the left. You can read it, edit it, and save it \u2014 the old version is kept.</div></div>' +
        '</section>' +
      "</div>";

    var all = [];
    function draw(q) {
      var host = root.querySelector("#pg-list");
      if (!host) return;
      var needle = (q || "").toLowerCase();
      var rows = all.filter(function (f) {
        return !needle || f.path.toLowerCase().indexOf(needle) >= 0;
      });
      if (!rows.length) { host.innerHTML = '<div class="empty">Nothing matches that.</div>'; return; }
      var byFolder = {};
      rows.forEach(function (f) { (byFolder[f.folder] = byFolder[f.folder] || []).push(f); });
      host.innerHTML = Object.keys(byFolder).map(function (folder) {
        return '<h4 class="mx-fold">' + esc(folder) + "</h4>" + byFolder[folder].map(function (f) {
          var when = "";
          try { when = new Date(f.edited * 1000).toLocaleDateString(); } catch (e) { when = ""; }
          return '<div class="mx-filerow"><button class="mx-file" data-path="' + esc(f.path) + '">' +
                   '<u>' + esc(f.name) + "</u><s>" + esc(f.words) + " words \u00b7 " + esc(when) + "</s></button>" +
                   '<button class="mx-arc" data-path="' + esc(f.path) + '" data-name="' + esc(f.name) +
                     '" title="Archive \u2014 leaves this list and the workspace that ships, moves to archive/pages, never deleted">\u2338</button></div>';
        }).join("");
      }).join("");
      Array.prototype.forEach.call(host.querySelectorAll(".mx-file"), function (b) {
        b.onclick = function () { open(b.getAttribute("data-path"), b); };
      });
      Array.prototype.forEach.call(host.querySelectorAll(".mx-arc"), function (b) {
        b.onclick = function (ev) {
          ev.stopPropagation(); ev.preventDefault();
          var path = b.getAttribute("data-path"), name = b.getAttribute("data-name");
          if (!window.confirm("Archive \u201c" + name + "\u201d?\n\n" +
                "It leaves this list and the workspace that ships, and moves to " +
                "archive/pages. Nothing is deleted \u2014 it stays on disk and can still be opened.")) return;
          b.disabled = true;
          pj("/api/archive", { kind: "page", path: path }).then(function (r) {
            if (!r || r.error) {
              b.disabled = false;
              toast(r && r.error ? r.error : "Could not archive that");
              return;
            }
            all = all.filter(function (f) { return f.path !== path; });
            var q = root.querySelector("#pg-q");
            draw(q ? q.value : "");
            root.querySelector("#pg-sub").textContent = all.length + " pages";
            toast("Archived \u00b7 " + (r.moved_to || "archive/pages"));
          }).catch(function () { b.disabled = false; toast("Could not archive that"); });
        };
      });
    }

    function open(path, btn) {
      var host = root.querySelector("#pg-list");
      Array.prototype.forEach.call(host ? host.querySelectorAll(".mx-file") : [], function (x) {
        x.classList.toggle("on", x === btn);
      });
      root.querySelector("#pg-title").textContent = path.split("/").pop();
      root.querySelector("#pg-body").innerHTML = '<div class="empty">Opening\u2026</div>';
      j("/api/file?path=" + encodeURIComponent(path)).then(function (d) {
        if (!root.querySelector("#pg-body")) return;              // page was left
        if (!d || d.error) {
          root.querySelector("#pg-body").innerHTML = '<div class="empty">Could not open that page.</div>';
          return;
        }
        root.querySelector("#pg-meta").textContent = d.lines + " lines";
        root.querySelector("#pg-body").innerHTML =
          '<textarea id="pg-text" class="mx-editor" spellcheck="false"></textarea>' +
          '<div class="row" style="margin-top:.6rem"><span class="faint" id="pg-note"></span><span class="right"></span>' +
          '<button id="pg-save" class="primary">Save</button></div>' +
          '<p class="faint mx-hint">Saving keeps the version you replace in <span class="mono">archive/edits/</span>. Nothing is overwritten, and nothing is ever deleted.</p>';
        var ta = root.querySelector("#pg-text");
        ta.value = d.text;
        var note = root.querySelector("#pg-note");
        function words() { note.textContent = (ta.value.trim() ? ta.value.trim().split(/\s+/).length : 0) + " words"; }
        words();
        ta.oninput = words;
        var panel = root.querySelector("#pg-panel");
        var fullBtn = root.querySelector("#pg-full");
        if (fullBtn && panel) {
          fullBtn.onclick = function () {
            var on = panel.classList.toggle("full");
            fullBtn.textContent = on ? "\u2715" : "\u26f6";
            ta.focus();
          };
          document.onkeydown = function (e) {
            if (e.key === "Escape" && panel.classList.contains("full")) {
              panel.classList.remove("full");
              fullBtn.textContent = "\u26f6";
            }
          };
        }
        root.querySelector("#pg-save").onclick = function () {
          var btnSave = root.querySelector("#pg-save");
          btnSave.disabled = true;
          pj("/api/file", {path: d.path, text: ta.value}).then(function (r) {
            btnSave.disabled = false;
            if (!r || r.error) { toast("Could not save"); return; }
            if (r.unchanged) { toast("No changes to save"); return; }
            toast(r.archived ? "Saved \u00b7 previous version kept" : "Saved");
            if (r.archived) root.querySelector("#pg-meta").textContent = d.lines + " lines \u00b7 kept a copy";
          });
        };
      });
    }

    j("/api/files").then(function (d) {
      var host = root.querySelector("#pg-list");
      if (!host) return;
      all = (d && d.files) || [];
      if (!all.length) { host.innerHTML = '<div class="empty">No pages yet. Run a job and a deliverable lands here.</div>'; return; }
      root.querySelector("#pg-sub").textContent = all.length + " pages";
      draw("");
      var q = root.querySelector("#pg-q");
      if (q) q.oninput = function () { draw(q.value); };
    });
  }

  /* ---- 9. SETTINGS EXTRAS: the tools she uses, and her own schedule - */
  function servicesPanel() {
    return '<section class="panel mx-wide" id="mx-services"><header><h3>Services</h3>' +
           '<span class="right faint" id="sv-sub"></span></header><div class="body">' +
           '<p class="sub mx-pad">Paste a key for any tool you want the workplace to reach. Each key is written to <span class="mono">.env</span> on this machine and never to the repository, and it is only ever read back masked \u2014 the value itself never comes back to the page. Type <span class="mono">-</span> to clear one.</p>' +
           '<input id="sv-q" class="mx-input" placeholder="Search services\u2026" autocomplete="off">' +
           '<div id="sv-list"></div></div></section>';
  }

  function drawServices(root) {
    var host = root.querySelector("#sv-list");
    if (!host || !window.__mxCatalog) return;
    var needle = ((root.querySelector("#sv-q") || {}).value || "").toLowerCase();
    var cat = window.__mxCatalog, shown = 0, html = "";
    Object.keys(cat).forEach(function (group) {
      var rows = cat[group].filter(function (s) {
        return !needle || (s.name + " " + s.what + " " + s.why).toLowerCase().indexOf(needle) >= 0;
      });
      if (!rows.length) return;
      shown += rows.length;
      html += '<h4 class="mx-fold">' + esc(group) + ' <span class="tag">' + rows.length + "</span></h4>" +
        '<div class="mx-sv-grid">' + rows.map(function (s) {
          var k = (window.__mxKeys || {})[s.env] || {};
          return '<div class="mx-sv' + (k.set ? " on" : "") + '" data-service="' + esc(s.name) + '">' +
            "<b>" + esc(s.name) + "</b>" +
            '<span class="mx-status">' + (k.set ? "\u25cf " + esc(k.masked) : "no key yet") + "</span>" +
            '<span class="mx-keyline">' +
              '<input class="mx-key" type="password" autocomplete="off" spellcheck="false" placeholder="' +
                (k.set ? "paste a new key to replace" : "paste API key") + '">' +
              '<button class="mx-save primary sm" data-service="' + esc(s.name) + '">Save</button>' +
            "</span></div>";
        }).join("") + "</div>";
    });
    host.innerHTML = shown ? html : '<div class="empty">No service matches that.</div>';
    var sub = root.querySelector("#sv-sub");
    if (sub) sub.textContent = shown + " of " + Object.keys(cat).reduce(function (a, k) { return a + cat[k].length; }, 0);
  }

  function jobsPanel() {
    return '<section class="panel mx-wide" id="mx-jobs"><header><h3>Your schedule</h3>' +
           '<span class="right faint" id="jb-sub"></span></header><div class="body">' +
           '<p class="sub mx-pad">A standing job runs on its own, on the interval you set, and files the result in the journal like any other run. Nothing is sent anywhere without your approval.</p>' +
           '<div class="mx-form">' +
             '<input id="jb-name" placeholder="Name it (Monday brief)">' +
             '<input id="jb-every" type="number" min="1" max="720" value="168" style="width:86px" title="hours between runs">' +
             '<span class="faint" style="font-size:12px">hours</span>' +
             '<input id="jb-agent" placeholder="@agent (optional)" style="width:150px">' +
             '<input id="jb-goal" placeholder="What it should do each time\u2026" class="mx-grow">' +
             '<button id="jb-add" class="primary">Add</button>' +
           "</div>" +
           '<div id="jb-list"></div></div></section>';
  }

  function drawJobs(root) {
    var host = root.querySelector("#jb-list");
    if (!host) return;
    j("/api/jobs").then(function (d) {
      if (!root.querySelector("#jb-list")) return;
      var jobs = (d && d.jobs) || (Array.isArray(d) ? d : []);
      var sub = root.querySelector("#jb-sub");
      if (sub) sub.textContent = jobs.length ? jobs.length + " standing" : "none yet";
      host.innerHTML = jobs.length ? '<div class="mx-jobs">' + jobs.map(function (jo) {
        var every = Number(jo.every_hours || 0);
        return '<div class="mx-job"><b>' + esc(jo.name) + "</b>" +
               '<s>' + esc(every ? ("every " + every + "h") : "manual") + (jo.agent ? " \u00b7 @" + esc(jo.agent) : "") + "</s>" +
               "<em>" + esc(jo.goal || "") + "</em>" +
               '<button class="mx-run" data-name="' + esc(jo.name) + '">Run now</button></div>';
      }).join("") + "</div>" : '<div class="empty">No standing jobs yet. The example above is a good first one.</div>';
      Array.prototype.forEach.call(host.querySelectorAll(".mx-run"), function (b) {
        b.onclick = function () {
          b.disabled = true;
          pj("/api/job_run", {name: b.getAttribute("data-name")}).then(function (r) {
            b.disabled = false;
            toast(r && r.job ? "Running " + r.job : "Could not start that");
          });
        };
      });
    });
  }


  /* ---- 9b. QUICKBOOKS: four credentials and a real connection test ---- */
  function quickbooksPanel() {
    var rows = [
      ["QB_CLIENT_ID", "Client ID", "from the Intuit developer app"],
      ["QB_CLIENT_SECRET", "Client Secret", "from the same app"],
      ["QB_REALM_ID", "Realm ID (Company ID)", "the company, not the app"],
      ["QB_REFRESH_TOKEN", "Refresh Token", "the grant that says this app may act for it"]
    ].map(function (row) {
      return '<label class="mx-qb-row"><span>' + row[1] + '</span>' +
        '<input id="qb-' + row[0] + '" class="mx-key" type="password" autocomplete="off" ' +
        'spellcheck="false" placeholder="' + row[2] + '"></label>';
    }).join("");
    return '<section class="panel mx-wide" id="mx-qb"><header><h3>QuickBooks</h3>' +
      '<span class="right faint" id="qb-state">checking\u2026</span></header><div class="body">' +
      '<p class="sub mx-pad">Reading invoices, expenses and receipts needs four values from the ' +
      'Intuit app, not one key: the client pair, the company (realm) id, and a refresh token. ' +
      'They are written to <span class="mono">.env</span> on this machine and never to the ' +
      'repository, and they are only ever read back masked. Tax and filing work is prepared for ' +
      'approval \u2014 nothing is posted to QuickBooks without it.</p>' +
      rows +
      '<div class="mx-qb-actions"><button class="mx-save primary sm" id="qb-save">Save</button>' +
      '<button class="mx-save sm" id="qb-test">Test connection</button>' +
      '<span class="faint" id="qb-note"></span></div></div></section>';
  }

  function wireQuickbooks(root) {
    var box = root.querySelector("#mx-qb");
    if (!box) return;
    var ids = ["QB_CLIENT_ID", "QB_CLIENT_SECRET", "QB_REALM_ID", "QB_REFRESH_TOKEN"];
    function paint(state) {
      var st = box.querySelector("#qb-state"), note = box.querySelector("#qb-note");
      if (!state) { st.textContent = "unavailable"; return; }
      var set = ids.filter(function (id) {
        return (state.fields && state.fields[id] && state.fields[id].set);
      }).length;
      st.textContent = state.ready ? "4 of 4 set" : set + " of 4 set";
      st.className = "right " + (state.ready ? "on" : "faint");
      ids.forEach(function (id) {
        var el = box.querySelector("#qb-" + id), f = (state.fields || {})[id];
        if (el && f && f.set) el.placeholder = f.masked || "set";
      });
      if (state.ready && !(note.textContent || "").trim()) {
        note.textContent = "Ready. Use Test connection to have Intuit confirm it.";
      }
    }
    j("/api/quickbooks").then(paint);
    box.querySelector("#qb-save").onclick = function () {
      var fields = {};
      ids.forEach(function (id) {
        var el = box.querySelector("#qb-" + id);
        if (el && (el.value || "").trim()) fields[id] = el.value.trim();
      });
      if (!Object.keys(fields).length) {
        box.querySelector("#qb-note").textContent = "Nothing to save yet.";
        return;
      }
      pj("/api/quickbooks", { fields: fields }).then(function (r) {
        box.querySelector("#qb-note").textContent = r && r.ok
          ? "Saved to .env: " + (r.written || []).join(", ") : "Refused: " + JSON.stringify(r);
        ids.forEach(function (id) {
          var el = box.querySelector("#qb-" + id); if (el) el.value = "";
        });
        if (r && r.state) paint(r.state);
      });
    };
    box.querySelector("#qb-test").onclick = function () {
      var note = box.querySelector("#qb-note");
      note.textContent = "Asking Intuit\u2026";
      pj("/api/quickbooks/test", {}).then(function (r) {
        note.textContent = r && r.ok
          ? "Intuit issued an access token for realm " + (r.realm || "?") + "."
          : "Not connected: " + ((r && (r.reason || r.detail)) || "unknown");
      });
    };
  }

  function settingsExtras(root) {
    if (root.querySelector("#mx-services")) return;
    root.insertAdjacentHTML("beforeend", quickbooksPanel());
    try { wireQuickbooks(root); } catch (e) { /* a broken card must not take Settings down */ }
    var html = servicesPanel();
    root.insertAdjacentHTML("beforeend", html);
    j("/api/services").then(function (d) {
      window.__mxCatalog = (d && d.catalog) || {};
      window.__mxKeys = (d && d.keys) || {};
      drawServices(root);
      wireServiceKeys(root);
    });
    var q = root.querySelector("#sv-q");
    if (q) q.oninput = function () { drawServices(root); wireServiceKeys(root); };
  }

  // The schedule lives on the command page, where a job is actually started,
  // rather than two screens away in Settings.
  function scheduleExtras(root) {
    if (root.querySelector("#mx-jobs")) return;
    root.insertAdjacentHTML("beforeend", jobsPanel());
    drawJobs(root);
    wireJobAdd(root);
  }

  function wireJobAdd(root) {
    var add = root.querySelector("#jb-add");
    if (!add) return;
    add.onclick = function () {
      var name = (root.querySelector("#jb-name").value || "").trim();
      var goal = (root.querySelector("#jb-goal").value || "").trim();
      if (!name || !goal) { toast("A name and what it should do first"); return; }
      add.disabled = true;
      pj("/api/job", {
        name: name, goal: goal,
        agent: (root.querySelector("#jb-agent").value || "").replace(/^@/, "").trim() || null,
        every_hours: Number(root.querySelector("#jb-every").value || 168)
      }).then(function (r) {
        add.disabled = false;
        if (!r || r.error) { toast("Could not add that"); return; }
        root.querySelector("#jb-name").value = "";
        root.querySelector("#jb-goal").value = "";
        toast("Added \u00b7 it will run on its own");
        drawJobs(root);
      });
    };
  }

  // A key is written straight to .env and only ever comes back masked. The
  // value is never echoed into the page, a toast, or the journal.
  function wireServiceKeys(root) {
    Array.prototype.forEach.call(root.querySelectorAll(".mx-save"), function (b) {
      var field = b.closest(".mx-sv").querySelector(".mx-key");
      if (field) field.oninput = function () { b.classList.toggle("armed", !!field.value.trim()); };
      b.onclick = function () {
        var card = b.closest(".mx-sv");
        var input = card.querySelector(".mx-key");
        var value = (input.value || "").trim();
        if (!value) { toast("Paste a key first"); return; }
        b.disabled = true;
        pj("/api/service_key", {service: b.getAttribute("data-service"), key: value}).then(function (r) {
          b.disabled = false;
          if (!r || !r.ok) { toast("Could not save that key"); return; }
          input.value = "";
          var st = card.querySelector(".mx-status");
          if (st) st.textContent = "\u25cf " + (r.masked || "saved");
          card.classList.add("on");
          toast("Saved for " + r.service);
        });
      };
    });
  }

  function install() {
    if (typeof pages === "undefined" || typeof go === "undefined") return;
    // Assigned in the same shape as every other page in index.html — the
    // dashboard's wiring test asserts `pages.<tab> = function` for each rail
    // button, and this page simply lives in the second script file.
    pages.vault = function (root) { pageVault(root); };
    pages.pages = function (root) { pagePages(root); };

    // Settings already exists and works. These two sections are appended to the
    // bottom of it rather than replacing anything: the tools she uses daily, and
    // her own standing jobs.
    var setBase = pages.settings;
    if (setBase && !setBase.__mxExtra) {
      var setWrapped = function (root) {
        setBase(root);
        try { settingsExtras(root); } catch (e) { /* a broken section must not take Settings down */ }
      };
      setWrapped.__mxExtra = true;
      pages.settings = setWrapped;
    }

    // The schedule moved onto the command page: a standing job is set up where
    // you already decide what to run, not two screens away in Settings.
    var cmdBase = pages.command;
    if (cmdBase && !cmdBase.__mxSchedule) {
      var cmdWrapped = function (root) {
        cmdBase(root);
        try { scheduleExtras(root); } catch (e) { /* never take the command page down */ }
      };
      cmdWrapped.__mxSchedule = true;
      pages.command = cmdWrapped;
    }

    // The deliverable is written in markdown and was displayed as preformatted
    // text. Repaint it the moment the app paints it, and again on a slow timer
    // in case a paint path is ever added that this does not wrap.
    if (typeof window.paintActiveJob === "function" && !window.paintActiveJob.__mxPretty) {
      var paintBase = window.paintActiveJob;
      var paintWrapped = function (job) { paintBase(job); renderDeliverable(); };
      paintWrapped.__mxPretty = true;
      window.paintActiveJob = paintWrapped;
    }
    setInterval(renderDeliverable, 1200);

    // the rail carries a count only when something actually needs you
    j("/api/vault").then(function (v) {
      if (!v || v.error) return;
      var needs = (v.broken || []).length + (v.orphans || []).length;
      var el = document.getElementById("c-vault");
      if (el && needs) el.textContent = needs;
    });
    var base = pages.command;
    if (base && !base.__mxWrapped) {
      var wrapped = function (root) { base(root); brief(root); };
      wrapped.__mxWrapped = true;
      pages.command = wrapped;
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () { setTimeout(install, 0); });
  } else {
    setTimeout(install, 0);
  }
})();
