/* ------------------------------------------------------------------
   MegHA OS — the welcome wizard (behaviour)

   The interview used to be terminal-only (`megha.py init`), which meant the
   one person this workplace was built for never saw it: the folder ships with
   profile files already written, so the launcher treats setup as done and she
   lands in a dashboard that silently claims to know her.

   This puts the same eight questions, the model keys and the first steps on
   screen. Additive: it registers one page (`welcome`) and changes nothing else.
   Loaded by index.html; delete the script tag to remove.
   ------------------------------------------------------------------ */
(function () {
  "use strict";

  var P = (typeof pages !== "undefined") ? pages : null;
  if (!P) return;                        // the dashboard did not load: nothing to add

  /* ---- helpers ---------------------------------------------------- */
  function q(sel, root) { return (root || document).querySelector(sel); }
  function qa(sel, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(sel));
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function api(path, opts) {
    if (typeof window.api === "function") return window.api(path, opts);
    return fetch(path, opts).then(function (r) {
      return r.json().then(function (j) {
        if (!r.ok) throw new Error((j && j.error) || ("HTTP " + r.status));
        return j;
      });
    });
  }
  function say(msg, kind) {
    if (typeof window.toast === "function") { window.toast(msg); return; }
    var el = q("#wz-note");
    if (el) { el.textContent = msg; el.className = "muted " + (kind || ""); }
  }
  function goPage(name) {
    if (typeof window.go === "function") { window.go(name); return; }
    location.hash = "#/" + name;
  }

  /* ---- the page --------------------------------------------------- */
  // Registered under the dashboard's own name and shape (`pages.<tab> = function`)
  // rather than an alias: the wiring test looks for exactly this, and a rail
  // button with a renderer nobody can find is the dead control it exists to catch.
  pages.welcome = function (root) {
    var STEP_NAMES = ["Welcome", "About you", "One key", "Done"];
    var step = 0, data = null, answers = {}, keys = {}, skipped = [];
    var saved = { written: [], unchanged: [], facts_added: 0, keysSet: [] };

    root.innerHTML = [
      '<div class="head"><h1>Welcome</h1>',
      '  <div class="sub" id="wz-sub">Two minutes, and only the first time.</div></div>',
      '  <div class="row" id="wz-steps" style="margin:.25rem 0 .75rem"></div>',
      '  <section class="panel"><div class="body" id="wz-body">Loading…</div></section>',
      '  <div class="row" style="margin-top:.75rem">',
      '    <button class="ghost" id="wz-back">Back</button>',
      '    <button class="primary" id="wz-next">Next</button>',
      '    <button class="ghost" id="wz-skip" style="margin-left:auto">Skip the rest for now</button>',
      '  </div>',
      '  <p class="muted" id="wz-note" style="font-size:12px;margin-top:.5rem"></p>'
    ].join("\n");

    function paintSteps() {
      q("#wz-steps", root).innerHTML = STEP_NAMES.map(function (name, i) {
        var cls = i === step ? "pill ok" : "pill";
        return '<span class="' + cls + '">' + (i + 1) + ". " + esc(name) + "</span>";
      }).join(" ");
      q("#wz-back", root).disabled = step === 0;
      q("#wz-next", root).textContent = step === 3 ? "Finish" : "Next";
      q("#wz-skip", root).style.display = step === 3 ? "none" : "";
    }

    /* step 0 ------------------------------------------------------- */
    function stepWelcome() {
      var roster = (data.roster_count || data.roster || 0);
      var reach = data.profile_dir || "this folder";
      return [
        '<h2 style="margin:.2rem 0 .5rem">This is a workplace, not an app you visit.</h2>',
        "<p>It runs on this computer. Nothing is uploaded anywhere, there is no account ",
        "and there is no telemetry. The only thing that ever leaves this machine is the ",
        "request you send to the one model you connect in step 3.</p>",
        "<p>Your team is already in the folder: <b>", esc(String(roster)), " agents</b> ",
        "with playbooks for diligence notes, portfolio updates, intros, writing and the ",
        "week's admin. They work from <span class='mono'>", esc(reach), "</span> — the ",
        "files you are about to look at.</p>",
        '<div class="panel" style="margin-top:.75rem"><header><h3>What the next two steps do</h3></header>',
        '<div class="body"><ol style="margin:0;padding-left:1.1rem">',
        "<li><b>About you.</b> The folder arrived with answers already written in it, because ",
        "it was built around you. Keep what is right, replace what is not.</li>",
        "<li><b>One key.</b> So the team can actually think. Without one, everything still ",
        "runs in a clearly-labelled demo mode.</li>",
        "</ol></div></div>",
        '<p class="muted" style="font-size:12px;margin-top:.6rem">This page stays in the rail ',
        'on the left. Nothing here is a one-way door: every answer is a file you can open and ',
        "edit by hand, and this wizard will not overwrite anything you have written.</p>"
      ].join("");
    }

    /* step 1 ------------------------------------------------------- */
    function stepAbout() {
      var rows = (data.questions || []).map(function (item) {
        var hint = item.edited
          ? "your own version, saved in " + esc(item.source)
          : (item.source ? "from " + esc(item.source) : "not answered yet");
        return [
          '<div style="margin-bottom:1rem">',
          '<label for="wz-a-' + esc(item.key) + '"><b>' + esc(item.question) + "</b></label>",
          '<div class="faint" style="font-size:12px;margin:.15rem 0 .35rem">' + hint + "</div>",
          '<textarea id="wz-a-' + esc(item.key) + '" data-key="' + esc(item.key) + '" ',
          'style="min-height:70px;width:100%">' + esc(answers[item.key] || "") + "</textarea>",
          "</div>"
        ].join("");
      }).join("");
      return [
        '<h2 style="margin:.2rem 0 .5rem">Who this workplace works for</h2>',
        '<p class="muted">These came with the folder. Change whatever is wrong — your version is ',
        "saved next to the original, so nothing you see now is ever overwritten. Only the files ",
        "you actually change are touched.</p>",
        rows
      ].join("");
    }

    /* step 2 ------------------------------------------------------- */
    function stepKeys() {
      var lanes = data.keys || [];
      var rows = lanes.map(function (k) {
        return [
          '<tr><th style="width:34%"><div><b>' + esc(k.provider) + "</b></div>",
          '<div class="mono faint" style="font-size:11px">' + esc(k.env) + "</div></th>",
          '<td><input type="password" autocomplete="off" spellcheck="false" ',
          'data-env="' + esc(k.env) + '" placeholder="paste the key here" style="width:100%">',
          '<div style="margin-top:.25rem">',
          k.set
            ? '<span class="pill ok">set</span> <span class="mono faint">' + esc(k.masked || "") + "</span>"
            : '<span class="pill">not set</span>',
          "</div></td></tr>"
        ].join("");
      }).join("");
      return [
        '<h2 style="margin:.2rem 0 .5rem">One key, so the team can think</h2>',
        "<p>Any one of these is enough — the workplace walks the list and uses the first one ",
        "that answers, so a single key gets you everything. Type it here and it is written to ",
        '<span class="mono">.env</span> in this folder, which is never committed and never ',
        "shown back to this page. Nothing you paste is echoed, logged or sent anywhere except ",
        "to the provider it belongs to.</p>",
        '<table style="margin-top:.5rem"><tbody>' + rows + "</tbody></table>",
        '<div class="row" style="margin-top:.75rem">',
        '<button class="ghost" id="wz-probe">Check which ones answer</button>',
        '<span class="muted" style="font-size:12px" id="wz-probe-out">not checked yet</span>',
        "</div>",
        '<p class="muted" style="font-size:12px;margin-top:.6rem">No key today? Press Next and ',
        "the workplace runs in demo mode, saying so on the header line. Add one later in ",
        "Settings, or come back here.</p>"
      ].join("");
    }

    /* step 3 ------------------------------------------------------- */
    function stepDone() {
      var roster = (data.roster_count || data.roster || 0);
      var wrote = saved.written.length
        ? saved.written.map(esc).join(", ")
        : "nothing — every answer you saw was already right";
      var keyLine = saved.keysSet.length
        ? "key saved for " + saved.keysSet.map(esc).join(", ")
        : "no key yet, so this runs in demo mode and says so";
      return [
        '<h2 style="margin:.2rem 0 .5rem">That is the whole setup.</h2>',
        "<p>Your answers: <b>" + wrote + "</b>.</p>",
        "<p>Model: <b>" + keyLine + "</b>.</p>",
        (skipped.length ? '<p class="muted">Skipped for now: ' + skipped.map(esc).join(", ") + ".</p>" : ""),
        '<div class="panel" style="margin-top:.75rem"><header><h3>Where things are</h3></header>',
        '<div class="body"><table><tbody>',
        "<tr><th class='mono'>profile/</th><td>who you are, in your words — the files you just reviewed</td></tr>",
        "<tr><th class='mono'>.env</th><td>your keys, in this folder, never committed</td></tr>",
        "<tr><th class='mono'>journal/</th><td>what ran, what it cost, what it produced</td></tr>",
        "<tr><th class='mono'>outbox/</th><td>anything waiting for your approval before it goes out</td></tr>",
        "</tbody></table></div></div>",
        '<div class="panel" style="margin-top:.75rem"><header><h3>Three things to try first</h3></header>',
        '<div class="body"><ol style="margin:0;padding-left:1.1rem">',
        "<li>Ask for the three things that need you this week, and what each portfolio company is waiting on.</li>",
        "<li>Point the diligence playbook at one company and read the first pass.</li>",
        "<li>Draft one warm intro paragraph in your own voice and see if it sounds like you.</li>",
        "</ol></div></div>",
        "<p><b>" + esc(String(roster)) + " agents are waiting.</b> The Command page is where ",
        "work starts.</p>"
      ].join("");
    }

    /* wiring ------------------------------------------------------- */
    function body() { return q("#wz-body", root); }

    function render() {
      paintSteps();
      if (step === 0) body().innerHTML = stepWelcome();
      else if (step === 1) body().innerHTML = stepAbout();
      else if (step === 2) body().innerHTML = stepKeys();
      else body().innerHTML = stepDone();
      if (step === 2) {
        var probe = q("#wz-probe", root);
        if (probe) probe.onclick = function () {
          probe.disabled = true;
          q("#wz-probe-out", root).textContent = "asking each lane…";
          api("/api/providers/probe", { method: "POST", body: "{}" }).then(function (out) {
            var lanes = out.lanes || [];
            var live = lanes.filter(function (l) { return l.key_present && !l.error; });
            q("#wz-probe-out", root).textContent = lanes.length
              ? live.length + " of " + lanes.length + " lane(s) answered: " +
                (live.map(function (l) { return l.name; }).join(", ") || "none") +
                (live.length ? "" : " — add a key below and check again")
              : "no keys stored yet";
          }).catch(function (e) {
            q("#wz-probe-out", root).textContent = "could not check: " + e.message;
          }).then(function () { probe.disabled = false; });
        };
      }
    }

    function collectAnswers() {
      qa("#wz-body textarea[data-key]", root).forEach(function (box) {
        answers[box.dataset.key] = box.value;
      });
    }

    function collectKeys() {
      var filled = {};
      qa("#wz-body input[data-env]", root).forEach(function (box) {
        var value = (box.value || "").trim();
        if (value) filled[box.dataset.env] = value;
      });
      return filled;
    }

    function next() {
      if (step === 0) { step = 1; render(); return; }
      if (step === 1) {
        collectAnswers();
        say("saving…");
        api("/api/setup/answer", {
          method: "POST",
          body: JSON.stringify({ answers: answers })
        }).then(function (out) {
          saved.written = out.written || [];
          saved.unchanged = out.unchanged || [];
          saved.facts_added = out.facts_added || 0;
          say(saved.written.length
            ? "saved " + saved.written.length + " file(s) of your own"
            : "nothing changed, so nothing was written");
          step = 2; render();
        }).catch(function (e) { say("could not save: " + e.message, "bad"); });
        return;
      }
      if (step === 2) {
        var filled = collectKeys();
        var names = Object.keys(filled);
        if (!names.length) { step = 3; render(); return; }
        say("saving your key…");
        api("/api/settings", {
          method: "POST",
          body: JSON.stringify({ env: filled })
        }).then(function () {
          saved.keysSet = names;
          qa("#wz-body input[data-env]", root).forEach(function (box) { box.value = ""; });
          say("key saved");
          step = 3; render();
        }).catch(function (e) { say("could not save the key: " + e.message, "bad"); });
        return;
      }
      finish();
    }

    function finish() {
      api("/api/setup/finish", {
        method: "POST",
        body: JSON.stringify({ skipped: skipped })
      }).then(function () {
        goPage("command");
      }).catch(function (e) {
        say("could not close the wizard: " + e.message, "bad");
      });
    }

    function skip() {
      skipped = STEP_NAMES.slice(step).map(function (n) { return n.toLowerCase(); });
      if (step === 1) collectAnswers();
      if (step === 2) { /* keys are never saved by a skip */ }
      say("leaving the rest for later — the rail keeps this page");
      finish();
    }

    q("#wz-next", root).onclick = next;
    q("#wz-back", root).onclick = function () {
      if (step === 1) collectAnswers();
      if (step > 0) { step -= 1; render(); }
    };
    q("#wz-skip", root).onclick = skip;

    // Load, then decide where to open: someone who has already been through this
    // goes straight to the summary rather than being made to click Next three times.
    api("/api/setup").then(function (state) {
      data = state;
      (state.questions || []).forEach(function (item) { answers[item.key] = item.answer; });
      if (state.completed) {
        step = 3;
        q("#wz-sub", root).textContent = state.completed_at
          ? "You finished this on " + state.completed_at + ". Change anything and press Finish."
          : "Change anything and press Finish.";
        saved.written = ["(nothing changed yet)"];
      }
      if (step !== 3) {
        q("#wz-sub", root).textContent = state.version
          ? "Two minutes, and only the first time. MegHA OS " + state.version + "."
          : q("#wz-sub", root).textContent;
      }
      render();
    }).catch(function (e) {
      body().innerHTML = '<p class="bad">Could not read the setup state: ' + esc(e.message) + "</p>";
    });
  };
})();
