/**
 * Pase visual: rail nav + paneles + errores consola.
 * node scripts/visual_qa_nav.mjs  (requiere: npm i -D playwright@1.49.1 en frontend o npx)
 */
import { chromium } from "playwright";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, "..");
const BASE = process.env.GENESIS_FRONT_URL || "http://localhost:3000";
const OUT_DIR = path.join(ROOT, "docs", "qa_visual_screenshots");

/** [viewId, panelTestId, railGroup aria-label, nav data-testid] */
const VIEWS = [
  ["home", "hub-home-lov", null, null],
  ["foto", "crear-foto-panel", "Crear", "nav-foto"],
  ["i2v", "i2v-panel", "Crear", "nav-i2v"],
  ["t2v", "t2v-panel", "Crear", "nav-t2v"],
  ["extend", "extend-panel", "Crear", "nav-extend"],
  ["img_gen", "image-lab-panel", "Crear", "nav-img_gen"],
  ["narrative_prompt", "narrative-prompt-director", "Crear", "nav-narrative_prompt"],
  ["effects", "effects-panel-lov", "Laboratorio", "nav-effects"],
  ["upscale", "upscale-panel-lov", "Laboratorio", "nav-upscale"],
  ["sculptor", "sculptor-panel", "Laboratorio", "nav-sculptor"],
  ["camera_ia", "camera-angle-panel", "Laboratorio", "nav-camera_ia"],
  ["characters", "page-characters", "Personajes", "nav-characters"],
  ["gallery", "gallery-panel-lov", "Biblioteca", "nav-gallery"],
  ["queue", "page-queue", "Sistema", "nav-queue"],
  ["projects", "page-projects", "Proyectos", "nav-projects"],
  ["marketplace", "page-marketplace", "Biblioteca", "nav-marketplace"],
];

async function navTo(page, groupLabel, navTestId) {
  if (!navTestId) {
    await page.locator('[aria-label="Inicio"]').click();
    return;
  }
  if (groupLabel) {
    await page.locator(`[aria-label="${groupLabel}"]`).hover();
    await page.waitForTimeout(250);
  }
  await page.locator(`[data-testid="${navTestId}"]`).click({ timeout: 10000 });
}

fs.mkdirSync(OUT_DIR, { recursive: true });

const report = { base: BASE, views: [], console_errors: [], ok: true };

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });

page.on("console", (msg) => {
  if (msg.type() === "error") {
    const t = msg.text();
    if (/favicon|404.*\.map|webpack/i.test(t)) return;
    report.console_errors.push({ text: t.slice(0, 500), url: page.url() });
  }
});
page.on("pageerror", (err) => {
  report.console_errors.push({ text: String(err).slice(0, 500), url: page.url() });
});

try {
  await page.goto(BASE, { waitUntil: "domcontentloaded", timeout: 90000 });
  await page.waitForSelector('[data-testid="nav-rail-7"]', { timeout: 60000 });
} catch (e) {
  report.ok = false;
  report.fatal = `No carga ${BASE}: ${e}`;
  fs.writeFileSync(path.join(ROOT, "docs", "GENESIS_VISUAL_QA_2026-05-27.json"), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));
  await browser.close();
  process.exit(1);
}

for (const [viewId, panelTestId, groupLabel, navTestId] of VIEWS) {
  const entry = { view: viewId, opens: false, blank: false, notes: "" };
  try {
    await navTo(page, groupLabel, navTestId);
    await page.waitForTimeout(700);
    const el = page.locator(`[data-testid="${panelTestId}"]`).first();
    entry.opens = (await el.count()) > 0;
    if (entry.opens) {
      const box = await el.boundingBox();
      entry.blank = !box || box.height < 40;
    } else {
      entry.notes = (entry.notes || "") + ` panel ${panelTestId} ausente`;
      report.ok = false;
    }
    if (!entry.opens || entry.blank) {
      const shot = path.join(OUT_DIR, `${viewId}_issue.png`);
      await page.screenshot({ path: shot, fullPage: false });
      entry.screenshot = shot;
      report.ok = false;
    }
    if (viewId === "narrative_prompt") {
      const health = page.locator('[data-testid="director-engine-health"]');
      entry.director_health_visible = (await health.count()) > 0;
      if (!entry.director_health_visible) {
        report.ok = false;
        entry.notes += " director-engine-health no visible";
      }
    }
  } catch (e) {
    entry.notes = String(e).slice(0, 200);
    report.ok = false;
    await page.screenshot({ path: path.join(OUT_DIR, `${viewId}_error.png`) });
  }
  report.views.push(entry);
}

await page.screenshot({ path: path.join(OUT_DIR, "final.png") });
await browser.close();

const outJson = path.join(ROOT, "docs", "GENESIS_VISUAL_QA_2026-05-27.json");
fs.writeFileSync(outJson, JSON.stringify(report, null, 2));
const blockers = report.console_errors.filter((e) => !/Network Error|ERR_CONNECTION/i.test(e.text));
if (blockers.length > 8) report.ok = false;
console.log("Visual QA:", report.ok ? "OK" : "ISSUES", "->", outJson);
process.exit(report.ok ? 0 : 2);
