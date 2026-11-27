/* ---------------------------------------------------------------------------
   Password Strength Checker - browser client
   Sends the password to /api/analyse (debounced) and renders the JSON report.
   Nothing is stored: the value lives only in the input element and the request.
--------------------------------------------------------------------------- */

(function () {
  "use strict";

  var DEBOUNCE_MS = 150;

  var input = document.getElementById("password");
  var toggle = document.getElementById("toggle");
  var levelEl = document.getElementById("level");
  var scoreEl = document.getElementById("score");
  var barEl = document.getElementById("bar");
  var metaEl = document.getElementById("meta");
  var criteriaEl = document.getElementById("criteria");
  var suggestionsEl = document.getElementById("suggestions");
  var detailEl = document.getElementById("detail");
  var statusEl = document.getElementById("status");

  var timer = null;
  var requestSeq = 0;          // ignore out-of-order responses

  var LEVEL_CLASS = {
    "Weak": "weak",
    "Medium": "medium",
    "Strong": "strong",
    "Very Strong": "very-strong"
  };

  /* --- show / hide password ------------------------------------------- */
  toggle.addEventListener("click", function () {
    var visible = input.type === "text";
    input.type = visible ? "password" : "text";
    toggle.textContent = visible ? "Show" : "Hide";
    input.focus();
  });

  /* --- debounced live analysis ---------------------------------------- */
  input.addEventListener("input", function () {
    clearTimeout(timer);
    timer = setTimeout(run, DEBOUNCE_MS);
  });

  function run() {
    var password = input.value;
    var seq = ++requestSeq;

    if (password.length === 0) {
      renderEmpty();
      return;
    }

    fetch("/api/analyse", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password: password })
    })
      .then(function (response) {
        return response.json().then(function (data) {
          if (!response.ok) {
            throw new Error(data.error || "HTTP " + response.status);
          }
          return data;
        });
      })
      .then(function (report) {
        if (seq !== requestSeq) return;       // a newer request already ran
        render(report);
      })
      .catch(function (error) {
        if (seq !== requestSeq) return;
        statusEl.textContent = "Analysis error: " + error.message;
        statusEl.classList.add("error");
      });
  }

  /* --- rendering ------------------------------------------------------- */
  function render(report) {
    statusEl.classList.remove("error");
    statusEl.textContent = "Analysed locally - nothing is saved or sent anywhere.";

    levelEl.textContent = report.level;
    levelEl.className = "level " + (LEVEL_CLASS[report.level] || "");

    scoreEl.textContent = report.score + " / 100";
    barEl.style.width = report.score + "%";
    barEl.style.background = report.colour;

    metaEl.textContent =
      "Estimated entropy: " + report.entropy.toFixed(1) + " bits   |   " +
      report.passed + "/" + report.total + " requirements met" +
      (report.penalty ? "   |   penalty: -" + report.penalty + " pts" : "");

    report.criteria.forEach(function (criterion) {
      var li = criteriaEl.querySelector('[data-key="' + criterion.key + '"]');
      if (!li) return;
      li.classList.toggle("pass", criterion.passed);
      li.classList.toggle("fail", !criterion.passed);
    });

    suggestionsEl.innerHTML = "";
    report.suggestions.slice(0, 6).forEach(function (text) {
      var li = document.createElement("li");
      li.textContent = text;
      suggestionsEl.appendChild(li);
    });

    detailEl.innerHTML = "";

    var verdict = document.createElement("strong");
    verdict.textContent = report.level + "  -  " + report.score + "/100";
    verdict.style.color = report.colour;
    detailEl.appendChild(verdict);
    detailEl.appendChild(document.createTextNode("\n\n"));

    report.explanations.forEach(function (line) {
      var span = document.createElement("span");
      span.textContent = line;
      if (line.indexOf("[PASS]") === 0) span.className = "pass";
      else if (line.indexOf("[FAIL]") === 0) span.className = "fail";
      else if (line.indexOf("  - ") === 0) span.className = "muted";
      detailEl.appendChild(span);
      detailEl.appendChild(document.createTextNode("\n"));
    });

    detailEl.scrollTop = 0;
  }

  function renderEmpty() {
    levelEl.textContent = "Waiting for input...";
    levelEl.className = "level muted";
    scoreEl.textContent = "0 / 100";
    barEl.style.width = "0%";
    barEl.style.background = "var(--track)";
    metaEl.textContent = "";
    detailEl.textContent = "Type a password above.";

    Array.prototype.forEach.call(criteriaEl.children, function (li) {
      li.classList.remove("pass", "fail");
    });

    suggestionsEl.innerHTML = "";
    var li = document.createElement("li");
    li.className = "muted";
    li.textContent = "Start typing a password to see live feedback.";
    suggestionsEl.appendChild(li);

    statusEl.classList.remove("error");
    statusEl.textContent = "Ready. Passwords are analysed locally and never stored.";
  }

  document.getElementById("password").focus();
})();
