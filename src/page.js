"use strict";
const { blocks, checks, unused, working, title, guide } = JSON.parse(document.getElementById("data").textContent);
const $ = (id) => document.getElementById(id);
const all = (selector) => [...document.querySelectorAll(selector)];

// Text. The spreadsheet does the same steps in formulas; tests/ compares them.

const clean = (text) => text.replace(/[ \t\r\n]+/g, " ").trim();
const join = (parts) => parts.map(clean).filter(Boolean).join(" ");

function finalText(block) {
  return block.kind === "area" ? join([$(`${block.id}-1`).value, $(`${block.id}-2`).value]) : clean($(`${block.id}-text`).value);
}

// What the section list and the headings say about a block.
function lengthOf(block, text) {
  if (unused.includes(text.toUpperCase())) return "Not used";
  if (block.limit) return `${text.length}/${block.limit}`;
  return text ? "Filled" : "";
}

function warnings(block, text) {
  if (!text) return [];
  return checks.filter((check) => check.blocks.includes(block.id)).flatMap((check) => {
    let plain = text.toLowerCase();
    let words = ` ${plain.replace(/[.,;:()"“”'’/\-–—]/g, " ")} `.replace(/ +/g, " ");
    for (const phrase of check.allow) words = words.replaceAll(` ${phrase} `, " | ");
    const hit = check.words.find(({ find, exact }) => (exact ? plain : words).includes(find));
    if (check.missing ? hit : !hit) return [];
    return [{ check, word: check.missing ? "" : hit.show }];
  });
}

// The draft file: a heading in capitals, then its text. The agent guide asks for the same form.

const sections = blocks.flatMap((block) => {
  const name = block.name.toUpperCase();
  const own = [{ name: block.limit ? `${name} (limit ${block.limit})` : name, block, key: name }];
  if (block.kind !== "area") return own;
  return own.concat([1, 2].flatMap((n) => [["qualities", "Qualities"], ...working].map(([id, label]) => {
    const heading = `${name}: STATEMENT ${n} ${label.toUpperCase()}`;
    return { name: heading, key: heading, field: `${block.id}-${n}-${id}` };
  })));
}).concat(
  { name: "NOTES", key: "NOTES", field: "notes" },
  // The agent guide's own lists, kept in the notes under their headings.
  ["SORTING", "STILL NEEDED"].map((key) => ({ key, list: true })),
);

function headingOf(line) {
  const match = line.match(/^[#*_]*\s*(.+?)\s*[*_]*$/);
  if (!match || /^\s/.test(line)) return null;
  const key = match[1].replace(/\s*\([^)]*\)\s*(?=:?$)/, "").replace(/[:*_\s]+$/, "").toUpperCase();
  return sections.find((section) => section.key === key) || null;
}

const boxes = (field) => all(`[name="${field}"]`);
const getField = (field) => (field.endsWith("-qualities") ? boxes(field).filter((b) => b.checked).map((b) => b.value).join(", ") : $(field).value);
function setField(field, value) {
  if (!field.endsWith("-qualities")) $(field).value = value;
  else boxes(field).forEach((box) => { box.checked = value.toLowerCase().includes(box.value.toLowerCase()); });
}

// An area takes one statement to a line.
function setBlock(block, value) {
  if (block.kind !== "area") {
    $(`${block.id}-text`).value = value;
    return;
  }
  const [first = "", ...rest] = value.split(/\n+/).map(clean).filter(Boolean);
  $(`${block.id}-1`).value = first;
  $(`${block.id}-2`).value = rest.join(" ");
}

function draft() {
  const parts = [title];
  for (const { name, block, field, list } of sections) {
    if (list) continue;
    let body;
    if (field) body = getField(field).trim();
    else if (block.kind === "area") body = [1, 2].map((n) => clean($(`${block.id}-${n}`).value)).filter(Boolean).join("\n");
    else body = $(`${block.id}-text`).value.trim();
    if (field && !body) continue;
    // A line of text that looks like a heading gets a space, so it opens as text.
    parts.push(`${name}\n${body.split("\n").map((line) => (headingOf(line) ? ` ${line}` : line)).join("\n")}`);
  }
  return `${parts.join("\n\n")}\n`;
}

function load(text) {
  const found = new Map();
  let current = null;
  const lines = text.replace(/\r\n?/g, "\n").split("\n");
  const saved = lines[0].trim() === title;
  const stray = [];
  for (const line of saved ? lines.slice(1) : lines) {
    if (!saved && /^\s*([-*_])\1{2,}\s*$/.test(line)) continue;
    const section = headingOf(line);
    if (section) found.set((current = section), []);
    else if (current) found.get(current).push(line);
    else if (line.trim()) stray.push(line);
  }
  if (!found.size) return 0;
  if (saved) empty();
  const added = [stray.join("\n")];
  for (const [{ key, block, field, list }, body] of found) {
    const value = body.join("\n").trim();
    if (list) added.push(value && `${key}\n${value}`);
    else if (field) setField(field, value);
    else setBlock(block, value);
  }
  $("notes").value = [$("notes").value, ...added].filter(Boolean).join("\n\n");
  return [...found.keys()].filter((section) => section.block).length;
}

// State

const inputs = all("main textarea, main input");
const read = () => inputs.map((input) => (input.type === "checkbox" ? input.checked : input.value));
const write = (values) => inputs.forEach((input, i) => { input[input.type === "checkbox" ? "checked" : "value"] = values[i]; });
const empty = () => write(inputs.map((input) => (input.type === "checkbox" ? false : "")));
let unsaved = false;
let undo = null;
let timer;

function toast(message, before) {
  $("toast").firstElementChild.textContent = message;
  undo = before;
  $("toast").lastElementChild.hidden = !before;
  $("toast").hidden = false;
  clearTimeout(timer);
  timer = setTimeout(() => { $("toast").hidden = true; }, before ? 12000 : 4000);
}

function change(message, action) {
  const before = read();
  action();
  unsaved = true;
  render();
  toast(message, before);
}

function render() {
  for (const block of blocks) {
    const text = finalText(block);
    const over = block.limit && text.length > block.limit;
    const found = warnings(block, text);
    const problems = found.length + (over ? 1 : 0);
    for (const node of all(`[data-meter="${block.id}"]`)) {
      node.hidden = lengthOf(block, text) === "Not used";
      node.style.setProperty("--full", `${Math.min(100, (text.length / block.limit) * 100)}%`);
      node.classList.toggle("over", Boolean(problems));
    }
    for (const node of all(`[data-total="${block.id}"]`)) {
      const inNav = node.closest("nav");
      if (inNav && problems) node.textContent = `${problems} ${problems === 1 ? "warning" : "warnings"}`;
      else node.textContent = lengthOf(block, text);
      node.classList.toggle("over", Boolean(inNav ? problems : over));
    }
    for (const list of all(`[data-warnings="${block.id}"]`)) {
      const items = found.map(({ check, word }) => {
        const item = document.createElement("li");
        const name = document.createElement("b");
        name.textContent = check.text;
        if (check.rule) {
          const more = document.createElement("a");
          more.href = `#rule-${check.rule}`;
          more.append(check.text);
          name.replaceChildren(more);
        }
        item.append(name);
        if (word) item.append(`: ${word}`);
        if (check.rule) {
          const link = document.createElement("a");
          link.className = "cite";
          link.href = check.url;
          link.target = "_blank";
          link.rel = "noopener";
          link.textContent = check.cite;
          item.append(" ", link);
        }
        return item;
      });
      if (over) {
        const item = document.createElement("li");
        const name = document.createElement("b");
        name.textContent = `${text.length - block.limit} over the limit`;
        item.append(name);
        items.unshift(item);
      }
      // Rewriting an unchanged list would make a screen reader repeat it.
      if (list.textContent !== items.map((item) => item.textContent).join("")) list.replaceChildren(...items);
    }
    all(`[data-final="${block.id}"]`).forEach((node) => { node.textContent = text; });
  }
  for (const node of all("[data-working]")) {
    const filled = ["qualities", ...working.map(([id]) => id)].filter((id) => getField(`${node.dataset.working}-${id}`).trim()).length;
    node.textContent = filled ? `${filled} filled` : "";
  }
  all("[data-length]").forEach((node) => { node.textContent = clean($(node.dataset.length).value).length; });
}

function show() {
  const target = document.getElementById(location.hash.slice(1)) || $(blocks[0].id);
  const view = target.closest(".view") || $(blocks[0].id);
  all(".view").forEach((node) => node.classList.toggle("current", node === view));
  all("nav a").forEach((link) => {
    if (link.hash === `#${view.id}`) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  $("pick").value = view.id;
  if (target === view) scrollTo(0, 0);
  else target.scrollIntoView();
}

async function copy(text, message = "Copied") {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const area = document.createElement("textarea");
    area.value = text;
    document.body.append(area);
    area.select();
    const done = document.execCommand("copy");
    area.remove();
    if (!done) return toast("Copy failed");
  }
  toast(message);
}

// Verbs go in at the cursor of the statement box used last.

let writing = null;
document.addEventListener("focusin", ({ target }) => { if (target.matches("textarea")) writing = target.closest(".statements") && target; });
// Keeps the cursor in the box while a verb is pressed.
document.addEventListener("mousedown", (event) => { if (event.target.closest("[data-verb]")) event.preventDefault(); });

function addVerb(verb, view) {
  if (!writing || !view.contains(writing)) return toast("Place the cursor in a Statement, Action or Impact box");
  const before = writing.value.slice(0, writing.selectionStart);
  const after = writing.value.slice(writing.selectionEnd);
  const word = /(^|[.!?]["”]?\s+)$/.test(/\s$/.test(before) || !before ? before : `${before} `) ? verb[0].toUpperCase() + verb.slice(1) : verb;
  const text = `${before && !/\s$/.test(before) ? " " : ""}${word}${/^[\s.,;:!?)]/.test(after) ? "" : " "}`;
  writing.focus();
  // Unlike setting the value, this keeps the browser's own undo.
  if (!document.execCommand("insertText", false, text)) {
    writing.setRangeText(text, writing.selectionStart, writing.selectionEnd, "end");
    writing.dispatchEvent(new Event("input", { bubbles: true }));
  }
}

// Controls

addEventListener("hashchange", show);
$("pick").addEventListener("change", () => { location.hash = $("pick").value; });
document.querySelector("main").addEventListener("input", () => { unsaved = true; render(); });
addEventListener("beforeunload", (event) => { if (unsaved) event.preventDefault(); });

document.addEventListener("click", ({ target }) => {
  const button = target.closest("button");
  if (!button) return;
  const { copy: id, phrase, swap, verb } = button.dataset;
  if (verb) addVerb(verb, button.closest(".view"));
  if (id === "agent") copy(`${guide}\n\nTHE USER'S DRAFT SO FAR\n\n${draft()}`, "Guide and draft copied. Paste them into an AI chat.");
  else if (id) copy(id === "all" ? draft() : finalText(blocks.find((block) => block.id === id)));
  if (phrase) {
    const box = $(`${button.dataset.for}-text`);
    const replace = $(button.dataset.for).dataset.kind === "stratification" || phrase === "THIS SECTION NOT USED";
    change("Wording added", () => { box.value = replace ? phrase : join([box.value, phrase]); });
  }
  if (swap) {
    change("Statements swapped", () => {
      for (const part of ["", "-qualities", ...working.map(([name]) => `-${name}`)]) {
        const [a, b] = [1, 2].map((n) => `${swap}-${n}${part}`);
        const [first, second] = [getField(a), getField(b)];
        setField(a, second);
        setField(b, first);
      }
    });
  }
});

$("print").addEventListener("click", () => print());
$("clear").addEventListener("click", () => change("Cleared", empty));
$("save").addEventListener("click", () => {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([draft()], { type: "text/plain" }));
  link.download = "opb-draft.txt";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  unsaved = false;
  toast("Saved to opb-draft.txt");
});
$("open").addEventListener("click", () => {
  $("draft").value = "";
  $("open-error").textContent = "";
  $("open-dialog").showModal();
});
$("file").addEventListener("change", async () => {
  if ($("file").files[0]) $("draft").value = await $("file").files[0].text();
  $("file").value = "";
});
$("open-draft").addEventListener("click", () => {
  const before = read();
  const count = load($("draft").value);
  if (!count) {
    write(before);
    $("open-error").textContent = `No block headings found, such as "${sections[0].name}".`;
    return;
  }
  $("open-dialog").close();
  unsaved = true;
  render();
  location.hash = "report";
  toast(`${count} ${count === 1 ? "block" : "blocks"} opened`, before);
});
$("toast").lastElementChild.addEventListener("click", () => {
  if (undo) write(undo);
  undo = null;
  $("toast").hidden = true;
  render();
});

// Tools for an AI assistant in the browser (WebMCP): https://developer.chrome.com/docs/ai/webmcp

function report() {
  return {
    blocks: blocks.map((block) => {
      const text = finalText(block);
      return {
        block: block.id, name: block.name, text, length: text.length, limit: block.limit,
        over_limit: Boolean(block.limit && text.length > block.limit),
        warnings: warnings(block, text).map(({ check, word }) => ({ problem: check.text, word, cite: check.cite, url: check.url })),
      };
    }),
    notes: $("notes").value,
  };
}

const noInput = { type: "object", properties: {} };
const tools = [{
  name: "get_opb_guide",
  title: "Read the OPB guide",
  description: "The steps, blocks, character limits and AFI 36-2406 rules for writing an Air Force Officer Performance Brief (OPB). Read it before drafting.",
  inputSchema: noInput,
  annotations: { readOnlyHint: true },
  execute: () => ({ guide }),
}, {
  name: "check_opb",
  title: "Read and check the OPB",
  description: "The text now on the page, block by block, with its length, its limit and any rule it seems to break.",
  inputSchema: noInput,
  annotations: { readOnlyHint: true },
  execute: report,
}, {
  name: "write_opb_blocks",
  title: "Write OPB blocks",
  description: "Replaces the text of the blocks given, leaves the others alone, and returns the same check as check_opb. The user sees the change and can undo it. Write only facts the user gave.",
  inputSchema: {
    type: "object",
    properties: {
      blocks: {
        type: "array",
        minItems: 1,
        items: {
          type: "object",
          properties: {
            block: { type: "string", enum: blocks.map((block) => block.id) },
            text: { type: "string", description: "The whole block. In a performance area, one statement to a line." },
          },
          required: ["block", "text"],
        },
      },
    },
    required: ["blocks"],
  },
  annotations: { readOnlyHint: false },
  execute({ blocks: wanted } = {}) {
    const found = Array.isArray(wanted) ? wanted.map((item) => blocks.find((block) => block.id === item?.block)) : [];
    if (!found.length || found.includes(undefined) || wanted.some((item) => typeof item.text !== "string")) {
      return { error: `Nothing written. Give each block a text and one of these names: ${blocks.map((block) => block.id).join(", ")}.` };
    }
    change(`${found.length} ${found.length === 1 ? "block" : "blocks"} written`, () => found.forEach((block, i) => setBlock(block, wanted[i].text)));
    location.hash = found.length === 1 ? found[0].id : "report";
    return report();
  },
}];
for (const tool of tools) document.modelContext?.registerTool(tool);

// The hosted copy also opens without a connection. A downloaded one needs no help.
try {
  if (location.protocol !== "file:") {
    const policy = window.trustedTypes?.createPolicy("opb", { createScriptURL: () => "sw.js" });
    navigator.serviceWorker?.register(policy ? policy.createScriptURL("") : "sw.js").catch(() => {});
  }
} catch { /* Blocked in a preview frame. */ }

render();
show();
