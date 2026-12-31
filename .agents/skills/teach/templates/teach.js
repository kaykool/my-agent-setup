(function () {
  "use strict";

  function buildExportMarkdown(payload) {
    var lessonId = (payload && payload.lessonId) ? String(payload.lessonId) : "lesson";
    var lessonTitle = (payload && payload.lessonTitle) ? String(payload.lessonTitle) : "Lesson";
    var prompts = (payload && Array.isArray(payload.prompts)) ? payload.prompts : [];
    var mcqs = (payload && Array.isArray(payload.mcqs)) ? payload.mcqs : [];
    var notes = (payload && typeof payload.notes === "string") ? payload.notes.trim() : "";

    var sections = [];
    sections.push("## Lesson Response: " + lessonId + " \u2014 " + lessonTitle);

    for (var i = 0; i < prompts.length; i++) {
      var p = prompts[i] || {};
      var label = p.label ? String(p.label).trim() : "";
      var title = p.title ? String(p.title).trim() : "Prompt " + (i + 1);
      var heading = label ? "### " + label + ": " + title : "### " + title;
      var status = p.status ? String(p.status).trim() : "";
      if (status) {
        heading += " [Status: " + status + "]";
      }
      var answerText = (typeof p.text === "string") ? p.text.trim() : "";
      sections.push(heading + "\n" + (answerText ? answerText : "*(skipped)*"));
    }

    var answeredMcqs = [];
    for (var j = 0; j < mcqs.length; j++) {
      var m = mcqs[j] || {};
      if (m.selected !== undefined && m.selected !== null && String(m.selected).trim() !== "") {
        answeredMcqs.push(m);
      }
    }

    if (answeredMcqs.length > 0) {
      var lines = ["### Quick Checks"];
      for (var k = 0; k < answeredMcqs.length; k++) {
        var item = answeredMcqs[k];
        var mTitle = item.title ? String(item.title).trim() : (item.id || "Check " + (k + 1));
        var verdict = item.correct ? "correct" : "incorrect";
        if (item.guessed) {
          verdict += ", guessed";
        }
        lines.push("- **" + mTitle + "**: " + String(item.selected).trim() + " (" + verdict + ")");
      }
      sections.push(lines.join("\n"));
    }

    if (notes) {
      sections.push("### Questions / Notes for Tutor\n" + notes);
    }

    sections.push(
      "---\nCritique my answers directly, point out misconceptions or gaps, update learning records if warranted, and suggest the next step."
    );

    return sections.join("\n\n");
  }

  function parseTokenList(str) {
    if (typeof str !== "string") return [];
    var parts = str.split(",");
    var out = [];
    for (var i = 0; i < parts.length; i++) {
      var tok = parts[i].trim();
      if (tok) out.push(tok);
    }
    return out;
  }

  function computeStepState(stepSpecs, index) {
    var list = Array.isArray(stepSpecs) ? stepSpecs : [];
    var total = list.length;
    if (total === 0) {
      return {
        index: 0,
        total: 0,
        stepNumber: 0,
        activeNodes: [],
        doneNodes: [],
        activeEdges: [],
        doneEdges: [],
        isFirst: true,
        isLast: true
      };
    }
    var rawIdx = typeof index === "number" && !isNaN(index) ? Math.floor(index) : 0;
    var clamped = Math.max(0, Math.min(total - 1, rawIdx));
    var spec = list[clamped] || {};
    return {
      index: clamped,
      total: total,
      stepNumber: clamped + 1,
      activeNodes: parseTokenList(spec.active),
      doneNodes: parseTokenList(spec.done),
      activeEdges: parseTokenList(spec.edge),
      doneEdges: parseTokenList(spec.edgeDone),
      isFirst: clamped <= 0,
      isLast: clamped >= total - 1
    };
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = {
      buildExportMarkdown: buildExportMarkdown,
      computeStepState: computeStepState
    };
  }
  if (typeof globalThis !== "undefined") {
    globalThis.__teachEngine = {
      buildExportMarkdown: buildExportMarkdown,
      computeStepState: computeStepState
    };
  }

  if (typeof document === "undefined") {
    return;
  }

  function countWords(text) {
    var trimmed = (text || "").trim();
    if (!trimmed) return 0;
    return trimmed.split(/\s+/).length;
  }

  function formatTime(date) {
    var h = String(date.getHours()).padStart(2, "0");
    var m = String(date.getMinutes()).padStart(2, "0");
    return h + ":" + m;
  }

  function autoGrow(el) {
    if (!el) return;
    if (el.scrollHeight > el.clientHeight) {
      el.style.height = (el.scrollHeight + 2) + "px";
    }
  }

  function handleEditorKeydown(e) {
    var el = e.currentTarget;
    if (e.key === "Escape") {
      el.blur();
      return;
    }
    if (e.key !== "Tab") {
      return;
    }
    e.preventDefault();
    var value = el.value;
    var start = el.selectionStart;
    var end = el.selectionEnd;

    if (!e.shiftKey && start === end) {
      el.value = value.slice(0, start) + "  " + value.slice(end);
      el.selectionStart = el.selectionEnd = start + 2;
    } else {
      var lineStart = value.lastIndexOf("\n", Math.max(0, start - 1)) + 1;
      var blockEnd = value.indexOf("\n", end);
      if (blockEnd === -1) blockEnd = value.length;
      if (end > start && value.charAt(end - 1) === "\n") {
        blockEnd = end - 1;
      }
      var block = value.slice(lineStart, blockEnd);
      var lines = block.split("\n");
      var deltaFirst = 0;
      var deltaTotal = 0;

      for (var i = 0; i < lines.length; i++) {
        if (!e.shiftKey) {
          lines[i] = "  " + lines[i];
          if (i === 0) deltaFirst = 2;
          deltaTotal += 2;
        } else {
          if (lines[i].startsWith("  ")) {
            lines[i] = lines[i].slice(2);
            if (i === 0) deltaFirst = -2;
            deltaTotal -= 2;
          } else if (lines[i].startsWith("\t") || lines[i].startsWith(" ")) {
            lines[i] = lines[i].slice(1);
            if (i === 0) deltaFirst = -1;
            deltaTotal -= 1;
          }
        }
      }

      var replaced = lines.join("\n");
      el.value = value.slice(0, lineStart) + replaced + value.slice(blockEnd);
      el.selectionStart = Math.max(lineStart, start + deltaFirst);
      el.selectionEnd = Math.max(el.selectionStart, end + deltaTotal);
    }

    el.dispatchEvent(new Event("input", { bubbles: true }));
  }

  function safeReadStorage(key) {
    try {
      var raw = window.localStorage.getItem(key);
      return raw ? JSON.parse(raw) : null;
    } catch (_) {
      return null;
    }
  }

  function safeWriteStorage(key, value) {
    try {
      window.localStorage.setItem(key, JSON.stringify(value));
      return true;
    } catch (_) {
      return false;
    }
  }

  function safeRemoveStorage(key) {
    try {
      window.localStorage.removeItem(key);
    } catch (_) {
      // Ignore storage errors under restricted file:// contexts
    }
  }

  function fallbackExecCopy(text) {
    var temp = document.createElement("textarea");
    temp.value = text;
    temp.setAttribute("readonly", "");
    temp.style.position = "fixed";
    temp.style.top = "-9999px";
    temp.style.left = "-9999px";
    document.body.appendChild(temp);
    temp.select();
    temp.setSelectionRange(0, text.length);
    var ok = false;
    try {
      ok = document.execCommand("copy");
    } catch (_) {
      ok = false;
    }
    document.body.removeChild(temp);
    return ok;
  }

  var THEME_KEY = "teach:v1:theme";

  function readStoredTheme() {
    try {
      var val = window.localStorage.getItem(THEME_KEY);
      return (val === "dark" || val === "light") ? val : null;
    } catch (_) {
      return null;
    }
  }

  function writeStoredTheme(theme) {
    try {
      window.localStorage.setItem(THEME_KEY, theme);
    } catch (_) {
      // Ignore storage errors (e.g. restricted file:// contexts).
    }
  }

  function isDarkActive() {
    var attr = document.documentElement.dataset.theme;
    if (attr === "dark") return true;
    if (attr === "light") return false;
    return !!(window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
  }

  function syncThemeButton(btn) {
    if (!btn) return;
    var dark = isDarkActive();
    btn.textContent = dark ? "Light" : "Dark";
    btn.setAttribute("aria-pressed", dark ? "true" : "false");
    btn.setAttribute("title", dark ? "Switch to light mode" : "Switch to dark mode");
  }

  var initialTheme = readStoredTheme();
  if (initialTheme) {
    document.documentElement.dataset.theme = initialTheme;
  }

  function init() {
    var themeBtn = document.querySelector("[data-theme-toggle]");
    if (!themeBtn) {
      var topbar = document.querySelector(".teach-topbar");
      if (topbar) {
        var topbarRight = topbar.querySelector(".teach-topbar-right");
        if (!topbarRight) {
          topbarRight = document.createElement("div");
          topbarRight.className = "teach-topbar-right";
          topbar.appendChild(topbarRight);
        }
        themeBtn = document.createElement("button");
        themeBtn.type = "button";
        themeBtn.className = "teach-btn teach-theme-toggle";
        themeBtn.setAttribute("data-theme-toggle", "");
        topbarRight.appendChild(themeBtn);
      }
    }
    if (themeBtn) {
      syncThemeButton(themeBtn);
      themeBtn.addEventListener("click", function () {
        var next = isDarkActive() ? "light" : "dark";
        document.documentElement.dataset.theme = next;
        writeStoredTheme(next);
        syncThemeButton(themeBtn);
      });
    }

    if (!document.querySelector(".teach-workspace")) {
      return;
    }

    var body = document.body;
    var pathName = (window.location && window.location.pathname) ? window.location.pathname : "";
    var fileFallback = pathName.split("/").pop().replace(/\.html?$/i, "") || "lesson";
    var lessonId = body.dataset.lessonId || fileFallback;
    var lessonTitle = body.dataset.lessonTitle || document.title || lessonId;
    var storageKey = "teach:v1:" + lessonId;

    var defaultState = {
      layout: body.dataset.layout || "stacked",
      prompts: {},
      mcqs: {},
      notes: ""
    };

    var saved = safeReadStorage(storageKey);
    var state = {
      layout: (saved && saved.layout) ? saved.layout : defaultState.layout,
      prompts: (saved && saved.prompts && typeof saved.prompts === "object") ? saved.prompts : {},
      mcqs: (saved && saved.mcqs && typeof saved.mcqs === "object") ? saved.mcqs : {},
      notes: (saved && typeof saved.notes === "string") ? saved.notes : ""
    };

    var lastNonFocusLayout = state.layout === "focus" ? "stacked" : state.layout;
    var savedEl = document.querySelector(".teach-saved");
    var progressEl = document.querySelector(".teach-progress");
    var toastEl = document.querySelector(".teach-toast");
    var copyBtn = document.querySelector(".teach-copy-btn");
    var previewBtn = document.querySelector(".teach-preview-btn");
    var selectAllBtn = document.querySelector(".teach-select-all-btn");
    var clearBtn = document.querySelector(".teach-clear-btn");
    var previewWrap = document.querySelector(".teach-export-preview-wrap");
    var previewArea = document.querySelector(".teach-export-preview");
    var notesEl = document.querySelector(".teach-notes");
    var layoutBtns = Array.prototype.slice.call(document.querySelectorAll("[data-layout-btn]"));
    var promptCards = Array.prototype.slice.call(document.querySelectorAll(".teach-prompt"));
    var mcqCards = Array.prototype.slice.call(document.querySelectorAll(".teach-mcq"));

    var promptControls = [];
    var mcqControls = [];
    var clearArmedTimer = null;

    function showToast(msg) {
      if (toastEl) {
        toastEl.textContent = msg;
      }
    }

    function persist() {
      var ok = safeWriteStorage(storageKey, state);
      if (savedEl) {
        savedEl.textContent = ok ? "Saved " + formatTime(new Date()) : "Session only (no storage)";
      }
      refreshProgress();
      if (previewWrap && !previewWrap.hidden && previewArea) {
        previewArea.value = buildExportMarkdown(collectPayload());
      }
    }

    function applyLayout(layout) {
      var next = (layout === "focus" || layout === "stacked" || layout === "split") ? layout : "stacked";
      if (next !== "focus") {
        lastNonFocusLayout = next;
      }
      body.dataset.layout = next;
      state.layout = next;
      for (var i = 0; i < layoutBtns.length; i++) {
        var btn = layoutBtns[i];
        btn.setAttribute("aria-pressed", btn.dataset.layoutBtn === next ? "true" : "false");
      }
    }

    function getPromptState(id, isDefaultCode) {
      if (!state.prompts[id] || typeof state.prompts[id] !== "object") {
        state.prompts[id] = {
          text: "",
          status: "",
          codeFont: Boolean(isDefaultCode),
          hintsShown: 0,
          rubricShown: false
        };
      }
      return state.prompts[id];
    }

    function getMcqState(id) {
      if (!state.mcqs[id] || typeof state.mcqs[id] !== "object") {
        state.mcqs[id] = {
          selected: "",
          guessed: false
        };
      }
      return state.mcqs[id];
    }

    function collectPayload() {
      var prompts = [];
      for (var i = 0; i < promptControls.length; i++) {
        var pc = promptControls[i];
        var pState = getPromptState(pc.id, pc.defaultCode);
        prompts.push({
          id: pc.id,
          label: pc.label,
          title: pc.title,
          status: pState.status || "",
          text: pState.text || ""
        });
      }
      var mcqs = [];
      for (var j = 0; j < mcqControls.length; j++) {
        var mc = mcqControls[j];
        var mState = getMcqState(mc.id);
        var chosen = mc.options.filter(function (o) {
          return o.dataset.option === mState.selected;
        })[0];
        mcqs.push({
          id: mc.id,
          title: mc.title,
          selected: mState.selected || "",
          correct: chosen ? chosen.dataset.correct === "true" : false,
          guessed: Boolean(mState.guessed)
        });
      }
      return {
        lessonId: lessonId,
        lessonTitle: lessonTitle,
        prompts: prompts,
        mcqs: mcqs,
        notes: state.notes || ""
      };
    }

    function countAnsweredPrompts() {
      var count = 0;
      for (var i = 0; i < promptControls.length; i++) {
        var pc = promptControls[i];
        var pState = getPromptState(pc.id, pc.defaultCode);
        if ((pState.text || "").trim() !== "") {
          count += 1;
        }
      }
      return count;
    }

    function refreshProgress() {
      if (progressEl) {
        progressEl.textContent = countAnsweredPrompts() + " / " + promptControls.length + " answered";
      }
    }

    function renderHintState(pc, pState) {
      if (!pc.hints.length || !pc.hintBtn) return;
      var shown = Math.max(0, Math.min(pc.hints.length, pState.hintsShown || 0));
      pState.hintsShown = shown;
      for (var i = 0; i < pc.hints.length; i++) {
        pc.hints[i].hidden = i >= shown;
      }
      if (shown >= pc.hints.length) {
        pc.hintBtn.textContent = "All hints shown (" + shown + "/" + pc.hints.length + ")";
        pc.hintBtn.disabled = true;
      } else {
        pc.hintBtn.textContent = "Show hint (" + shown + "/" + pc.hints.length + ")";
        pc.hintBtn.disabled = false;
      }
    }

    function renderRubricState(pc, pState) {
      if (!pc.rubricBody || !pc.rubricBtn) return;
      var shown = Boolean(pState.rubricShown);
      pc.rubricBody.hidden = !shown;
      pc.rubricBtn.textContent = shown ? "Hide self-check rubric" : "Show self-check rubric";
    }

    function renderMcqState(mc, mState) {
      var selectedBtn = null;
      for (var i = 0; i < mc.options.length; i++) {
        var opt = mc.options[i];
        var isSel = opt.dataset.option === mState.selected;
        opt.classList.toggle("is-selected", isSel);
        opt.classList.remove("is-correct", "is-incorrect");
        if (isSel) {
          selectedBtn = opt;
          opt.classList.add(opt.dataset.correct === "true" ? "is-correct" : "is-incorrect");
        }
      }
      if (mc.guessedInput) {
        mc.guessedInput.checked = Boolean(mState.guessed);
      }
      if (mc.feedbackEl) {
        if (selectedBtn) {
          var prefix = selectedBtn.dataset.correct === "true" ? "Correct. " : "Not quite. ";
          mc.feedbackEl.textContent = prefix + (selectedBtn.dataset.explanation || "");
          mc.feedbackEl.hidden = false;
        } else {
          mc.feedbackEl.textContent = "";
          mc.feedbackEl.hidden = true;
        }
      }
    }

    // Wire layout controls
    for (var l = 0; l < layoutBtns.length; l++) {
      layoutBtns[l].addEventListener("click", function (e) {
        applyLayout(e.currentTarget.dataset.layoutBtn);
        persist();
      });
    }
    if (layoutBtns.length > 0 || body.dataset.layout) {
      applyLayout(state.layout);
    }

    // Wire open-ended prompt cards
    for (var pIdx = 0; pIdx < promptCards.length; pIdx++) {
      (function (card, idx) {
        var id = card.dataset.promptId || "q" + (idx + 1);
        var label = card.dataset.promptLabel || "Prompt " + (idx + 1);
        var title = card.dataset.promptTitle || label;
        var defaultCode = card.dataset.mode === "code";
        var pState = getPromptState(id, defaultCode);

        var textarea = card.querySelector(".teach-textarea");
        var wordCountEl = card.querySelector(".teach-word-count");
        var codeToggle = card.querySelector(".teach-code-toggle");
        var chipBtns = Array.prototype.slice.call(card.querySelectorAll(".teach-chip[data-status]"));
        var hints = Array.prototype.slice.call(card.querySelectorAll(".teach-hints [data-hint]"));
        var hintBtn = card.querySelector(".teach-hint-btn");
        var rubricBtn = card.querySelector(".teach-rubric-btn");
        var rubricGuard = card.querySelector(".teach-rubric-guard");
        var rubricBody = card.querySelector(".teach-rubric-body");

        var pc = {
          id: id,
          label: label,
          title: title,
          defaultCode: defaultCode,
          textarea: textarea,
          wordCountEl: wordCountEl,
          codeToggle: codeToggle,
          chipBtns: chipBtns,
          hints: hints,
          hintBtn: hintBtn,
          rubricBtn: rubricBtn,
          rubricGuard: rubricGuard,
          rubricBody: rubricBody,
          rubricArmed: false
        };
        promptControls.push(pc);

        function updateWordCount() {
          if (!wordCountEl || !textarea) return;
          var n = countWords(textarea.value);
          wordCountEl.textContent = n === 1 ? "1 word" : n + " words";
        }

        function applyCodeFont() {
          var isCode = Boolean(pState.codeFont);
          if (textarea) textarea.classList.toggle("is-code", isCode);
          if (codeToggle) codeToggle.setAttribute("aria-pressed", isCode ? "true" : "false");
        }

        function applyChips() {
          for (var c = 0; c < chipBtns.length; c++) {
            var btn = chipBtns[c];
            btn.setAttribute("aria-pressed", btn.dataset.status === pState.status ? "true" : "false");
          }
        }

        if (textarea) {
          textarea.value = pState.text || "";
          autoGrow(textarea);
          updateWordCount();
          textarea.addEventListener("keydown", handleEditorKeydown);
          textarea.addEventListener("input", function () {
            pState.text = textarea.value;
            if (pc.rubricArmed && textarea.value.trim() !== "") {
              pc.rubricArmed = false;
              if (rubricGuard) rubricGuard.textContent = "";
            }
            autoGrow(textarea);
            updateWordCount();
            persist();
          });
        }

        if (codeToggle) {
          applyCodeFont();
          codeToggle.addEventListener("click", function () {
            pState.codeFont = !pState.codeFont;
            applyCodeFont();
            persist();
          });
        } else {
          applyCodeFont();
        }

        applyChips();
        for (var cb = 0; cb < chipBtns.length; cb++) {
          chipBtns[cb].addEventListener("click", function (e) {
            var val = e.currentTarget.dataset.status;
            pState.status = pState.status === val ? "" : val;
            applyChips();
            persist();
          });
        }

        renderHintState(pc, pState);
        if (hintBtn) {
          hintBtn.addEventListener("click", function () {
            if (pState.hintsShown < hints.length) {
              pState.hintsShown += 1;
              renderHintState(pc, pState);
              persist();
            }
          });
        }

        renderRubricState(pc, pState);
        if (rubricBtn) {
          rubricBtn.addEventListener("click", function () {
            var isEmpty = !textarea || textarea.value.trim() === "";
            if (!pState.rubricShown && isEmpty && !pc.rubricArmed) {
              pc.rubricArmed = true;
              if (rubricGuard) {
                rubricGuard.textContent = "Draft your own answer first \u2014 click again to reveal";
              }
              return;
            }
            pc.rubricArmed = false;
            if (rubricGuard) rubricGuard.textContent = "";
            pState.rubricShown = !pState.rubricShown;
            renderRubricState(pc, pState);
            persist();
          });
        }
      })(promptCards[pIdx], pIdx);
    }

    // Wire optional MCQ quick checks
    for (var mIdx = 0; mIdx < mcqCards.length; mIdx++) {
      (function (card, idx) {
        var id = card.dataset.promptId || "mcq" + (idx + 1);
        var title = card.dataset.promptTitle || id;
        var mState = getMcqState(id);
        var options = Array.prototype.slice.call(card.querySelectorAll(".teach-mcq-option"));
        var guessedInput = card.querySelector(".teach-mcq-guessed");
        var feedbackEl = card.querySelector(".teach-mcq-feedback");

        var mc = {
          id: id,
          title: title,
          options: options,
          guessedInput: guessedInput,
          feedbackEl: feedbackEl
        };
        mcqControls.push(mc);
        renderMcqState(mc, mState);

        for (var o = 0; o < options.length; o++) {
          options[o].addEventListener("click", function (e) {
            mState.selected = e.currentTarget.dataset.option || "";
            renderMcqState(mc, mState);
            persist();
          });
        }
        if (guessedInput) {
          guessedInput.addEventListener("change", function () {
            mState.guessed = Boolean(guessedInput.checked);
            persist();
          });
        }
      })(mcqCards[mIdx], mIdx);
    }

    // Wire tutor notes textarea
    if (notesEl) {
      notesEl.value = state.notes || "";
      autoGrow(notesEl);
      notesEl.addEventListener("keydown", handleEditorKeydown);
      notesEl.addEventListener("input", function () {
        state.notes = notesEl.value;
        autoGrow(notesEl);
        persist();
      });
    }

    function openPreviewAndSelect(md) {
      if (previewWrap && previewArea) {
        previewWrap.hidden = false;
        previewArea.value = md;
        previewArea.focus();
        previewArea.select();
      }
      if (previewBtn) {
        previewBtn.textContent = "Hide preview";
      }
      showToast("Press Ctrl+C to copy");
    }

    function copyAnswers() {
      var md = buildExportMarkdown(collectPayload());
      var answeredCount = countAnsweredPrompts();
      var totalCount = promptControls.length;
      var okMsg = "Copied " + answeredCount + "/" + totalCount + " answers \u2014 paste into chat";

      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        navigator.clipboard.writeText(md).then(
          function () {
            showToast(okMsg);
          },
          function () {
            if (fallbackExecCopy(md)) {
              showToast(okMsg);
            } else {
              openPreviewAndSelect(md);
            }
          }
        );
        return;
      }

      if (fallbackExecCopy(md)) {
        showToast(okMsg);
      } else {
        openPreviewAndSelect(md);
      }
    }

    if (copyBtn) {
      copyBtn.addEventListener("click", copyAnswers);
    }

    if (previewBtn && previewWrap && previewArea) {
      previewBtn.addEventListener("click", function () {
        var opening = previewWrap.hidden;
        previewWrap.hidden = !opening;
        previewBtn.textContent = opening ? "Hide preview" : "Preview export";
        if (opening) {
          previewArea.value = buildExportMarkdown(collectPayload());
        }
      });
    }

    if (selectAllBtn && previewArea) {
      selectAllBtn.addEventListener("click", function () {
        previewArea.focus();
        previewArea.select();
      });
    }

    function resetClearButton() {
      if (clearArmedTimer) {
        window.clearTimeout(clearArmedTimer);
        clearArmedTimer = null;
      }
      if (clearBtn) {
        clearBtn.classList.remove("is-armed");
        clearBtn.textContent = "Clear drafts";
      }
    }

    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        if (!clearBtn.classList.contains("is-armed")) {
          clearBtn.classList.add("is-armed");
          clearBtn.textContent = "Click again to clear";
          clearArmedTimer = window.setTimeout(resetClearButton, 4000);
          return;
        }
        resetClearButton();
        safeRemoveStorage(storageKey);
        state.prompts = {};
        state.mcqs = {};
        state.notes = "";

        for (var i = 0; i < promptControls.length; i++) {
          var pc = promptControls[i];
          var pState = getPromptState(pc.id, pc.defaultCode);
          if (pc.textarea) {
            pc.textarea.value = "";
            pc.textarea.style.height = "";
            pc.textarea.classList.toggle("is-code", Boolean(pState.codeFont));
          }
          if (pc.wordCountEl) pc.wordCountEl.textContent = "0 words";
          if (pc.codeToggle) pc.codeToggle.setAttribute("aria-pressed", pState.codeFont ? "true" : "false");
          for (var c = 0; c < pc.chipBtns.length; c++) {
            pc.chipBtns[c].setAttribute("aria-pressed", "false");
          }
          pc.rubricArmed = false;
          if (pc.rubricGuard) pc.rubricGuard.textContent = "";
          renderHintState(pc, pState);
          renderRubricState(pc, pState);
        }

        for (var j = 0; j < mcqControls.length; j++) {
          var mc = mcqControls[j];
          renderMcqState(mc, getMcqState(mc.id));
        }

        if (notesEl) {
          notesEl.value = "";
          notesEl.style.height = "";
        }
        if (previewArea && previewWrap && !previewWrap.hidden) {
          previewArea.value = buildExportMarkdown(collectPayload());
        }
        if (savedEl) savedEl.textContent = "Drafts cleared";
        refreshProgress();
        showToast("Drafts cleared");
      });
    }

    // Wire declarative step-through visuals (.teach-stepper)
    var steppers = Array.prototype.slice.call(document.querySelectorAll(".teach-stepper"));
    for (var sIdx = 0; sIdx < steppers.length; sIdx++) {
      (function (stepper) {
        var stepEls = Array.prototype.slice.call(stepper.querySelectorAll(".teach-steps > li"));
        if (!stepEls.length) return;

        var stepSpecs = stepEls.map(function (li) {
          return {
            active: li.dataset.active || "",
            done: li.dataset.done || "",
            edge: li.dataset.edge || "",
            edgeDone: li.dataset.edgeDone || ""
          };
        });

        var captionEl = stepper.querySelector(".teach-stepper-caption");
        var prevBtn = stepper.querySelector(".teach-step-prev");
        var playBtn = stepper.querySelector(".teach-step-play");
        var nextBtn = stepper.querySelector(".teach-step-next");
        var resetBtn = stepper.querySelector(".teach-step-reset");
        var counterEl = stepper.querySelector(".teach-step-counter");
        var sliderEl = stepper.querySelector(".teach-step-slider");
        var nodeEls = Array.prototype.slice.call(stepper.querySelectorAll("[data-node]"));
        var edgeEls = Array.prototype.slice.call(stepper.querySelectorAll("[data-edge]"));
        var stepOnlyEls = Array.prototype.slice.call(stepper.querySelectorAll("[data-step-only]"));

        var intervalMs = Number(stepper.dataset.interval) || 1800;
        var currentIndex = 0;
        var playTimer = null;

        function render(idx) {
          var st = computeStepState(stepSpecs, idx);
          currentIndex = st.index;

          for (var n = 0; n < nodeEls.length; n++) {
            var nEl = nodeEls[n];
            var nId = nEl.dataset.node;
            nEl.classList.toggle("is-active", st.activeNodes.indexOf(nId) !== -1);
            nEl.classList.toggle("is-done", st.doneNodes.indexOf(nId) !== -1);
          }

          for (var e = 0; e < edgeEls.length; e++) {
            var eEl = edgeEls[e];
            var eId = eEl.dataset.edge;
            eEl.classList.toggle("is-active", st.activeEdges.indexOf(eId) !== -1);
            eEl.classList.toggle("is-done", st.doneEdges.indexOf(eId) !== -1);
          }

          for (var o = 0; o < stepOnlyEls.length; o++) {
            var oEl = stepOnlyEls[o];
            var allowed = parseTokenList(oEl.dataset.stepOnly);
            oEl.classList.toggle("is-visible", allowed.indexOf(String(st.stepNumber)) !== -1);
          }

          if (captionEl) {
            captionEl.innerHTML = stepEls[st.index].innerHTML;
          }
          if (counterEl) {
            counterEl.textContent = st.stepNumber + " / " + st.total;
          }
          if (sliderEl) {
            sliderEl.min = "0";
            sliderEl.max = String(st.total - 1);
            sliderEl.value = String(st.index);
          }
          if (prevBtn) prevBtn.disabled = st.isFirst;
          if (nextBtn) nextBtn.disabled = st.isLast;
        }

        function stopPlay() {
          if (playTimer !== null) {
            window.clearInterval(playTimer);
            playTimer = null;
          }
          if (playBtn) {
            playBtn.textContent = "Play";
            playBtn.setAttribute("aria-pressed", "false");
          }
        }

        function startPlay() {
          stopPlay();
          if (currentIndex >= stepSpecs.length - 1) {
            render(0);
          }
          if (playBtn) {
            playBtn.textContent = "Pause";
            playBtn.setAttribute("aria-pressed", "true");
          }
          playTimer = window.setInterval(function () {
            if (currentIndex >= stepSpecs.length - 1) {
              stopPlay();
              return;
            }
            render(currentIndex + 1);
            if (currentIndex >= stepSpecs.length - 1) {
              stopPlay();
            }
          }, intervalMs);
        }

        if (prevBtn) {
          prevBtn.addEventListener("click", function () {
            stopPlay();
            render(currentIndex - 1);
          });
        }
        if (nextBtn) {
          nextBtn.addEventListener("click", function () {
            stopPlay();
            render(currentIndex + 1);
          });
        }
        if (resetBtn) {
          resetBtn.addEventListener("click", function () {
            stopPlay();
            render(0);
          });
        }
        if (playBtn) {
          playBtn.addEventListener("click", function () {
            if (playTimer !== null) {
              stopPlay();
            } else {
              startPlay();
            }
          });
        }
        if (sliderEl) {
          sliderEl.addEventListener("input", function () {
            stopPlay();
            render(Number(sliderEl.value));
          });
        }

        stepper.addEventListener("keydown", function (e) {
          var tag = e.target && e.target.tagName ? e.target.tagName.toLowerCase() : "";
          if (tag === "input" || tag === "textarea") return;
          if (e.key === "ArrowLeft") {
            e.preventDefault();
            stopPlay();
            render(currentIndex - 1);
          } else if (e.key === "ArrowRight") {
            e.preventDefault();
            stopPlay();
            render(currentIndex + 1);
          }
        });

        render(0);
      })(steppers[sIdx]);
    }

    // Safe global shortcuts (never Ctrl+Shift+C)
    document.addEventListener("keydown", function (e) {
      if (e.altKey && !e.ctrlKey && !e.metaKey && !e.shiftKey && e.key.toLowerCase() === "f") {
        e.preventDefault();
        applyLayout(state.layout === "focus" ? lastNonFocusLayout : "focus");
        persist();
      } else if (e.altKey && e.shiftKey && !e.ctrlKey && !e.metaKey && e.key.toLowerCase() === "c") {
        e.preventDefault();
        copyAnswers();
      }
    });

    if (savedEl) {
      savedEl.textContent = saved ? "Draft restored" : "Drafts auto-save locally";
    }
    refreshProgress();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
