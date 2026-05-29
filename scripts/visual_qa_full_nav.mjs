/**
 * QA visual completa — todas las entradas NAV_EQUIVALENCE + topbar básico.
 */
import { chromium } from "playwright";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, "..");
const BASE = process.env.GENESIS_FRONT_URL || "http://localhost:3000";
const OUT_DIR = path.join(ROOT, "docs", "qa_visual_screenshots");

/** viewId, panel selector, rail group, nav testid, tipo esperado */
const VIEWS = [
  ["home", "hub-home-lov", null, null, "hub"],
  ["foto", "crear-foto-panel", "Crear", "nav-foto", "real"],
  ["stub_soul_portrait", "lovable-stub-stub_soul_portrait", "Crear", "nav-stub_soul_portrait", "stub"],
  ["oneiric", "page-oneiric", "Crear", "nav-oneiric", "hub"],
  ["i2v", "i2v-panel", "Crear", "nav-i2v", "real"],
  ["t2v", "t2v-panel", "Crear", "nav-t2v", "real"],
  ["extend", "extend-panel", "Crear", "nav-extend", "real"],
  ["img_gen", "image-lab-panel", "Crear", "nav-img_gen", "real"],
  ["narrative_prompt", "narrative-prompt-director", "Crear", "nav-narrative_prompt", "real"],
  ["effects", "effects-panel-lov", "Laboratorio", "nav-effects", "real"],
  ["upscale", "upscale-panel-lov", "Laboratorio", "nav-upscale", "real"],
  ["stub_focus_stacking", "lovable-stub-stub_focus_stacking", "Laboratorio", "nav-stub_focus_stacking", "stub"],
  ["camera_ia", "camera-angle-panel", "Laboratorio", "nav-camera_ia", "real"],
  ["sculptor", "sculptor-panel", "Laboratorio", "nav-sculptor", "real"],
  ["personalizador", "personalizador-panel", "Laboratorio", "nav-personalizador", "real"],
  ["artist_styles", "artist-styles-panel-lov", "Referentes", "nav-artist_styles", "real"],
  ["ref_collections", "page-ref-collections", "Referentes", "nav-ref_collections", "hub"],
  ["ref_movements", "page-ref-movements", "Referentes", "nav-ref_movements", "hub"],
  ["characters", "page-characters", "Personajes", "nav-characters", "real"],
  ["training", "training-panel", "Personajes", "nav-training", "real"],
  ["continuity", "page-continuity", "Personajes", "nav-continuity", "hub"],
  ["projects", "page-projects", "Proyectos", "nav-projects", "hub"],
  ["story_bible", "page-story-bible", "Proyectos", "nav-story_bible", "hub"],
  ["review_room", "page-review-room", "Proyectos", "nav-review_room", "hub"],
  ["export_studio", "page-export-studio", "Proyectos", "nav-export_studio", "hub"],
  ["books", "page-books", "Proyectos", "nav-books", "hub"],
  ["craft_library", "page-craft-library", "Biblioteca", "nav-craft_library", "hub"],
  ["gallery", "gallery-panel-lov", "Biblioteca", "nav-gallery", "real"],
  ["assets", "assets-repository-panel", "Biblioteca", "nav-assets", "hub"],
  ["marketplace", "page-marketplace", "Biblioteca", "nav-marketplace", "real"],
  ["queue", "page-queue", "Sistema", "nav-queue", "hub"],
  ["settings_hub", "page-settings-hub", "Sistema", "nav-settings_hub", "hub"],
  ["appearance_hub", "page-appearance-hub", "Sistema", "nav-appearance_hub", "hub"],
  ["academia", "page-academia", "Sistema", "nav-academia", "hub"],
];

async function navTo(page, groupLabel, navTestId) {
  if (!navTestId) {
    await page.locator('[aria-label="Inicio"]').click();
    return;
  }
  if (groupLabel) {
    await page.locator(`[aria-label="${groupLabel}"]`).first().hover();
    await page.waitForTimeout(220);
  }
  await page.locator(`[data-testid="${navTestId}"]`).click({ timeout: 12000 });
}

fs.mkdirSync(OUT_DIR, { recursive: true });
const report = {
  generated_at: new Date().toISOString(),
  base: BASE,
  navigation: [],
  topbar: {},
  console_errors: [],
  hydration_warnings: [],
  ok: true,
};

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });

page.on("console", (msg) => {
  const t = msg.text();
  if (msg.type() === "error" && !/favicon|\.map|webpack/i.test(t)) {
    report.console_errors.push({ text: t.slice(0, 600), url: page.url() });
  }
  if (/hydration/i.test(t)) report.hydration_warnings.push(t.slice(0, 400));
});
page.on("pageerror", (err) => {
  report.console_errors.push({ text: String(err).slice(0, 600), url: page.url() });
});

try {
  await page.goto(BASE, { waitUntil: "domcontentloaded", timeout: 90000 });
  await page.waitForSelector('[data-testid="nav-rail-7"]', { timeout: 60000 });
  report.topbar.shell = true;
  report.topbar.theme_toggle = (await page.locator('[data-testid="theme-toggle"], button[title*="tema" i]').count()) > 0;
} catch (e) {
  report.ok = false;
  report.fatal = String(e);
  fs.writeFileSync(path.join(ROOT, "docs", "GENESIS_VISUAL_QA_FULL_2026-05-27.json"), JSON.stringify(report, null, 2));
  await browser.close();
  process.exit(1);
}

for (const [viewId, panelTestId, groupLabel, navTestId, tipo] of VIEWS) {
  const entry = {
    view: viewId,
    tipo,
    opens: false,
    blank: false,
    status: "fail",
    notes: "",
  };
  try {
    await navTo(page, groupLabel, navTestId);
    await page.waitForTimeout(650);
    const el = page.locator(`[data-testid="${panelTestId}"]`).first();
    entry.opens = (await el.count()) > 0;
    if (entry.opens) {
      const box = await el.boundingBox();
      entry.blank = !box || box.height < 32;
    }
    if (tipo === "stub" && entry.opens) {
      const honest = page.locator('[data-testid="stub-future-module-note"]');
      entry.stub_honest = (await honest.count()) > 0;
      if (!entry.stub_honest) entry.notes += "stub sin nota preview; ";
    }
    if (viewId === "narrative_prompt") {
      entry.director_health = (await page.locator('[data-testid="director-engine-health"]').count()) > 0;
    }
    if (viewId === "img_gen") {
      const fluxTab = page.locator('[data-testid="flux-prompt"], [data-testid="flux-generate"]');
      entry.flux_controls = (await fluxTab.count()) > 0;
    }
    entry.status = entry.opens && !entry.blank ? "ok" : entry.opens ? "warning" : "fail";
    if (entry.status !== "ok") {
      report.ok = false;
      await page.screenshot({ path: path.join(OUT_DIR, `${viewId}_issue.png`) });
      entry.screenshot = `${viewId}_issue.png`;
    }
  } catch (e) {
    entry.status = "fail";
    entry.notes = String(e).slice(0, 250);
    report.ok = false;
    await page.screenshot({ path: path.join(OUT_DIR, `${viewId}_error.png`) });
  }
  report.navigation.push(entry);
}

report.hybrid_ready = { status: "fail", checks: {} };
try {
  await navTo(page, "Sistema", "nav-settings_hub");
  await page.waitForTimeout(700);
  const checks = {
    settings_hub: (await page.locator('[data-testid="page-settings-hub"]').count()) > 0,
    external_providers: (await page.locator('[data-testid="external-providers-panel"]').count()) > 0,
    runtime_checker: (await page.locator('[data-testid="studio-runtime-checker"]').count()) > 0,
  };
  const engineBtn = page.getByRole("button", { name: /diálogo de motor/i });
  if ((await engineBtn.count()) > 0) {
    await engineBtn.first().click({ timeout: 8000 });
    await page.waitForTimeout(500);
  }
  checks.engine_dialog = (await page.locator('[data-testid="engine-dialog-backdrop"]').count()) > 0;
  checks.engine_external_providers = (await page.locator('[data-testid="engine-dialog-external-providers"]').count()) > 0;
  if (checks.engine_dialog) {
    await page.locator('[data-testid="engine-dialog-close"]').click({ timeout: 5000 }).catch(() => {});
  }
  const bodyText = await page.locator("body").innerText();
  checks.no_white_screen = bodyText.trim().length > 80;
  report.hybrid_ready.checks = checks;
  report.hybrid_ready.status = Object.values(checks).every(Boolean) ? "ok" : "fail";
  if (report.hybrid_ready.status !== "ok") {
    report.ok = false;
    await page.screenshot({ path: path.join(OUT_DIR, "hybrid_ready_issue.png") });
  }
} catch (e) {
  report.hybrid_ready.error = String(e).slice(0, 300);
  report.ok = false;
}

const blockingErrors = report.console_errors.filter(
  (e) => /ReferenceError|TypeError|is not defined|Cannot read properties/i.test(e.text),
);
report.blocking_console_errors = blockingErrors;
if (blockingErrors.length) report.ok = false;

await browser.close();
const outPath = path.join(ROOT, "docs", "GENESIS_VISUAL_QA_FULL_2026-05-27.json");
fs.writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log("Full visual QA:", report.ok ? "OK" : "ISSUES", outPath);
if (report.hybrid_ready) {
  console.log("Hybrid-ready:", report.hybrid_ready.status, report.hybrid_ready.checks || report.hybrid_ready.error);
}
console.log("Blocking console errors:", blockingErrors.length);
process.exit(report.ok ? 0 : 2);
