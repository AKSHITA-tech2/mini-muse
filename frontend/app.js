const $ = (id) => document.getElementById(id);
const log = $("log");
const chat = document.querySelector(".chat");

// Text always goes in as textContent, so a reply can never run as code.
function make(tag, className = "", text = "") {
  const el = document.createElement(tag);
  el.className = className;
  el.textContent = text;
  return el;
}

function button(text, onclick, className = "") {
  const el = make("button", className, text);
  el.type = "button";
  el.onclick = onclick;
  return el;
}

function add(el) {
  chat.classList.add("talking");
  log.append(el);
  log.scrollTop = log.scrollHeight;
  return el;
}

async function api(method, path, body) {
  let answer;
  try {
    answer = await fetch(path, {
      method,
      headers: { "Content-Type": "application/json" },
      body: body && JSON.stringify(body),
    });
  } catch {
    throw new Error("Can't reach Mini Muse. Check that uvicorn is still running in the terminal.");
  }
  const data = await answer.json().catch(() => ({}));
  if (!answer.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : "Something went wrong. Look in the terminal for the error.");
  }
  return data;
}

// conversation

function busy(on) {
  document.querySelectorAll("#composer button, #starters button").forEach((b) => (b.disabled = on));
}

// Ask the server for something slow, with a "Thinking" line while we wait.
async function ask(path, body) {
  busy(true);
  const waiting = add(make("p", "said note", "Thinking…"));
  try {
    const result = await api("POST", path, body);
    waiting.remove();
    show(result);
  } catch (error) {
    waiting.remove();
    add(make("p", "said note", error.message));
  }
  busy(false);
  refresh().catch(() => {});
}

function send(text) {
  text = text.trim();
  if (!text || $("composer").querySelector("button").disabled) return;
  $("message").value = "";
  $("message").style.height = "";
  add(make("p", "said mine", text));
  ask("/chat", { message: text });
}

function show(result) {
  if (result.approval) return showCard(result.approval);
  if (result.forgot) {
    log.replaceChildren();
    add(make("p", "said note", "Chat cleared, because it could still mention what you asked me to forget."));
    showSimilar(result.similar);
  }
  add(make("p", result.crisis ? "said crisis" : "said muse", result.reply));
  if (result.receipts.length) add(receipt(result.receipts));
}

function receipt(items) {
  const used = items.filter((i) => i.used).length;
  const box = make("details", "receipt");
  box.open = used > 0;
  box.append(make("summary", "", `Looked at ${items.length}, used ${used}`));
  const list = make("ul");
  for (const item of items) {
    const row = make("li", item.used ? "used" : "");
    row.append(make("span", "", item.text), make("span", "", item.used ? "Used" : "Looked at"));
    list.append(row);
  }
  box.append(list);
  return box;
}

function showCard({ id, items }) {
  const card = make("div", "card");
  const list = make("ul");
  items.forEach((text) => list.append(make("li", "", text)));
  const buttons = make("div", "buttons");
  const decide = (allow) => {
    buttons.replaceWith(make("p", "", allow ? "You allowed this." : "You didn't allow this."));
    card.classList.add("done");
    ask("/decide", { id, allow });
  };
  buttons.append(button("Allow", () => decide(true), "allow"), button("Don't allow", () => decide(false)));
  card.append(make("p", "", "Is this okay?"), list, buttons);
  add(card);
}

// side panel

function niceDate(due) {
  const day = new Date(due + "T00:00");
  return isNaN(day) ? due : day.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" });
}

function fill(list, items, emptyText, row) {
  list.replaceChildren(...items.map(row));
  if (!items.length) list.append(make("li", "empty", emptyText));
}

function memoryRow(memory) {
  const row = make("li", "", memory.text);
  const edit = () => {
    const input = make("input");
    input.value = memory.text;
    input.maxLength = 300;
    input.setAttribute("aria-label", "Correct this memory");
    const save = async () => {
      if (input.value.trim()) await panel(() => api("PUT", `/memories/${memory.id}`, { text: input.value.trim() }));
    };
    input.onkeydown = (e) => e.key === "Enter" && save();
    row.replaceChildren(input, button("Save", save), button("Cancel", () => refresh()));
    input.focus();
  };
  const forget = () => {
    row.append(make("small", "", "This also clears the saved chat."));
    row.querySelectorAll("button").forEach((b) => b.remove());
    row.append(
      button("Yes, forget it", () => panel(async () => {
        const { similar } = await api("DELETE", `/memories/${memory.id}`);
        log.replaceChildren();
        chat.classList.remove("talking");
        showSimilar(similar);
      })),
      button("Keep it", () => refresh()),
    );
  };
  row.append(make("small", "", "Saved " + niceDate(memory.saved_at.slice(0, 10))), button("Correct", edit), button("Forget", forget));
  return row;
}

async function panel(work) {
  try {
    await work();
  } catch (error) {
    add(make("p", "said note", error.message));
  }
  refresh().catch(() => {});
}

function showSimilar(items) {
  const box = $("similar");
  box.hidden = false;
  box.replaceChildren(make("strong", "", items.length ? "Forgotten. These look similar and are still saved:" : "Forgotten. Nothing similar is left."));
  const list = make("ul");
  items.forEach((text) => list.append(make("li", "", text)));
  if (items.length) box.append(list);
}

async function refresh() {
  const state = await api("GET", "/state");
  $("greeting").textContent = state.name ? `Hello, ${state.name}.` : "Hello.";
  $("name-form").hidden = !!state.name;
  $("question").hidden = $("starters").hidden = $("composer").hidden = !state.name;
  fill($("memories"), state.memories, "Nothing yet. Tell me something about how you study.", memoryRow);
  fill($("tasks"), state.tasks, "No tasks. Try “Add lab record for Friday”.", (task) => {
    const row = make("li", "", task.title);
    if (task.due) row.append(make("small", "", "Due " + niceDate(task.due)));
    return row;
  });
  $("forgotten").textContent = state.deletions
    .map((d) => `Memory ${d.memory_id} forgotten ${niceDate(d.deleted_at.slice(0, 10))}, ${d.deleted_at.slice(11)}`)
    .join("\n");
  return state;
}

// start

$("composer").onsubmit = (e) => { e.preventDefault(); send($("message").value); };
$("message").onkeydown = (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(e.target.value); }
};
$("message").oninput = (e) => {
  e.target.style.height = "";
  e.target.style.height = e.target.scrollHeight + "px";
};
$("starters").onclick = (e) => e.target.matches("button") && send(e.target.textContent);
$("name-form").onsubmit = (e) => {
  e.preventDefault();
  if ($("name").value.trim()) panel(() => api("POST", "/name", { name: $("name").value.trim() }));
};

refresh()
  .then((state) => state.messages.forEach((m) => add(make("p", m.role === "user" ? "said mine" : "said muse", m.text))))
  .catch((error) => add(make("p", "said note", error.message)));
