// Run with Playwright and the installed rollpilot command, no internet or player data.
const {chromium} = require("playwright");
const {spawn, execFileSync} = require("node:child_process");
const {once} = require("node:events");
const readline = require("node:readline");
const assert = require("node:assert/strict");
const cli = process.env.ROLLPILOT_CLI || "rollpilot";
const expected = JSON.parse(execFileSync(cli, ["simulate", "--style", "tempo", "--rules", "v2",
                                               "--seed", "42", "--json"], {encoding:"utf8"}));
async function check(browser, width, url) {
  const page = await browser.newPage({viewport:{width,height:840}, deviceScaleFactor:width===430?2:1});
  const seen = [], issues = [], origin = new URL(url).origin;
  await page.route("**/*", route => {
    if (new URL(route.request().url()).origin !== origin) {
      issues.push("unexpected origin");
      return route.abort();
    }
    return route.continue();
  });
  page.on("pageerror", err => issues.push(err.message));
  page.on("console", msg => { if (msg.type() === "error") issues.push(msg.text()); });
  page.on("request", req => { if (req.method() === "POST") seen.push(req.postDataJSON().action); });
  page.setDefaultTimeout(45000);
  const el = id => page.locator("#" + id);
  const click = id => el(id).click();
  const idle = () => page.waitForFunction(() => !document.querySelector("#auto").disabled);
  const waitMode = mode => page.waitForFunction(m => document.querySelector("#state").dataset.mode === m, mode);
  async function layout() {
    assert(await page.evaluate(() => document.documentElement.scrollWidth) <= width);
    assert.deepEqual(issues, []);
  }
  await page.goto(url);
  assert.deepEqual(seen, []);
  await layout();
  await el("seed").fill("4294967296");
  await click("auto");
  assert(await el("error").isVisible());
  assert.deepEqual(seen, []);
  await el("seed").fill("42");
  await el("pace").selectOption("350");
  await click("step");
  await waitMode("paused");
  assert.deepEqual(seen, ["start"]);
  assert.match(await el("title").innerText(), /Vòng 0/);
  assert.match(await el("hint").innerText(), /chi hay giữ/);
  const first = expected.rounds[0];
  await click("step");
  await idle();
  const pilot = first.entrants.find(e => e.name === "Pilot");
  assert.equal(await el("hp").innerText(), String(first.vitality.Pilot));
  assert.equal(await el("shards").innerText(), String(pilot.economy.close));
  assert.equal(await el("power").innerText(), String(pilot.power));
  assert.match(await el("decision").innerText(), /Chi|Giữ/);
  assert.match(await el("why").innerText(), /Dừng vì/);
  assert.equal(await el("history").locator("li").count(), 1);
  await page.waitForTimeout(600);
  assert.deepEqual(seen, ["start", "step"]); // No timer in practice mode.
  await layout();
  await click("auto");
  await waitMode("running");
  await page.waitForFunction(() => document.querySelectorAll("#history li").length >= 2);
  await click("auto");
  await waitMode("paused");
  const paused = seen.length;
  await page.waitForTimeout(600);
  assert.equal(seen.length, paused);
  await click("step");
  await idle();
  assert.equal(seen.length, paused+1);
  if (width === 430 && process.env.ENTRY_PNG) {
    await page.screenshot({path:process.env.ENTRY_PNG, fullPage:true});
  }
  await click("stop");
  await waitMode("stopped");
  assert.equal(seen.at(-1), "stop");
  assert(await el("stop").isDisabled());
  assert(await el("seed").isEnabled());
  const beforeRun = seen.length;
  await click("auto");
  await waitMode("finished");
  assert.deepEqual(seen.slice(beforeRun), ["start", ...expected.rounds.map(()=>"step")]);
  assert.equal(await el("history").locator("li").count(), expected.rounds.length);
  const me = expected.standings.find(e => e.name === "Pilot");
  assert.equal(await el("title").innerText(), "Pilot hạng " + me.place + "/8");
  assert.equal(await el("record").innerText(), me.wins + " / " + me.losses);
  assert.equal(await el("ranking").locator(".rival").count(), 8);
  assert((await el("summary").innerText()).includes(expected.winner));
  await layout();
  if (width === 430 && process.env.RESULT_PNG) {
    await page.screenshot({path:process.env.RESULT_PNG, fullPage:true});
  }
  await el("style").selectOption("forge");
  await click("step");
  await waitMode("paused");
  assert.equal(await el("history").locator("li").count(), 0);
  await click("stop");
  await waitMode("stopped");
  await page.close();
  console.log("OK", width, "px: practice, pause, resume, stop, restart, final placement, loopback only");
}
async function main() {
  const proc = spawn(cli, ["arena-live", "--json"], {stdio:["ignore","pipe","inherit"]});
  let browser;
  try {
    const reader = readline.createInterface({input:proc.stdout});
    const line = await Promise.race([once(reader,"line"), once(proc,"exit").then(() => {throw Error("server exited");})]);
    const {url} = JSON.parse(line[0]);
    assert.equal(new URL(url).hostname, "127.0.0.1");
    browser = await chromium.launch({headless:true, executablePath:process.env.CHROMIUM_PATH,
                                     args:["--disable-dev-shm-usage"]});
    for (const width of [360,430,1120]) await check(browser, width, url);
  } finally {
    if (browser) await browser.close();
    proc.kill("SIGINT");
  }
}
main().catch(err => {console.error(err); process.exitCode=1;});
