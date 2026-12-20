// Try an update for real: one build installs another, as a player would.
//
//   node tools/try_update.mjs OLD_ZIP NEW_ZIP WORK_DIR
//
// The zips come from tools/build_exe.sh (or from GitHub, 1.1.0 and newer); NEW_ZIP has a higher version.
// WORK_DIR (outside the repository) must not exist: it gets a made-up install, made-up settings and a
// made-up GitHub on this PC. Nothing of the player's is read or written. Node 22 or newer.
import { execFileSync, spawn } from "node:child_process";
import { createHash } from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import path from "node:path";

const [oldZip, newZip, work] = process.argv.slice(2).map((name) => path.resolve(name));
if (!work || fs.existsSync(work)) throw new Error("usage: node tools/try_update.mjs OLD_ZIP NEW_ZIP WORK_DIR (a new folder)");
const versionOf = (zip) => path.basename(zip).match(/^CitizenTelemetryVoices-(.+)-windows\.zip$/)[1];
const [oldVersion, newVersion] = [versionOf(oldZip), versionOf(newZip)];
const app = path.join(work, "app", "CitizenTelemetryVoices");
const exe = path.join(app, "CitizenTelemetryVoices.exe");
const settings = path.join(work, "settings", "CitizenTelemetryVoices");
const DEBUG_PORT = 9412;
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

async function until(what, check, seconds = 90) {
  for (const end = Date.now() + seconds * 1000; Date.now() < end; await sleep(300)) {
    const value = await check().catch(() => null);
    if (value) return value;
  }
  throw new Error(`Timed out: ${what}`);
}

/** The tool's window, over the DevTools port. */
async function openPage(wanted) {
  return until(`the window of ${wanted}`, async () => {
    const pages = await (await fetch(`http://127.0.0.1:${DEBUG_PORT}/json`)).json();
    const socket = new WebSocket(pages.find((page) => page.type === "page").webSocketDebuggerUrl);
    await new Promise((open, fail) => Object.assign(socket, { onopen: open, onerror: fail }));
    let id = 0;
    const send = (method, params) =>
      new Promise((done) => {
        const mine = ++id;
        socket.addEventListener("message", (event) => {
          const message = JSON.parse(event.data);
          if (message.id === mine) done(message.result);
        });
        socket.send(JSON.stringify({ id: mine, method, params }));
      });
    const run = async (expression) => (await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true })).result.value;
    const page = {
      run,
      text: (name) => run(`document.getElementById("${name}").textContent`),
      picture: async (name) => fs.writeFileSync(path.join(work, name), Buffer.from((await send("Page.captureScreenshot", {})).data, "base64"))
    };
    if ((await page.text("version")) === `v${wanted}`) return page;
    socket.close();
    return null;
  });
}

const expect = (what, ok) => {
  console.log(`${ok ? "ok    " : "FAILED"} ${what}`);
  if (!ok) process.exitCode = 1;
};

fs.mkdirSync(path.dirname(app), { recursive: true });
execFileSync(path.join(process.env.SystemRoot, "System32", "tar.exe"), ["-xf", oldZip, "-C", path.dirname(app)]);
fs.writeFileSync(path.join(app, "my line.ogg"), "the player's");
fs.mkdirSync(settings, { recursive: true });
fs.writeFileSync(path.join(settings, "settings.json"), JSON.stringify({ checkUpdates: true, seen: "1.0.0" }));

const data = fs.readFileSync(newZip);
const asked = [];
const github = http.createServer((request, response) => {
  asked.push(request.url);
  const name = path.basename(newZip);
  const asset = {
    name,
    size: data.length,
    digest: `sha256:${createHash("sha256").update(data).digest("hex")}`,
    browser_download_url: `http://127.0.0.1:${github.address().port}/${name}`
  };
  response.end(request.url === "/releases" ? JSON.stringify([{ tag_name: `v${newVersion}`, assets: [asset] }]) : data);
});
await new Promise((ready) => github.listen(0, "127.0.0.1", ready));

spawn(exe, [], {
  cwd: app,
  detached: true,
  stdio: "ignore",
  env: {
    ...process.env,
    LOCALAPPDATA: path.join(work, "settings"),
    CTV_UPDATE_API: `http://127.0.0.1:${github.address().port}/releases`,
    WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS: `--remote-debugging-port=${DEBUG_PORT}`
  }
}).unref();

try {
  let page = await openPage(oldVersion);
  await until("the new version is offered", () => page.run(`!document.getElementById("update").hidden`));
  expect(`${oldVersion} offers ${newVersion}`, (await page.text("update-title")) === `VERSION ${newVersion} IS OUT`);
  expect("WHAT'S NEW is open", await page.run(`document.getElementById("news").open`));
  await page.picture("1-whats-new.png");
  await page.run(`document.getElementById("news-close").click()`);
  await sleep(500);
  await page.picture("2-offered.png");
  expect("nothing is downloaded before the click", asked.length === 1);
  await page.run(`document.getElementById("update-install").click()`);

  page = await openPage(newVersion);
  expect(`${newVersion} opened by itself`, true);
  await page.run(`document.getElementById("check-now").click()`);
  await until("CHECK NOW answers", async () => (await page.text("check-result")) === "YOU HAVE THE NEWEST VERSION");
  expect("it is the newest version", await page.run(`document.getElementById("update").hidden`));
  const leftovers = () => fs.readdirSync(app).filter((name) => name.endsWith(".old") || name === "_update");
  await until("the old files are removed", async () => leftovers().length === 0, 30).catch(() => {});
  expect(`no leftovers ${leftovers()}`, leftovers().length === 0);
  expect("the player's own file is kept", fs.readFileSync(path.join(app, "my line.ogg"), "utf8") === "the player's");
  await page.picture("3-updated.png");
} finally {
  // Only the windows started from WORK_DIR.
  const mine = `Get-Process CitizenTelemetryVoices -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path.StartsWith('${work.replaceAll("'", "''")}\\') } | ForEach-Object { [void]$_.CloseMainWindow() }`;
  execFileSync("powershell.exe", ["-NoProfile", "-Command", mine]);
  github.close();
  github.closeAllConnections();
}
