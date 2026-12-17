(() => {
  "use strict";
  const {reference: ref, example, digest, observations, folds} = __PINNED_DATA__;
  const id = key => document.getElementById(key);
  const editor = id("editor"), board = id("board"), form = id("record"), report = id("report");
  const feedback = id("feedback"), cards = id("cards"), place = id("place"), patch = id("patch");
  const done = id("done");
  let sample = false, result = null;
  function add(parent, tag, text, cls) {
    const node = document.createElement(tag);
    node.textContent = text;
    if (cls) node.className = cls;
    parent.appendChild(node);
    return node;
  }
  function action(parent, text, cls) {
    const button = add(parent, "button", text, cls);
    button.type = "button";
    return button;
  }
  function input(label, value, hint) {
    const field = add(label, "input", "");
    field.type = "text";
    field.value = value;
    field.placeholder = hint;
    field.spellcheck = false;
    field.setAttribute("autocorrect", "off");
    field.setAttribute("autocapitalize", "off");
    return field;
  }
  for (const node of document.querySelectorAll(".scope")) {
    node.textContent = "TFT · Set " + ref.set + " · Bản " + ref.patch + " · " + ref.locale;
  }
  for (let i = 1; i <= 8; i++) place.add(new Option("Hạng " + i, String(i)));
  const sources = id("sources");
  add(sources, "p", "Riot xác nhận bản cập nhật. Mobalytics: nhóm chủ lực và nhãn lối chơi. TFT Ninja: ví dụ trang bị từ thẻ riêng.");
  add(sources, "code", ref.id + " · SHA-256 " + digest);
  for (const [key, source] of Object.entries(ref.sources)) {
    add(sources, "p", key + " · " + source.checked_at);
    add(sources, "code", source.url);
  }

  function changes() {
    feedback.hidden = true;
    id("example").hidden = sample || place.value !== "" || done.checked || patch.value !== "" ||
      board.children.length !== 1 || !!board.querySelector(".name").value ||
      board.querySelector("select").value !== "unknown";
    id("add").disabled = board.children.length >= 32;
    Array.from(board.children).forEach((row, i) => {
      row.querySelector(".number").textContent = "Tướng " + (i+1);
      const button = row.querySelector(".del");
      button.disabled = board.children.length === 1;
      button.setAttribute("aria-label", "Bỏ tướng " + (i+1));
    });
  }
  function addRow(slot = {}) {
    const row = add(board, "div", "", "unit");
    const label = add(row, "label", "");
    add(label, "span", "", "number");
    const name = input(label, slot.unit || "", "VD: Jax");
    name.className = "name";
    const state = add(add(row, "label", "Trang bị"), "select", "");
    state.add(new Option("Chưa rõ", "unknown"));
    state.add(new Option("Không đồ", "none"));
    state.add(new Option("Nhập đồ", "listed"));
    const remove = action(row, "×", "del");
    const fields = add(row, "label", "Tối đa 3 món, cách nhau bằng dấu chấm phẩy (;)", "list");
    const items = input(fields, (slot.items || []).join("; "), "VD: Titan's Resolve");
    state.value = !slot.items ? "unknown" : slot.items.length ? "listed" : "none";
    function toggle() { fields.hidden = items.disabled = state.value !== "listed"; }
    toggle();
    state.addEventListener("change", toggle);
    remove.addEventListener("click", () => {
      const next = row.nextElementSibling || row.previousElementSibling;
      row.remove();
      changes();
      next.querySelector(".name").focus();
    });
    return name;
  }
  function start(data) {
    sample = !!data;
    id("status").hidden = !sample;
    patch.value = data ? data.patch : "";
    place.value = data ? String(data.placement) : "";
    done.checked = !!data && data.status === "completed";
    board.replaceChildren();
    for (const slot of data ? data.board : [{}]) addRow(slot);
    changes();
    result = null;
    id("json").value = "";
    id("export").hidden = true;
    cards.replaceChildren();
    report.hidden = true;
    editor.hidden = false;
  }
  id("example").addEventListener("click", () => {
    start(example);
    form.querySelector(".primary").focus();
  });
  id("add").addEventListener("click", () => {
    if (board.children.length >= 32) return;
    const field = addRow();
    changes();
    field.focus();
  });
  id("reset").addEventListener("click", () => {
    start();
    patch.focus();
  });
  form.addEventListener("input", changes);
  form.addEventListener("change", changes);
  function error(node, message) {
    feedback.textContent = message;
    feedback.hidden = false;
    node.focus();
    node.setAttribute("aria-describedby", "feedback");
    feedback.scrollIntoView({block: "nearest"});
    return null;
  }
  function normalize(text) {
    return Array.from(text.trim(), c => folds[c] || c).join("");
  }
  function valid(text) {
    // The RC6 Python reader accepts printable characters and at most 80 code points.
    const n = Array.from(text.trim()).length;
    return n > 0 && n <= 80 && !/[\p{C}\p{Z}]/u.test(text.replace(/ /g, ""));
  }
  function collect() {
    if (patch.value !== ref.patch) return error(patch, "Chỉ có dữ liệu cho bản " + ref.patch + ". Không đối chiếu bản khác.");
    if (!/^[1-8]$/.test(place.value)) return error(place, "Chọn hạng cuối từ 1 đến 8.");
    if (!done.checked) return error(done, "Chỉ đối chiếu trận đã kết thúc ở Set 19.");
    const record = {status:"completed", set:ref.set, patch:patch.value, locale:ref.locale,
                    placement:Number(place.value), board:[]};
    if (sample) record.example = true;
    const seen = new Set();
    for (const row of board.children) {
      const name = row.querySelector(".name"), mode = row.querySelector("select").value;
      if (!valid(name.value)) return error(name, "Nhập tên tướng hợp lệ, từ 1 đến 80 ký tự.");
      const canonical = normalize(name.value);
      if (seen.has(canonical)) return error(name, "Tên tướng này đã có trong đội hình.");
      seen.add(canonical);
      const slot = {unit:name.value.trim()};
      if (mode === "none") slot.items = [];
      if (mode === "listed") {
        const field = row.querySelector(".list input");
        const parts = field.value.split(";");
        if (parts.length > 3 || !parts.every(valid)) return error(field, "Nhập 1–3 món, ngăn bằng dấu chấm phẩy (;).");
        slot.items = parts.map(s => s.trim());
      }
      record.board.push(slot);
    }
    if (new TextEncoder().encode(JSON.stringify(record)).length > 32768) {
      return error(id("add"), "Bản ghi vượt giới hạn 32 KiB.");
    }
    return record;
  }
  function compare(data) {
    const map = new Map(data.board.map(slot => [normalize(slot.unit), slot]));
    id("title").textContent = (data.example ? "Ví dụ · " : "") + "Hạng " + data.placement + " · " + map.size + " tướng";
    cards.replaceChildren();
    for (const {guide, card, key} of ref.profiles) {
      const entry = add(cards, "article", "");
      entry.dataset.key = key;
      const heading = add(entry, "div", "", "line");
      add(heading, "h2", guide.section);
      const chips = add(entry, "div", "", "chips");
      let matches = 0;
      for (const carry of guide.carries) {
        const found = map.has(normalize(carry));
        if (found) matches++;
        add(chips, "span", (found ? "✓ " : "") + carry, found ? "chip match" : "chip");
      }
      add(heading, "strong", matches + "/" + guide.carries.length + " trùng", "count");
      add(entry, "p", "Mobalytics · " + guide.economy.replaceAll("_", " ") + " cấp " + guide.level);
      const holder = map.get(normalize(card.holder));
      const state = !holder ? "holder_not_listed" : !holder.items ? "unknown" :
        holder.items.some(item => normalize(item) === normalize(card.item)) ? "present" : "not_listed";
      entry.dataset.item = state;
      add(entry, "p", "TFT Ninja · " + card.section + ": " + card.item + " (" + card.holder + ") · " +
          observations[state] + ".", "item");
    }
  }
  form.addEventListener("submit", event => {
    event.preventDefault();
    const record = collect();
    if (!record) return;
    compare(record);
    result = record;
    editor.hidden = true;
    report.hidden = false;
    id("title").focus();
    window.scrollTo(0, 0);
  });
  id("edit").addEventListener("click", () => {
    result = null;
    id("json").value = "";
    id("export").hidden = true;
    cards.replaceChildren();
    report.hidden = true;
    editor.hidden = false;
    patch.focus();
    window.scrollTo(0, 0);
  });
  id("save").addEventListener("click", () => {
    if (!result) return;
    id("export").hidden = false;
    const field = id("json");
    field.value = JSON.stringify(result);
    field.focus();
    field.select();
  });
  start();
  window.addEventListener("pageshow", e => { if (e.persisted) start(); });
})();
