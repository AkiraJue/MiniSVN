from __future__ import annotations

import argparse
import json
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from minisvn.errors import MiniSVNError
    from minisvn.svn_client import CommandResult, SVNClient
else:
    from .errors import MiniSVNError
    from .svn_client import CommandResult, SVNClient


HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>MiniSVN</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f6f7f8;
      --panel: #ffffff;
      --line: #d8dde3;
      --text: #18202a;
      --muted: #647181;
      --accent: #1769aa;
      --accent-dark: #0f4f82;
      --danger: #b42318;
      --green: #1a7f37;
      --purple: #8250df;
      --orange: #bf4e0a;
      --shadow: 0 1px 2px rgba(16, 24, 40, 0.08);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      background: var(--bg);
      color: var(--text);
      font: 14px/1.45 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }
    header {
      display: grid;
      grid-template-columns: auto auto minmax(200px, 1fr) auto auto auto auto;
      gap: 8px;
      align-items: center;
      padding: 10px 12px;
      border-bottom: 1px solid var(--line);
      background: var(--panel);
      position: sticky;
      top: 0;
      z-index: 10;
    }
    h1 { font-size: 18px; margin: 0 8px 0 0; letter-spacing: 0; }
    input, textarea, button, select {
      font: inherit;
      border-radius: 6px;
    }
    input, textarea, select {
      border: 1px solid var(--line);
      background: #fff;
      color: var(--text);
      outline: none;
    }
    input:focus, textarea:focus, select:focus { border-color: var(--accent); box-shadow: 0 0 0 2px rgba(23, 105, 170, 0.14); }
    input { min-width: 0; height: 32px; padding: 0 9px; }
    select { height: 32px; padding: 0 6px; cursor: pointer; }
    button {
      height: 32px;
      border: 1px solid var(--line);
      background: #fff;
      color: var(--text);
      padding: 0 10px;
      cursor: pointer;
      white-space: nowrap;
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }
    button:hover { background: #f0f2f5; }
    button.primary {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
    }
    button.primary:hover { background: var(--accent-dark); }
    button.danger { color: var(--danger); border-color: var(--danger); }
    button.danger:hover { background: #fef2f2; }
    button.success { color: var(--green); border-color: var(--green); }
    button.success:hover { background: #f0fdf4; }
    button.warn { color: var(--orange); border-color: var(--orange); }
    button.warn:hover { background: #fff7ed; }
    button:disabled { opacity: 0.45; cursor: default; pointer-events: none; }
    main {
      display: grid;
      grid-template-columns: minmax(300px, 40%) minmax(360px, 1fr);
      gap: 10px;
      padding: 10px;
      height: calc(100vh - 53px);
    }
    section {
      min-height: 0;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
      overflow: hidden;
    }
    .left, .right { display: grid; min-height: 0; }
    .left { grid-template-rows: auto auto 1fr; }
    .right { grid-template-rows: auto minmax(180px, 1fr) auto minmax(100px, 20%); }
    .bar {
      display: flex;
      gap: 6px;
      align-items: center;
      padding: 8px;
      border-bottom: 1px solid var(--line);
      min-width: 0;
      flex-wrap: wrap;
    }
    .bar.sep { border-top: 1px solid var(--line); border-bottom: 0; padding: 6px 8px; }
    .status-list { overflow: auto; }
    table {
      width: 100%;
      border-collapse: collapse;
      table-layout: fixed;
    }
    th, td {
      padding: 6px 8px;
      border-bottom: 1px solid #edf0f3;
      text-align: left;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    th {
      color: var(--muted);
      font-weight: 600;
      background: #fbfcfd;
      position: sticky;
      top: 0;
      z-index: 1;
    }
    th:first-child, td:first-child { width: 72px; }
    th:nth-child(2), td:nth-child(2) { width: 34px; padding: 0; text-align: center; }
    th.sortable { cursor: pointer; user-select: none; }
    th.sortable:hover { background: #eef2f7; }
    th .sort-arrow { margin-left: 3px; font-size: 10px; }
    th:nth-child(2) input[type="checkbox"] { margin: 0; vertical-align: middle; }
    td input.row-check { margin: 0; cursor: pointer; width: 16px; height: 16px; accent-color: var(--accent); }
    tr { cursor: pointer; user-select: none; }
    tr.selected { background: #eaf4ff; }
    tr.conflicted { background: #fff5f5; }
    tr.conflicted.selected { background: #ffebee; }
    td.status { font-weight: 600; }
    td.status.s-unversioned { color: var(--purple); }
    td.status.s-modified { color: var(--accent); }
    td.status.s-added { color: var(--green); }
    td.status.s-deleted { color: var(--danger); }
    td.status.s-conflicted { color: var(--danger); }
    td.status.s-missing { color: var(--danger); }
    td.status.s-replaced { color: var(--orange); }
    pre {
      margin: 0;
      padding: 10px;
      overflow: auto;
      min-height: 0;
      white-space: pre-wrap;
      font: 12px/1.45 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }
    .output-title {
      padding: 8px 10px;
      border-bottom: 1px solid var(--line);
      color: var(--muted);
      font-weight: 600;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    textarea {
      width: 100%;
      height: 100%;
      resize: none;
      border: 0;
      border-top: 1px solid var(--line);
      border-radius: 0;
      padding: 10px;
    }
    footer {
      position: fixed;
      bottom: 0;
      left: 0;
      right: 0;
      border-top: 1px solid var(--line);
      background: var(--panel);
      color: var(--muted);
      padding: 5px 10px;
      font-size: 12px;
      z-index: 10;
    }

    /* ---- context menu ---- */
    .ctx-menu {
      display: none;
      position: fixed;
      z-index: 100;
      min-width: 180px;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: 0 4px 16px rgba(0,0,0,.13);
      padding: 4px 0;
    }
    .ctx-menu.visible { display: block; }
    .ctx-menu .item {
      padding: 6px 12px;
      cursor: pointer;
      white-space: nowrap;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .ctx-menu .item:hover { background: #eaf4ff; }
    .ctx-menu .item.danger { color: var(--danger); }
    .ctx-menu .sep { height: 1px; background: var(--line); margin: 4px 0; }
    .ctx-menu .label {
      padding: 4px 12px 2px;
      font-size: 11px;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: .5px;
    }

    /* ---- modal ---- */
    .modal-overlay {
      display: none;
      position: fixed;
      inset: 0;
      z-index: 200;
      background: rgba(0,0,0,.25);
      justify-content: center;
      align-items: center;
    }
    .modal-overlay.visible { display: flex; }
    .modal {
      background: var(--panel);
      border-radius: 10px;
      box-shadow: 0 8px 32px rgba(0,0,0,.18);
      max-width: 520px;
      width: 90%;
      max-height: 80vh;
      display: grid;
      grid-template-rows: auto 1fr auto;
    }
    .modal h3 { margin: 0; padding: 14px 16px; border-bottom: 1px solid var(--line); font-size: 15px; }
    .modal .body { padding: 12px 16px; overflow: auto; }
    .modal .body ul { margin: 0; padding-left: 18px; }
    .modal .body li { margin-bottom: 4px; word-break: break-all; }
    .modal .actions { padding: 10px 16px; border-top: 1px solid var(--line); display: flex; gap: 6px; justify-content: flex-end; }

    /* ---- resolve panel ---- */
    .resolve-panel {
      display: none;
      padding: 8px;
      border-bottom: 1px solid var(--line);
      background: #fff8f5;
    }
    .resolve-panel.visible { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }

    /* ---- path settings ---- */
    .path-settings {
      display: none;
      padding: 8px 12px;
      background: var(--panel);
      border-bottom: 1px solid var(--line);
      gap: 8px;
      align-items: center;
    }
    .path-settings.visible { display: flex; }
    .path-settings input { flex: 1; }

    @media (max-width: 820px) {
      header { grid-template-columns: 1fr; }
      main { grid-template-columns: 1fr; height: auto; padding-bottom: 36px; }
      .left, .right { min-height: 420px; }
    }
  </style>
</head>
<body>
  <header>
    <h1>MiniSVN</h1>
    <select id="pathSelect" title="选择已配置的项目路径">
      <option value="">选择项目…</option>
    </select>
    <input id="workingCopy" placeholder="/path/to/svn-working-copy" list="workingCopyHistory">
    <datalist id="workingCopyHistory"></datalist>
    <button id="pathSettingsBtn" title="配置项目路径">⚙</button>
    <button id="statusBtn">Status</button>
    <button id="updateBtn" class="primary">Update</button>
    <button id="cleanupBtn" title="Clean up interrupted operations">Cleanup</button>
  </header>
  <div class="path-settings" id="pathSettings">
    <input id="pathListInput" placeholder="项目路径，多个以 ; 分隔，如 /path/a;/path/b">
    <button id="pathListSave">保存</button>
    <button id="pathListCancel">取消</button>
  </div>
  <main>
    <section class="left">
      <div class="bar" id="mainToolbar">
        <button id="diffBtn">Diff</button>
        <button id="logBtn">Log</button>
        <select id="logLimit" title="Log limit">
          <option value="50">最近 50 条</option>
          <option value="100">最近 100 条</option>
          <option value="">全部日志</option>
        </select>
        <button id="revertBtn" class="danger">Revert</button>
        <button id="addBtn" class="success">Add</button>
        <button id="deleteBtn" class="danger">Delete</button>
        <button id="ignoreBtn" class="warn">Ignore</button>
      </div>
      <div class="resolve-panel" id="resolvePanel">
        <span style="font-weight:600;color:var(--danger);margin-right:4px;">Conflicts:</span>
        <button id="resolveMineBtn" title="Keep local version">Use Local</button>
        <button id="resolveTheirsBtn" title="Accept repository version">Use Remote</button>
        <button id="resolveMarkBtn" title="Mark as resolved after manual editing">Mark Resolved</button>
      </div>
      <div class="status-list">
        <table>
          <thead><tr><th class="sortable" data-sort="status">Status<span class="sort-arrow"></span></th><th><input type="checkbox" id="selectAll" title="Select / Deselect all"></th><th class="sortable" data-sort="path">Path<span class="sort-arrow"></span></th></tr></thead>
          <tbody id="statusRows"></tbody>
        </table>
      </div>
    </section>
    <section class="right">
      <div class="output-title">
        <span id="outputTitle">Output</span>
        <div style="display:flex;gap:6px;align-items:center;">
          <button id="clearOutputBtn" style="display:none;font-size:12px;height:26px;" title="Clear output">Clear</button>
          <button id="resolveOutputBtn" style="display:none;font-size:12px;height:26px;" title="Resolve conflicts shown in output">Resolve Conflicts…</button>
        </div>
      </div>
      <pre id="output"></pre>
      <div class="bar">
        <button id="commitBtn" class="primary">Commit Selected</button>
      </div>
      <textarea id="commitMessage" placeholder="Commit message"></textarea>
    </section>
  </main>
  <footer id="footer">Ready</footer>

  <!-- context menu -->
  <div class="ctx-menu" id="ctxMenu">
    <div class="item" data-action="diff">Diff</div>
    <div class="item" data-action="log">Show Log</div>
    <div class="sep"></div>
    <div class="item" data-action="add">Add</div>
    <div class="item" data-action="delete">Delete</div>
    <div class="item" data-action="ignore">Ignore</div>
    <div class="sep"></div>
    <div class="label">Resolve</div>
    <div class="item" data-action="resolve-mine">Use Local (mine-full)</div>
    <div class="item" data-action="resolve-theirs">Use Remote (theirs-full)</div>
    <div class="item" data-action="resolve-mark">Mark Resolved (working)</div>
    <div class="sep"></div>
    <div class="item danger" data-action="revert">Revert</div>
  </div>

  <!-- resolve modal -->
  <div class="modal-overlay" id="resolveModalOverlay">
    <div class="modal">
      <h3>Resolve Conflicts</h3>
      <div class="body">
        <p>How would you like to resolve the following conflicted files?</p>
        <ul id="resolveFileList"></ul>
      </div>
      <div class="actions">
        <button id="resolveModalMine">Use Local (mine-full)</button>
        <button id="resolveModalTheirs">Use Remote (theirs-full)</button>
        <button id="resolveModalMark">Mark Resolved</button>
        <button id="resolveModalCancel">Cancel</button>
      </div>
    </div>
  </div>

  <script>
    const workingCopy = document.querySelector("#workingCopy");
    const rows = document.querySelector("#statusRows");
    const output = document.querySelector("#output");
    const outputTitle = document.querySelector("#outputTitle");
    const footer = document.querySelector("#footer");
    const commitMessage = document.querySelector("#commitMessage");
    const ctxMenu = document.querySelector("#ctxMenu");
    const resolvePanel = document.querySelector("#resolvePanel");
    const resolveOutputBtn = document.querySelector("#resolveOutputBtn");
    const resolveModalOverlay = document.querySelector("#resolveModalOverlay");
    const resolveFileList = document.querySelector("#resolveFileList");
    let selected = new Set();
    let statusEntries = new Map(); // path -> entry
    let ctxTargetPath = "";
    let sortColumn = "status";
    let sortAsc = true;

    workingCopy.value = localStorage.getItem("minisvnWorkingCopy") || "";
    loadPathHistory();

    // ---- path settings ----
    function loadPathHistory() {
      var raw = localStorage.getItem("minisvnWorkingCopyPaths") || "";
      var paths = raw.split(";").map(function(s) { return s.trim(); }).filter(Boolean);
      var datalist = document.querySelector("#workingCopyHistory");
      datalist.innerHTML = "";
      var select = document.querySelector("#pathSelect");
      // keep placeholder option, remove the rest
      while (select.options.length > 1) select.remove(1);
      for (var i = 0; i < paths.length; i++) {
        var opt = document.createElement("option");
        opt.value = paths[i];
        datalist.appendChild(opt);
        var selOpt = document.createElement("option");
        selOpt.value = paths[i];
        selOpt.textContent = paths[i];
        select.appendChild(selOpt);
      }
    }

    var pathSelect = document.querySelector("#pathSelect");
    pathSelect.addEventListener("change", function() {
      if (this.value) {
        workingCopy.value = this.value;
        this.selectedIndex = 0;
        localStorage.setItem("minisvnWorkingCopy", this.value);
        refreshStatus();
      }
    });

    var pathSettingsBtn = document.querySelector("#pathSettingsBtn");
    var pathSettings = document.querySelector("#pathSettings");
    var pathListInput = document.querySelector("#pathListInput");

    pathSettingsBtn.addEventListener("click", function() {
      var isVisible = pathSettings.classList.toggle("visible");
      if (isVisible) {
        pathListInput.value = localStorage.getItem("minisvnWorkingCopyPaths") || "";
        pathListInput.focus();
      }
    });

    document.querySelector("#pathListSave").addEventListener("click", function() {
      var value = pathListInput.value.trim();
      localStorage.setItem("minisvnWorkingCopyPaths", value);
      loadPathHistory();
      pathSettings.classList.remove("visible");
    });

    document.querySelector("#pathListCancel").addEventListener("click", function() {
      pathSettings.classList.remove("visible");
    });

    // close path settings on Escape
    pathListInput.addEventListener("keydown", function(evt) {
      if (evt.key === "Escape") pathSettings.classList.remove("visible");
    });

    function setBusy(text) {
      footer.textContent = text;
      document.querySelectorAll("button").forEach(function(b) { b.disabled = true; });
    }

    function setReady(text) {
      footer.textContent = text;
      document.querySelectorAll("button").forEach(function(b) { b.disabled = false; });
    }

    function appendOutput(text, label) {
      if (output.textContent) {
        output.textContent += "\n" + "═".repeat(60) + "\n  " + label + "\n" + "═".repeat(60) + "\n\n";
      }
      output.textContent += text;
      output.scrollTop = output.scrollHeight;
      document.querySelector("#clearOutputBtn").style.display = "";
    }

    function getWorkingCopy() {
      var value = workingCopy.value.trim();
      localStorage.setItem("minisvnWorkingCopy", value);
      return value || ".";
    }

    function selectedPaths() {
      return Array.from(selected);
    }

    function getSelectedStatuses() {
      return selectedPaths().map(function(p) { return statusEntries.get(p); }).filter(Boolean);
    }

    function hasStatus(letter) {
      return getSelectedStatuses().some(function(e) { return e.code.indexOf(letter) >= 0; });
    }

    function allStatus(letter) {
      var list = getSelectedStatuses();
      return list.length > 0 && list.every(function(e) { return e.code.indexOf(letter) >= 0; });
    }

    async function request(path, options) {
      options = options || {};
      var response = await fetch(path, options);
      var payload = await response.json();
      if (!response.ok || payload.error) throw new Error(payload.error || "Request failed");
      return payload;
    }

    function statusClass(code) {
      if (code.indexOf("C") >= 0) return "s-conflicted";
      if (code.indexOf("M") >= 0) return "s-modified";
      if (code.indexOf("A") >= 0) return "s-added";
      if (code.indexOf("D") >= 0) return "s-deleted";
      if (code.indexOf("?") >= 0) return "s-unversioned";
      if (code.indexOf("!") >= 0) return "s-missing";
      if (code.indexOf("~") >= 0) return "s-replaced";
      return "";
    }

    function statusSortOrder(code) {
      var c = (code || "").trim();
      if (c.indexOf("C") >= 0) return 0;
      if (c.indexOf("M") >= 0) return 1;
      if (c.indexOf("A") >= 0) return 2;
      if (c.indexOf("D") >= 0) return 3;
      if (c.indexOf("!") >= 0) return 4;
      if (c.indexOf("~") >= 0) return 5;
      if (c.indexOf("?") >= 0) return 6;
      return 7;
    }

    function sortEntries(entries) {
      return entries.slice().sort(function(a, b) {
        var cmp;
        if (sortColumn === "status") {
          cmp = statusSortOrder(a.code) - statusSortOrder(b.code);
          if (cmp === 0) cmp = a.path.localeCompare(b.path);
        } else {
          cmp = a.path.localeCompare(b.path);
          if (cmp === 0) cmp = statusSortOrder(a.code) - statusSortOrder(b.code);
        }
        return sortAsc ? cmp : -cmp;
      });
    }

    function updateSortArrows() {
      var headers = document.querySelectorAll("th.sortable");
      for (var i = 0; i < headers.length; i++) {
        var arrow = headers[i].querySelector(".sort-arrow");
        if (headers[i].dataset.sort === sortColumn) {
          arrow.textContent = sortAsc ? "▲" : "▼";
        } else {
          arrow.textContent = "";
        }
      }
    }

    async function refreshStatus() {
      setBusy("Loading status...");
      try {
        var query = new URLSearchParams({ working_copy: getWorkingCopy() });
        var payload = await request("/api/status?" + query);
        selected = new Set();
        statusEntries = new Map();
        rows.innerHTML = "";
        var entries = sortEntries(payload.entries);
        updateSortArrows();
        for (var i = 0; i < entries.length; i++) {
          var entry = entries[i];
          statusEntries.set(entry.path, entry);
          var row = document.createElement("tr");
          row.dataset.path = entry.path;
          row.dataset.index = String(i);
          var cls = statusClass(entry.code);
          if (cls === "s-conflicted") row.classList.add("conflicted");
          row.innerHTML = '<td class="status ' + cls + '">' + escapeHtml(entry.code) + '</td><td><input type="checkbox" class="row-check"></td><td title="' + escapeHtml(entry.path) + '">' + escapeHtml(entry.path) + '</td>';
          row.addEventListener("click", function(evt) {
            if (evt.target.tagName === "INPUT") return; // let checkbox handle itself
            if (!evt.metaKey && !evt.shiftKey && !evt.ctrlKey) selected = new Set();
            var p = this.dataset.path;
            if (selected.has(p)) selected.delete(p); else selected.add(p);
            renderSelection();
          });
          row.addEventListener("contextmenu", function(evt) {
            evt.preventDefault();
            ctxTargetPath = this.dataset.path;
            if (!selected.has(ctxTargetPath)) {
              if (!evt.metaKey && !evt.shiftKey && !evt.ctrlKey) selected = new Set();
              selected.add(ctxTargetPath);
              renderSelection();
            }
            showContextMenu(evt.clientX, evt.clientY);
          });
          row.addEventListener("dblclick", showDiff);
          rows.appendChild(row);

          // checkbox handler
          var cb = row.querySelector(".row-check");
          cb.addEventListener("change", function() {
            var p = this.closest("tr").dataset.path;
            if (this.checked) selected.add(p); else selected.delete(p);
            renderSelection();
          });
        }
        outputTitle.textContent = "Output";
        var statusText = payload.entries.length ? "" : "Working copy clean.\n";
        if (statusText) appendOutput(statusText, "Status");
        setReady(payload.entries.length + " changed paths");
        updateResolvePanel();
        resolveOutputBtn.style.display = "none";
      } catch (error) {
        setReady("Error");
        output.textContent = error.message;
      }
    }

    function renderSelection() {
      var allCbs = rows.querySelectorAll(".row-check");
      var total = allCbs.length;
      var checked = 0;
      for (var i = 0; i < allCbs.length; i++) {
        var row = allCbs[i].closest("tr");
        var p = row.dataset.path;
        var isSel = selected.has(p);
        allCbs[i].checked = isSel;
        row.classList.toggle("selected", isSel);
        if (isSel) checked++;
      }
      var selectAll = document.querySelector("#selectAll");
      if (selectAll) {
        selectAll.checked = total > 0 && checked === total;
        selectAll.indeterminate = checked > 0 && checked < total;
      }
      setReady(selected.size ? "Selected " + selected.size + " path(s)" : "Ready");
      updateResolvePanel();
    }

    function updateResolvePanel() {
      var hasConflict = hasStatus("C");
      resolvePanel.classList.toggle("visible", hasConflict);
      if (!hasConflict) resolveOutputBtn.style.display = "none";
    }

    // ---- context menu ----
    function showContextMenu(x, y) {
      ctxMenu.classList.add("visible");
      ctxMenu.style.left = Math.min(x, window.innerWidth - 200) + "px";
      ctxMenu.style.top = Math.min(y, window.innerHeight - 300) + "px";
    }

    function hideContextMenu() {
      ctxMenu.classList.remove("visible");
    }

    document.addEventListener("click", function(evt) {
      if (!ctxMenu.contains(evt.target)) hideContextMenu();
    });
    document.addEventListener("keydown", function(evt) {
      if (evt.key === "Escape") hideContextMenu();
    });

    ctxMenu.querySelectorAll(".item").forEach(function(item) {
      item.addEventListener("click", function() {
        hideContextMenu();
        var action = this.dataset.action;
        if (action === "diff") showDiff();
        else if (action === "log") showLog();
        else if (action === "add") runAction("Add", { paths: selectedPaths() }, true);
        else if (action === "delete") handleDelete();
        else if (action === "ignore") runAction("Ignore", { paths: selectedPaths() }, true);
        else if (action === "revert") handleRevert();
        else if (action === "resolve-mine") runAction("Resolve", { paths: selectedPaths(), accept: "mine-full" }, true);
        else if (action === "resolve-theirs") runAction("Resolve", { paths: selectedPaths(), accept: "theirs-full" }, true);
        else if (action === "resolve-mark") runAction("Resolve", { paths: selectedPaths(), accept: "working" }, true);
      });
    });

    // ---- actions ----
    async function runAction(name, body, refreshAfter) {
      setBusy(name + "...");
      try {
        var payload = await request("/api/" + name.toLowerCase(), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(Object.assign({ working_copy: getWorkingCopy() }, body))
        });
        outputTitle.textContent = name;
        appendOutput(payload.output || "Done.\n", name);
        setReady("Done");
        if (refreshAfter) await refreshStatus();
      } catch (error) {
        setReady("Error");
        output.textContent = error.message;
      }
    }

    async function handleDelete() {
      var paths = selectedPaths();
      if (!paths.length) return setReady("Select at least one path");
      var unversioned = allStatus("?");
      var label = unversioned ? "Delete from disk (unversioned)" : "Delete (svn)";
      if (!confirm("Are you sure you want to delete " + paths.length + " path(s)?")) return;
      if (unversioned) {
        await runAction("Delete-local", { paths: paths }, true);
      } else {
        await runAction("Remove", { paths: paths }, true);
      }
    }

    function handleRevert() {
      var paths = selectedPaths();
      if (!paths.length) return setReady("Select at least one path to revert");
      if (confirm("Revert selected paths? Local changes will be discarded.")) {
        runAction("Revert", { paths: paths }, true);
      }
    }

    async function showDiff() {
      var query = new URLSearchParams({ working_copy: getWorkingCopy() });
      var paths = selectedPaths();
      for (var i = 0; i < paths.length; i++) query.append("path", paths[i]);
      setBusy("Loading diff...");
      try {
        var payload = await request("/api/diff?" + query);
        outputTitle.textContent = "Diff";
        appendOutput(payload.output || "No diff.\n", "Diff");
        setReady("Done");
      } catch (error) {
        setReady("Error");
        output.textContent = error.message;
      }
    }

    async function showLog() {
      var logLimitVal = document.querySelector("#logLimit").value;
      var query = new URLSearchParams({ working_copy: getWorkingCopy() });
      if (logLimitVal) query.append("limit", logLimitVal);
      var paths = selectedPaths();
      for (var i = 0; i < paths.length; i++) query.append("path", paths[i]);
      setBusy("Loading log...");
      try {
        var payload = await request("/api/log?" + query);
        outputTitle.textContent = "Log";
        appendOutput(payload.output || "No log output.\n", "Log");
        setReady("Done");
      } catch (error) {
        setReady("Error");
        output.textContent = error.message;
      }
    }

    // ---- resolve modal ----
    function showResolveModal() {
      var conflicted = getSelectedStatuses().filter(function(e) { return e.code.indexOf("C") >= 0; });
      if (!conflicted.length) return setReady("No conflicted files selected");
      resolveFileList.innerHTML = "";
      for (var i = 0; i < conflicted.length; i++) {
        var li = document.createElement("li");
        li.textContent = conflicted[i].path;
        resolveFileList.appendChild(li);
      }
      resolveModalOverlay.classList.add("visible");
    }

    function hideResolveModal() {
      resolveModalOverlay.classList.remove("visible");
    }

    resolveModalOverlay.addEventListener("click", function(evt) {
      if (evt.target === resolveModalOverlay) hideResolveModal();
    });

    document.querySelector("#resolveModalCancel").addEventListener("click", hideResolveModal);
    document.querySelector("#resolveModalMine").addEventListener("click", function() {
      hideResolveModal();
      runAction("Resolve", { paths: selectedPaths(), accept: "mine-full" }, true);
    });
    document.querySelector("#resolveModalTheirs").addEventListener("click", function() {
      hideResolveModal();
      runAction("Resolve", { paths: selectedPaths(), accept: "theirs-full" }, true);
    });
    document.querySelector("#resolveModalMark").addEventListener("click", function() {
      hideResolveModal();
      runAction("Resolve", { paths: selectedPaths(), accept: "working" }, true);
    });

    // ---- resolve output button ----
    resolveOutputBtn.addEventListener("click", showResolveModal);

    // ---- after update, detect conflicts ----
    var origRunAction = runAction;
    runAction = function(name, body, refreshAfter) {
      if (name === "Update") {
        return runUpdateWithConflictDetection(body, refreshAfter);
      }
      return origRunAction(name, body, refreshAfter);
    };

    async function runUpdateWithConflictDetection(body, refreshAfter) {
      setBusy("Update...");
      try {
        var payload = await request("/api/update", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(Object.assign({ working_copy: getWorkingCopy() }, body))
        });
        outputTitle.textContent = "Update";
        var out = payload.output || "";
        appendOutput(out || "Done.\n", "Update");
        setReady("Done");

        if (refreshAfter) await refreshStatus();

        // detect conflicts from update output: lines starting with "C "
        var conflictLines = out.split("\n").filter(function(l) { return /^C\s+/.test(l); });
        if (conflictLines.length > 0) {
          outputTitle.innerHTML = '<span>Update <span style="color:var(--danger);">(' + conflictLines.length + ' conflict(s))</span></span>';
          resolveOutputBtn.style.display = "inline-flex";
          setReady("Update completed with " + conflictLines.length + " conflict(s) — resolve them below");
        }
      } catch (error) {
        setReady("Error");
        output.textContent = error.message;
      }
    }

    function escapeHtml(value) {
      return String(value).replace(/[&<>"']/g, function(char) {
        return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;" }[char];
      });
    }

    // ---- button bindings ----
    document.querySelector("#clearOutputBtn").addEventListener("click", function() {
      output.textContent = "";
      this.style.display = "none";
    });
    document.querySelector("#statusBtn").addEventListener("click", refreshStatus);
    document.querySelector("#updateBtn").addEventListener("click", function() { runAction("Update", {}, true); });
    document.querySelector("#cleanupBtn").addEventListener("click", function() { runAction("Cleanup", {}, true); });
    document.querySelector("#diffBtn").addEventListener("click", showDiff);
    document.querySelector("#logBtn").addEventListener("click", showLog);
    document.querySelector("#revertBtn").addEventListener("click", handleRevert);
    document.querySelector("#addBtn").addEventListener("click", function() {
      var paths = selectedPaths();
      if (!paths.length) return setReady("Select at least one path to add");
      runAction("Add", { paths: paths }, true);
    });
    document.querySelector("#deleteBtn").addEventListener("click", handleDelete);
    document.querySelector("#ignoreBtn").addEventListener("click", function() {
      var paths = selectedPaths();
      if (!paths.length) return setReady("Select at least one path to ignore");
      runAction("Ignore", { paths: paths }, true);
    });
    document.querySelector("#resolveMineBtn").addEventListener("click", function() {
      runAction("Resolve", { paths: selectedPaths(), accept: "mine-full" }, true);
    });
    document.querySelector("#resolveTheirsBtn").addEventListener("click", function() {
      runAction("Resolve", { paths: selectedPaths(), accept: "theirs-full" }, true);
    });
    document.querySelector("#resolveMarkBtn").addEventListener("click", function() {
      runAction("Resolve", { paths: selectedPaths(), accept: "working" }, true);
    });
    document.querySelector("#commitBtn").addEventListener("click", function() {
      var message = commitMessage.value.trim();
      if (!message) return setReady("Enter a commit message first");
      runAction("Commit", { message: message, paths: selectedPaths() }, true).then(function() { commitMessage.value = ""; });
    });

    // ---- sortable column headers ----
    document.querySelectorAll("th.sortable").forEach(function(th) {
      th.addEventListener("click", function() {
        var col = this.dataset.sort;
        if (sortColumn === col) {
          sortAsc = !sortAsc;
        } else {
          sortColumn = col;
          sortAsc = true;
        }
        updateSortArrows();
        // re-render sorted
        var entries = sortEntries(Array.from(statusEntries.values()));
        rows.innerHTML = "";
        for (var i = 0; i < entries.length; i++) {
          var entry = entries[i];
          var row = document.createElement("tr");
          row.dataset.path = entry.path;
          row.dataset.index = String(i);
          var cls = statusClass(entry.code);
          if (cls === "s-conflicted") row.classList.add("conflicted");
          var isSel = selected.has(entry.path);
          if (isSel) row.classList.add("selected");
          row.innerHTML = '<td class="status ' + cls + '">' + escapeHtml(entry.code) + '</td><td><input type="checkbox" class="row-check"' + (isSel ? ' checked' : '') + '></td><td title="' + escapeHtml(entry.path) + '">' + escapeHtml(entry.path) + '</td>';
          row.addEventListener("click", function(evt) {
            if (evt.target.tagName === "INPUT") return;
            if (!evt.metaKey && !evt.shiftKey && !evt.ctrlKey) selected = new Set();
            var p = this.dataset.path;
            if (selected.has(p)) selected.delete(p); else selected.add(p);
            renderSelection();
          });
          row.addEventListener("contextmenu", function(evt) {
            evt.preventDefault();
            ctxTargetPath = this.dataset.path;
            if (!selected.has(ctxTargetPath)) {
              if (!evt.metaKey && !evt.shiftKey && !evt.ctrlKey) selected = new Set();
              selected.add(ctxTargetPath);
              renderSelection();
            }
            showContextMenu(evt.clientX, evt.clientY);
          });
          row.addEventListener("dblclick", showDiff);
          rows.appendChild(row);
          var cb = row.querySelector(".row-check");
          cb.addEventListener("change", function() {
            var p = this.closest("tr").dataset.path;
            if (this.checked) selected.add(p); else selected.delete(p);
            renderSelection();
          });
        }
        updateSortArrows();
      });
    });

    // ---- select all / deselect all ----
    document.querySelector("#selectAll").addEventListener("change", function() {
      if (this.checked) {
        var allCbs = rows.querySelectorAll(".row-check");
        for (var i = 0; i < allCbs.length; i++) {
          var p = allCbs[i].closest("tr").dataset.path;
          selected.add(p);
        }
      } else {
        selected = new Set();
      }
      renderSelection();
    });
  </script>
</body>
</html>
"""


class MiniSVNHandler(BaseHTTPRequestHandler):
    server_version = "MiniSVN/0.1"

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self._send_html(HTML)
            return
        if parsed.path == "/api/status":
            query = parse_qs(parsed.query)
            client = self._client_from_query(query)
            entries = client.status_entries(query.get("path", []))
            self._send_json({"entries": [entry.__dict__ for entry in entries]})
            return
        if parsed.path == "/api/diff":
            query = parse_qs(parsed.query)
            result = self._client_from_query(query).diff(query.get("path") or None)
            self._send_result(result)
            return
        if parsed.path == "/api/log":
            query = parse_qs(parsed.query)
            limit_str = query.get("limit", ["50"])[0]
            limit = int(limit_str) if limit_str else None
            result = self._client_from_query(query).log(query.get("path") or None, limit=limit)
            self._send_result(result)
            return
        self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        try:
            payload = self._read_json()
            client = SVNClient(Path(payload.get("working_copy") or ".").expanduser())
            paths = payload.get("paths") or None
            if self.path == "/api/update":
                self._send_result(client.update())
            elif self.path == "/api/commit":
                message = str(payload.get("message") or "").strip()
                if not message:
                    raise MiniSVNError("Commit message is required")
                self._send_result(client.commit(message, paths))
            elif self.path == "/api/revert":
                if not paths:
                    raise MiniSVNError("Select at least one path to revert")
                self._send_result(client.revert(paths))
            elif self.path == "/api/add":
                if not paths:
                    raise MiniSVNError("Select at least one path to add")
                self._send_result(client.add(paths))
            elif self.path == "/api/remove":
                if not paths:
                    raise MiniSVNError("Select at least one path to remove")
                force = bool(payload.get("force", False))
                self._send_result(client.remove(paths, force))
            elif self.path == "/api/ignore":
                if not paths:
                    raise MiniSVNError("Select at least one path to ignore")
                self._send_result(client.ignore(paths))
            elif self.path == "/api/resolve":
                if not paths:
                    raise MiniSVNError("Select at least one path to resolve")
                accept = str(payload.get("accept") or "working")
                self._send_result(client.resolve(paths, accept))
            elif self.path == "/api/delete-local":
                if not paths:
                    raise MiniSVNError("Select at least one path to delete")
                self._send_result(client.delete_local(paths))
            elif self.path == "/api/cleanup":
                self._send_result(client.cleanup())
            else:
                self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
        except MiniSVNError as exc:
            self._send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except Exception as exc:  # pragma: no cover - defensive server boundary
            self._send_json({"error": f"Unexpected error: {exc}"}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def log_message(self, format: str, *args: object) -> None:
        return

    def _client_from_query(self, query: dict[str, list[str]]) -> SVNClient:
        return SVNClient(Path(query.get("working_copy", ["."])[0]).expanduser())

    def _read_json(self) -> dict:
        size = int(self.headers.get("Content-Length", "0"))
        if size == 0:
            return {}
        return json.loads(self.rfile.read(size).decode("utf-8"))

    def _send_result(self, result: CommandResult) -> None:
        self._send_json({"output": result.stdout or result.stderr, "returncode": result.returncode})

    def _send_html(self, text: str) -> None:
        data = text.encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def run_server(host: str, port: int, open_browser: bool) -> int:
    server = ThreadingHTTPServer((host, port), MiniSVNHandler)
    url = f"http://{server.server_address[0]}:{server.server_address[1]}/"
    print(f"MiniSVN GUI: {url}")
    if open_browser:
        threading.Timer(0.2, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nMiniSVN stopped.")
    finally:
        server.server_close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Start the MiniSVN graphical web interface.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-open", action="store_true", help="print the URL without opening a browser")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return run_server(args.host, args.port, open_browser=not args.no_open)


if __name__ == "__main__":
    raise SystemExit(main())
