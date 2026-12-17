(() => {
  "use strict";
  const el = id => document.getElementById(id);
  const text = (id, value) => { el(id).textContent = value; };
  const seed = el("seed"), style = el("style"), pace = el("pace");
  const auto = el("auto"), step = el("step"), stop = el("stop");
  const reasons = {refresh_limit:"đã hết lượt đổi quầy", reserve_floor:"giữ mảnh dự trữ",
                   crew_ready:"đội đã đủ mạnh theo chiến thuật"};
  let run = null, mode = "ready", timer, busy = false, after = 0, wins = 0, losses = 0, hp = 0;
  function part(parent, tag, value, cls) {
    const node = document.createElement(tag);
    node.textContent = value;
    if (cls) node.className = cls;
    parent.appendChild(node);
    return node;
  }
  function status(next) {
    mode = next;
    clearTimeout(timer);
    const active = !!run;
    const running = next === "running";
    el("state").dataset.mode = next;
    text("state", {ready:"Sẵn sàng", running:"Đang chơi", paused:"Từng vòng",
                   stopped:"Đã dừng", finished:"Hoàn tất", error:"Mất phiên"}[next]);
    seed.disabled = style.disabled = active || busy;
    auto.disabled = busy;
    step.disabled = busy || running;
    stop.disabled = busy || !active;
    auto.textContent = running ? "Tạm dừng" : active ? "Tiếp tục" : next === "ready" ? "Tự chơi" : "Chơi lại";
    step.textContent = active ? "Vòng kế" : "Tập từng vòng";
    if (active) text("hint", running ? "Tạm dừng để tự đoán trước vòng kế." :
      hp ? "Vòng " + (after + 1) + ": bạn sẽ chi hay giữ mảnh? Bấm “Vòng kế” để so với Pilot." :
           "Pilot đã bị loại. Bấm “Vòng kế” để xem các đấu thủ còn lại.");
    if (!busy && running) timer = setTimeout(advance, Number(pace.value));
  }
  function ranking(rows, final) {
    const list = el("ranking");
    list.replaceChildren();
    for (const row of rows) {
      const entry = part(list, "div", "", row.name === "Pilot" ? "rival me" : "rival");
      part(entry, "span", (final ? "#" + row.place + " " : "") + row.name);
      const meter = part(entry, "meter", String(row.vitality));
      meter.min = 0; meter.max = 75; meter.value = row.vitality;
      meter.setAttribute("aria-label", row.name + " HP");
      part(entry, "b", row.vitality + " HP");
    }
  }
  function initial(info) {
    run = info.run;
    after = wins = losses = 0;
    hp = info.hp;
    text("caption", style.selectedOptions[0].text + " · Seed " + seed.value);
    text("title", "Vòng 0 · Chưa thi đấu");
    text("summary", info.players + " đấu thủ · tối đa " + info.limit + " vòng");
    text("hp", hp); text("shards", info.shards); text("power", 0); text("record", "0 / 0");
    text("decision", "Pilot chưa hành động");
    text("why", "Điểm xuất phát: " + hp + " HP, " + info.shards + " mảnh.");
    text("dtitle", "Quyết định của Pilot");
    text("rtitle", "8 đấu thủ");
    text("rnote", "Xếp theo HP sau mỗi vòng. Thứ hạng chung cuộc chỉ có khi trận kết thúc.");
    for (const key of ["outcome", "history", "funds", "crew", "ranking", "track"]) text(key, "");
    for (let i = 0; i < info.limit; i++) part(el("track"), "i", "");
  }
  function display({row, final}) {
    after = row.round;
    const pilot = row.entrants.find(e => e.name === "Pilot");
    const fight = row.combats.find(b => b.entrants.includes("Pilot"));
    hp = row.vitality.Pilot;
    const won = fight && fight.winner === "Pilot";
    if (fight) { if (won) wins++; else losses++; }
    text("hp", hp); text("record", wins + " / " + losses);
    const kind = !pilot ? "out" : !fight ? "bye" : won ? "win" : "loss";
    el("track").children[after - 1].className = kind;
    text("title", "Vòng " + after + " · Còn " + row.remaining + " đấu thủ");
    text("summary", !pilot ? "Các đối thủ đang thi đấu. Chỉ số Pilot dừng ở vòng bị loại." :
      (fight ? (won ? "Thắng " + fight.loser : "Thua " + fight.winner) : "Pilot nghỉ lượt") +
      " · HP " + pilot.vitality_before + " → " + hp + (hp === 0 ? " · Đã bị loại" : ""));
    ranking(Object.entries(row.vitality).map(([name, vitality]) => ({name, vitality})).sort(
      (a, b) => b.vitality - a.vitality), false);
    const line = document.createElement("li");
    el("history").prepend(line);
    if (pilot) {
      const cash = pilot.economy, decision = pilot.decision;
      const total = cash.expand + cash.refresh + cash.recruit;
      const end = decision.draws[decision.draws.length-1].end;
      const buy = decision.draws.flatMap(d => d.recruited.map(r => r.name + (r.fused ? " ✦" : "")));
      const actions = [];
      if (cash.expand) actions.push("Mở ô −" + cash.expand);
      if (cash.recruit) actions.push("Tuyển −" + cash.recruit);
      if (cash.refresh) actions.push("Đổi quầy −" + cash.refresh);
      text("dtitle", "Pilot · Vòng " + after);
      text("shards", cash.close); text("power", pilot.power);
      text("decision", total ? "Chi " + total + " mảnh" : "Giữ toàn bộ mảnh");
      text("why", (actions.length ? actions.join(" · ") + ". " : "") +
        "Dừng vì " + reasons[end] + ". Mức dự trữ mục tiêu: " + decision.reserve_target + ".");
      text("funds", "Đầu vòng " + cash.open + " + thu " + cash.supply + " − chi " + total + " = còn " + cash.close + ".");
      text("crew", "");
      for (const unit of pilot.crew) part(el("crew"), "span", unit.name + (unit.fused ? " ✦" : ""), unit.fused ? "fused" : "");
      const outcome = !fight ? "Nghỉ" : won ? "Thắng" : "Thua";
      text("outcome", outcome);
      el("outcome").className = kind;
      part(line, "strong", "Vòng " + after + " · " + outcome + " · " + hp + " HP · " +
        (total ? "Chi " + total : "Giữ") + " · Còn " + cash.close + " mảnh", kind);
      part(line, "small", (buy.length ? buy.join(", ") + " · " : "") + "Dừng: " + reasons[end] + ".");
    } else {
      part(line, "small", "Vòng " + after + " · Pilot đã bị loại · Còn " + row.remaining + " đấu thủ.");
    }
    if (final) {
      const me = final.standings.find(e => e.name === "Pilot");
      text("title", "Pilot hạng " + me.place + "/8");
      text("summary", after + " vòng · " + final.winner + " về nhất.");
      text("rtitle", "Xếp hạng chung cuộc");
      text("rnote", final.result === "round-limit" ? "Đã tới giới hạn vòng." : "Chỉ còn một đấu thủ.");
      text("hint", "Giữ nguyên seed và chiến thuật để tập lại đúng trận này, hoặc đổi seed để thử trận khác.");
      ranking(final.standings, true);
      run = null;
      mode = "finished";
    }
  }
  async function request(data) {
    const res = await fetch("tick", {method:"POST", headers:{"Content-Type":"application/json"},
                                   body:JSON.stringify(data), cache:"no-store", credentials:"omit"});
    if (!res.ok) throw new Error();
    return res.json();
  }
  async function guard(work) {
    if (busy) return;
    busy = true;
    status(mode);
    el("error").hidden = true;
    try { await work(); }
    catch {
      run = null;
      mode = "error";
      text("hint", "Mở một tab duy nhất và kiểm tra máy chủ cục bộ.");
      text("error", "Không lấy được vòng tiếp theo. Chơi lại để bắt đầu phiên mới.");
      el("error").hidden = false;
    } finally {
      busy = false;
      status(mode);
    }
  }
  function advance() {
    if (!run) return;
    return guard(async () => display(await request({action:"step", run, after})));
  }
  function start(automatic) {
    if (!/^[0-9]{1,10}$/.test(seed.value) || Number(seed.value) > 4294967295) {
      text("error", "Nhập seed nguyên từ 0 đến 4294967295.");
      el("error").hidden = false;
      seed.focus();
      return;
    }
    guard(async () => {
      initial(await request({action:"start", seed:Number(seed.value), style:style.value}));
      mode = automatic ? "running" : "paused";
      if (automatic) display(await request({action:"step", run, after}));
    });
  }
  auto.addEventListener("click", () => {
    if (!run) start(true);
    else status(mode === "running" ? "paused" : "running");
  });
  pace.addEventListener("change", () => status(mode));
  step.addEventListener("click", () => { if (run) advance(); else start(false); });
  stop.addEventListener("click", () => guard(async () => {
    await request({action:"stop", run, after});
    run = null;
    mode = "stopped";
    text("hint", "Trận đã dừng trước khi có kết quả. Chơi lại để bắt đầu từ đầu.");
  }));
  window.addEventListener("pagehide", () => { if (run) status("paused"); });
})();
