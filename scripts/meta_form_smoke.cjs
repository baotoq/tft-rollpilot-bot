// Optional local browser test: see docs/META_REVIEW.md. Uses no external web server or real data.
const {chromium} = require("playwright");
const {execFileSync} = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const assert = require("node:assert/strict");

const cli = process.env.ROLLPILOT_CLI || "rollpilot";
const dir = fs.mkdtempSync(path.join(require("node:os").tmpdir(), "rollpilot-form-"));
const filename = path.join(dir, "entry.html");
const url = pathToFileURL(filename).href;
function run(...args) { return JSON.parse(execFileSync(cli, [...args, "--json"], {encoding:"utf8"})); }

async function verify(browser, width) {
  const page = await browser.newPage({viewport:{width, height:820}, deviceScaleFactor:width === 430 ? 2 : 1,
                                      offline:true});
  const issues = [];
  page.on("console", msg => { if (msg.type() === "error") issues.push(msg.text()); });
  page.on("request", request => { if (request.url() !== url) issues.push(request.url()); });
  page.on("pageerror", e => issues.push(e.message));
  page.setDefaultTimeout(4000);
  const el = selector => page.locator(selector);
  const click = selector => el(selector).click();
  const layout = async () => {
    assert(await page.evaluate(() => document.documentElement.scrollWidth) <= width);
    assert.deepEqual(issues, []);
  };
  async function expectBlocked(pattern) {
    await click("button[type=submit]");
    assert(await el("#report").isHidden());
    assert.match(await el("#feedback").innerText(), pattern);
    assert.equal(await el("article").count(), 0);
  }
  async function checkOutputs() {
    await click("button[type=submit]");
    assert(await el("#report").isVisible());
    await click("#save");
    const exported = path.join(dir, "board-" + width + ".json");
    assert(await el("#json").isVisible());
    fs.writeFileSync(exported, await el("#json").inputValue());
    const parsed = JSON.parse(fs.readFileSync(exported));
    const reference = run("meta-review", exported);
    const rows = await el("article").evaluateAll(nodes => nodes.map(row => ({
      key: row.dataset.key, state:row.dataset.item,
      carries:Array.from(row.querySelectorAll(".match"), node => node.textContent.slice(2))
    })));
    assert.deepEqual(rows, reference.profiles.map(row => ({
      key:row.key, state:row.item_observation, carries:row.matched_carries
    })));
    await layout();
    return parsed;
  }
  await page.goto(url);
  assert(await el("#report").isHidden());
  await layout();
  if (width === 430 && process.env.ENTRY_PNG) {
    await page.screenshot({path:process.env.ENTRY_PNG, fullPage:true});
  }
  await click("#example");
  const sample = await checkOutputs();
  assert.deepEqual(sample, JSON.parse(fs.readFileSync(path.join(__dirname, "../examples/final-board-19.2.json"))));
  assert.match(await el("#title").innerText(), /Ví dụ/);
  if (width === 430 && process.env.REPORT_PNG) {
    await page.screenshot({path:process.env.REPORT_PNG, fullPage:true});
  }
  await click("#edit");
  assert.equal(await el("#json").inputValue(), "");
  await click("#reset");
  await el("#patch").fill("19.1");
  await expectBlocked(/19\.2/);
  await el("#patch").fill("19.2");
  await expectBlocked(/hạng cuối/);
  await el("#place").selectOption("2");
  await expectBlocked(/kết thúc/);
  await el("#done").check();
  await expectBlocked(/tên tướng/);
  await el(".name").fill("  AſHE ");
  await el("#board select").selectOption("none");
  await click("#add");
  await el(".name").last().fill("ashe");
  await expectBlocked(/đã có/);
  await el(".name").last().fill("Qiyana");
  await click("#add");
  await el(".name").last().fill("JAX");
  await el("#board select").last().selectOption("listed");
  const items = el(".list input").last();
  await items.fill("1;2;3;4");
  await expectBlocked(/1–3/);
  await items.fill("titan's resolve; Other");
  await click("#add");
  await el(".name").last().fill("<img src=foo>");
  await click("#add");
  await el(".del").last().click();
  await layout();
  const data = await checkOutputs();
  assert.equal(data.example, undefined);
  assert.deepEqual(data.board[0].items, []);
  assert(!("items" in data.board[1]));
  assert.deepEqual(data.board[2].items, ["titan's resolve", "Other"]);
  assert.equal(await el("img").count(), 0);
  assert.deepEqual(await el("article").evaluateAll(nodes=>nodes.map(e=>e.dataset.item)), ["present","unknown","not_listed"]);
  await click("summary");
  await layout();
  await page.reload();
  assert(await el("#report").isHidden());
  assert.equal(await el(".name").inputValue(), "");
  await page.close();
  console.log("OK", width, "px: parity, export, blocked states, offline");
}

(async () => {
  run("meta-form", "--html", filename);
  const browser = await chromium.launch({headless:true, executablePath:process.env.CHROMIUM_PATH,
                                         args:["--disable-dev-shm-usage"]});
  try { for (const width of [360,430,1120]) await verify(browser,width); }
  finally {await browser.close();}
})().catch(e => {console.error(e); process.exitCode=1;});
