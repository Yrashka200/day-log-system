const state = {
  day: new Date().toISOString().slice(0, 10),
  log: null,
};

const MOODS = {
  "😢 Terrible": "😢 Terrible",
  "😕 Bad": "😕 Bad",
  "😐 Okay": "😐 Okay",
  "🙂 Good": "🙂 Good",
  "😄 Amazing": "😄 Amazing",
};

const PRIO_ICONS = { low: "🟢", medium: "🟡", high: "🔴" };

// ---------- helpers ----------
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  Object.entries(props).forEach(([k, v]) => {
    if (k === "class") node.className = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else if (v !== undefined && v !== null) node.setAttribute(k, v);
  });
  children.flat().forEach(c => {
    if (c == null) return;
    node.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
  });
  return node;
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }));
    throw new Error(err.error || "Request failed");
  }
  return res.json();
}

function toast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => t.classList.remove("show"), 2200);
}

function tagsToStr(tags) {
  return (tags || []).map(t => "#" + t).join(" ");
}

// ---------- rendering ----------
function renderMood() {
  const row = document.getElementById("moodRow");
  row.innerHTML = "";
  Object.keys(MOODS).forEach(label => {
    const btn = el("button", { class: "mood-btn" + (state.log.mood === label ? " active" : "") }, label);
    btn.addEventListener("click", async () => {
      state.log = await api(`/api/log/${state.day}/mood`, {
        method: "POST",
        body: JSON.stringify({ mood: label }),
      });
      renderMood();
      toast("Mood saved");
    });
    row.appendChild(btn);
  });
}

function renderList(containerId, items, kind) {
  const ul = document.getElementById(containerId);
  ul.innerHTML = "";
  if (!items.length) {
    ul.appendChild(el("li", { class: "meta" }, "Nothing here yet."));
    return;
  }
  items.forEach((item, i) => {
    const text = typeof item === "string" ? item : item.text;
    const tags = typeof item === "string" ? [] : item.tags || [];
    const prio = typeof item === "string" ? "medium" : item.priority || "medium";
    const minutes = typeof item === "string" ? 0 : item.time_spent || 0;

    const li = el("li", { class: `prio-${prio}` },
      el("span", { class: "text" },
        `${kind === "plans" ? "🎯 " : ""}${text}`,
        tags.length ? el("span", { class: "tag" }, " " + tagsToStr(tags)) : null,
      ),
      minutes ? el("span", { class: "meta" }, `⏱️ ${minutes}m`) : null,
      kind === "plans"
        ? el("button", {
            class: "done-btn",
            title: "Complete & move to entries",
            onclick: async () => {
              state.log = await api(`/api/log/${state.day}/complete-plan-${i + 1}`, { method: "POST", body: "{}" });
              renderAll();
              toast("Plan completed 🎉");
            },
          }, "✅")
        : null,
      el("button", {
        class: "del",
        title: "Delete",
        onclick: async () => {
          if (!confirm("Delete this item?")) return;
          state.log = await api(`/api/log/${state.day}/${kind}/${i + 1}`, { method: "DELETE" });
          renderAll();
        },
      }, "✕"),
    );
    ul.appendChild(li);
  });
}

function renderHabits() {
  const ul = document.getElementById("habitsList");
  ul.innerHTML = "";
  const habits = state.log.habits || {};
  const names = Object.keys(habits);
  if (!names.length) {
    ul.appendChild(el("li", { class: "meta" }, "No habits yet — add one above."));
    return;
  }
  names.forEach(name => {
    const done = habits[name];
    const li = el("li", {},
      el("span", { class: "text" }, `${done ? "✅" : "⬜"} ${name}`),
      el("button", {
        class: "del",
        title: "Remove",
        onclick: async () => {
          delete habits[name];
          state.log.habits = habits;
          await api(`/api/log/${state.day}/habit`, {
            method: "POST",
            body: JSON.stringify({ name }),
          });
          state.log = await api(`/api/log/${state.day}`);
          renderHabits();
        },
      }, "✕"),
    );
    li.style.cursor = "pointer";
    li.addEventListener("click", async (e) => {
      if (e.target.tagName === "BUTTON") return;
      state.log = await api(`/api/log/${state.day}/habit`, {
        method: "POST",
        body: JSON.stringify({ name }),
      });
      renderHabits();
    });
    ul.appendChild(li);
  });
}

function renderWeekly(data) {
  const chart = document.getElementById("weeklyChart");
  chart.innerHTML = "";
  const max = Math.max(1, ...data.days.map(d => d.entries));
  data.days.slice().reverse().forEach(d => {
    const height = Math.round((d.entries / max) * 100);
    const wrap = el("div", { class: "bar-wrap" },
      el("div", { class: "bar", style: `height:${height}%`, title: `${d.entries} entries · ${d.minutes} min` }),
      el("div", { class: "label" }, d.date.slice(5)),
    );
    chart.appendChild(wrap);
  });
}

function renderAll() {
  renderMood();
  renderList("entriesList", state.log.entries, "entries");
  renderList("notesList", state.log.notes, "notes");
  renderList("plansList", state.log.plans, "plans");
  renderHabits();
}

// ---------- data loading ----------
async function loadDay(day) {
  state.day = day;
  document.getElementById("dayPicker").value = day;
  state.log = await api(`/api/log/${day}`);
  renderAll();
  const weekly = await api("/api/stats/weekly");
  renderWeekly(weekly);
}

function shiftDay(delta) {
  const d = new Date(state.day + "T00:00:00");
  d.setDate(d.getDate() + delta);
  loadDay(d.toISOString().slice(0, 10));
}

// ---------- form handlers ----------
function wireForms() {
  document.getElementById("entryForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = document.getElementById("entryText").value.trim();
    if (!text) return;
    const tags = document.getElementById("entryTags").value;
    const priority = document.getElementById("entryPriority").value;
    const time_spent = parseInt(document.getElementById("entryTime").value || "0", 10);
    state.log = await api(`/api/log/${state.day}/entry`, {
      method: "POST",
      body: JSON.stringify({ text, tags, priority, time_spent }),
    });
    e.target.reset();
    renderAll();
    toast("Entry added ✅");
  });

  document.getElementById("noteForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = document.getElementById("noteText").value.trim();
    if (!text) return;
    state.log = await api(`/api/log/${state.day}/note`, {
      method: "POST",
      body: JSON.stringify({ text }),
    });
    e.target.reset();
    renderAll();
  });

  document.getElementById("planForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = document.getElementById("planText").value.trim();
    if (!text) return;
    const tags = document.getElementById("planTags").value;
    const priority = document.getElementById("planPriority").value;
    state.log = await api(`/api/log/${state.day}/plan`, {
      method: "POST",
      body: JSON.stringify({ text, tags, priority }),
    });
    e.target.reset();
    renderAll();
  });

  document.getElementById("habitForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = document.getElementById("habitName").value.trim().toLowerCase();
    if (!name) return;
    state.log = await api(`/api/log/${state.day}/habit`, {
      method: "POST",
      body: JSON.stringify({ name }),
    });
    e.target.reset();
    renderHabits();
  });

  document.getElementById("dayPicker").addEventListener("change", (e) => {
    if (e.target.value) loadDay(e.target.value);
  });
  document.getElementById("prevDay").addEventListener("click", () => shiftDay(-1));
  document.getElementById("nextDay").addEventListener("click", () => shiftDay(1));
  document.getElementById("todayBtn").addEventListener("click", () => {
    loadDay(new Date().toISOString().slice(0, 10));
  });
}

// ---------- boot ----------
wireForms();
loadDay(state.day).catch(err => toast("Load error: " + err.message));
