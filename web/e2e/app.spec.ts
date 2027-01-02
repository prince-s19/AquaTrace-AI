import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const ROUTES = [
  "/",
  "/map/",
  "/scenario/",
  "/sites/hooghly_mouth/",
  "/methods/",
  "/downloads/",
  "/status/",
  "/about/",
  "/settings/",
];

test.describe("B12 Coastal risk map E2E & WCAG 2.1 AA", () => {
  test("landing page credits Prince & Team, renders textures & motion, and Get Started redirects to /map/", async ({
    page,
  }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { level: 1, name: "AquaTrace AI" })).toBeVisible();
    await expect(page.locator(".landing-scroll-progress")).toBeAttached();
    await expect(page.locator(".landing-halftone-layer")).toBeAttached();
    await expect(page.locator(".landing-dither-edge")).toBeAttached();
    await expect(page.locator(".landing-motion-blur")).toBeAttached();
    await expect(page.locator(".landing-grain")).toBeAttached();
    await expect(page.locator(".landing-strata-chip")).toHaveCount(5);
    await expect(page.getByRole("button", { name: /Pause background slideshow/i })).toBeVisible();
    await page.getByRole("button", { name: /Show slide 2/i }).click();
    await expect(page.getByText(/East coast shoreline/i)).toBeVisible();
    const creditLink = page.getByRole("link", { name: "Prince & Team" });
    await expect(creditLink).toBeVisible();
    await expect(creditLink).toHaveAttribute("href", "https://buildbyprince.framer.website/");
    const body = await page.locator("body").innerText();
    expect(body).not.toMatch(/Anu Priya/i);

    await page.getByRole("link", { name: "Get Started" }).first().click();
    await expect(page).toHaveURL(/\/map\/$/);
    await expect(page.getByRole("heading", { level: 1, name: "Coastal risk map" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Prince & Team" })).toHaveCount(0);

    await page.goto("/about/");
    await expect(page.getByRole("link", { name: "Prince & Team" })).toBeVisible();
  });

  test("map page shows 24 sites, OSM attribution, freshness badge, slider, filters & default-off surface", async ({
    page,
  }) => {
    await page.goto("/map/");
    await expect(page.getByRole("heading", { level: 1, name: "Coastal risk map" })).toBeVisible();
    await expect(page.getByText("Updated monthly (scheduled)").first()).toBeVisible();
    await expect(page.getByText(/OpenStreetMap contributors/i).first()).toBeVisible();
    await expect(page.getByText("24 of 24 sites")).toBeVisible();

    // Interpolated surface MUST be off by default.
    const surfaceToggle = page.getByLabel("Interpolated preview");
    await expect(surfaceToggle).not.toBeChecked();

    // Move monthly slider to 2025-01 (index 0) -> unscored boundary lag notice appears.
    const slider = page.getByLabel(/Composite month/);
    await slider.fill("0");
    await expect(page.getByText(/2025-01/i).first()).toBeVisible();
    await expect(page.getByText(/unscored: 1-month and 2-month lag/i)).toBeVisible();

    // Filter by Coastal stratum = large_river_mouth -> 6 sites.
    await page.getByLabel("Coastal stratum").selectOption("large_river_mouth");
    await expect(page.getByText("6 of 24 sites")).toBeVisible();

    // Toggle interpolated preview on -> disclaimer appears.
    await surfaceToggle.check();
    await expect(page.getByText(/Interpolated preview from 24 points/i)).toBeVisible();
  });

  test("methods page lists limitations BEFORE validation results", async ({ page }) => {
    await page.goto("/methods/");
    const headings = await page.locator("h2").allTextContents();
    const limitsIdx = headings.findIndex((h) => /limitations/i.test(h));
    const validationIdx = headings.findIndex((h) => /validation/i.test(h));
    expect(limitsIdx).toBeGreaterThanOrEqual(0);
    expect(validationIdx).toBeGreaterThan(limitsIdx);
    // Ensure banned unverified references never appear.
    const body = await page.locator("body").innerText();
    expect(body).not.toMatch(/Kumar.*2022|Xu.*2021|Ravi.*2018/i);
  });

  test("site detail page renders chart, 12-month table alternative, and non-causal note", async ({
    page,
  }) => {
    await page.goto("/sites/hooghly_mouth/");
    await expect(page.getByRole("heading", { level: 1, name: "Hooghly" })).toBeVisible();
    await expect(
      page.getByRole("heading", { level: 2, name: "What this site record cannot show" }),
    ).toBeVisible();
    await expect(page.getByText(/no_gauge_access/i)).toBeVisible();
    await expect(page.getByText(/not causal proof of pollution/i)).toBeVisible();
    const rows = page.locator("table").first().locator("tbody tr");
    await expect(rows).toHaveCount(12);
  });

  test("downloads page links valid verified files", async ({ request }) => {
    const resJson = await request.get("/release/results.json");
    expect(resJson.ok()).toBeTruthy();
    const doc = await resJson.json();
    expect(doc.records).toHaveLength(288);

    const resGeo = await request.get("/release/sites.geojson");
    expect(resGeo.ok()).toBeTruthy();
    const geo = await resGeo.json();
    expect(geo.features).toHaveLength(24);

    const resCsv = await request.get("/release/aquatrace-results.csv");
    expect(resCsv.ok()).toBeTruthy();
    const csvLines = (await resCsv.text()).trim().split("\n");
    expect(csvLines).toHaveLength(289);

    const manifestRes = await request.get("/manifest.webmanifest");
    expect(manifestRes.ok()).toBeTruthy();
    const manifest = await manifestRes.json();
    expect(manifest.start_url).toBe("/map/");

    const iconRes = await request.get("/icon.svg");
    expect(iconRes.ok()).toBeTruthy();

    const swRes = await request.get("/sw.js");
    expect(swRes.ok()).toBeTruthy();
  });

  test("B16a scenario page shows honest offline notice when service URL is unconfigured", async ({
    page,
  }) => {
    await page.goto("/scenario/");
    await expect(
      page.getByRole("heading", { level: 1, name: "Scenario sensitivity check" }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Run scenario check" }).click();
    await expect(page.getByText(/no scenario score was generated locally/i)).toBeVisible();
  });

  test("B16c print report button hides chrome in emulated print media", async ({ page }) => {
    await page.goto("/sites/hooghly_mouth/");
    await expect(page.getByRole("button", { name: "Print or save PDF report" })).toBeVisible();
    await page.emulateMedia({ media: "print" });
    await expect(page.getByRole("button", { name: "Print or save PDF report" })).toBeHidden();
    await expect(page.getByRole("heading", { level: 1, name: "Hooghly" })).toBeVisible();
  });

  test("B16d English is default, Tamil toggle is tucked in /settings/ and keeps 0 axe AA violations", async ({
    page,
  }) => {
    await page.goto("/map/");
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
    await expect(page.locator('button:visible:has-text("தமிழ்")')).toHaveCount(0);

    await page.locator('a[href="/settings/"]:visible').first().click();
    await expect(page).toHaveURL(/\/settings\/$/);
    await expect(page.getByRole("heading", { level: 1, name: "Settings" })).toBeVisible();
    await page.getByRole("button", { name: /தமிழ்/ }).click();
    await expect(page.locator("html")).toHaveAttribute("lang", "ta");

    await page.goto("/map/");
    await expect(page.locator("html")).toHaveAttribute("lang", "ta");
    await expect(page.getByRole("heading", { level: 1, name: "கடலோர இடர் வரைபடம்" })).toBeVisible();

    const taAxe = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
      .exclude(".leaflet-tile-pane")
      .analyze();
    expect(taAxe.violations).toEqual([]);

    await page.locator('a[href="/settings/"]:visible').first().click();
    await page.getByRole("button", { name: "English (Default)", exact: true }).click();
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
  });

  test("M3 dark theme keeps 0 axe WCAG 2.1 AA violations and no external font/script CDNs fire", async ({
    page,
  }) => {
    const blockedExternal: string[] = [];
    await page.route("**/*", (route) => {
      const url = route.request().url();
      if (
        url.startsWith("http://127.0.0.1:4173") ||
        url.startsWith("data:") ||
        url.startsWith("blob:")
      ) {
        return route.continue();
      }
      // Allow OpenStreetMap map tiles only; fail on any external font/script/CDN!
      if (url.startsWith("https://tile.openstreetmap.org/")) {
        return route.abort();
      }
      blockedExternal.push(url);
      return route.abort();
    });

    await page.goto("/map/", { waitUntil: "domcontentloaded" });
    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
    await page.locator('button[aria-label="Dark"]:visible, button:visible:has-text("Dark")').first().click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    const darkAxe = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
      .exclude(".leaflet-tile-pane")
      .analyze();
    expect(darkAxe.violations).toEqual([]);
    expect(blockedExternal).toEqual([]);
  });

  test("Compare two sites drawer and 11-stage pipeline render under reduced motion", async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/map/");
    await expect(page.locator(".pipeline-stage")).toHaveCount(11);
    await page.getByRole("button", { name: "Compare site" }).click();
    await page.locator("table").getByRole("button", { name: "Mahanadi (False Point)" }).click();
    await page.getByRole("button", { name: "Compare site" }).click();
    await expect(page.getByRole("heading", { name: /Compare two sites/i })).toBeVisible();
  });

  test("Downloads copy checksum button announces confirmation", async ({ page }) => {
    await page.goto("/downloads/");
    await page.getByRole("button", { name: "Copy checksum" }).first().click();
    await expect(page.getByRole("button", { name: "Checksum copied" })).toBeVisible();
  });

  test("Aqua AI floating assistant reads screen context, refuses off-topic, compares sites, and passes axe AA", async ({
    page,
  }) => {
    await page.goto("/map/");
    const launcher = page.getByRole("button", { name: /Open Aqua AI assistant/i });
    await expect(launcher).toBeVisible();
    await launcher.click();

    const dialog = page.getByRole("dialog", { name: /Aqua AI/i });
    await expect(dialog).toBeVisible();
    await expect(dialog.getByText(/\/map\//)).toBeVisible();

    // Info icon popover holds scope note cleanly
    await dialog.getByRole("button", { name: /About Aqua AI scope/i }).click();
    await expect(dialog.getByText(/Strict scope: verified release data/i)).toBeVisible();
    await dialog.getByRole("button", { name: /About Aqua AI scope/i }).click();

    // Screen-aware walkthrough via live POST /api/chat/
    await dialog.getByRole("button", { name: "Explain", exact: true }).click();
    await expect(dialog.getByText(/Coastal risk map workspace/i)).toBeVisible({ timeout: 20000 });

    // Strict guardrail refusal for off-topic query
    const input = dialog.getByLabel(/Ask Aqua AI/i);
    await input.fill("Write a pasta recipe");
    await dialog.getByRole("button", { name: "Send question" }).click();
    await expect(dialog.getByText(/I can only answer questions about AquaTrace AI/i)).toBeVisible({
      timeout: 15000,
    });

    // Two-site compare card directly in chat
    await input.fill("Compare Hooghly and Chennai");
    await dialog.getByRole("button", { name: "Send question" }).click();
    await expect(dialog.locator(".beacon-compare-card")).toHaveCount(2, { timeout: 20000 });

    // Accessibility with Aqua AI drawer open
    const chatAxe = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
      .exclude(".leaflet-tile-pane")
      .analyze();
    expect(chatAxe.violations).toEqual([]);

    // Escape closes Aqua AI cleanly
    await page.keyboard.press("Escape");
    await expect(dialog).toBeHidden();

    // Hidden in print media
    await page.emulateMedia({ media: "print" });
    await expect(launcher).toBeHidden();
  });

  for (const route of ROUTES) {
    test(`axe WCAG 2.1 AA reports 0 violations on ${route}`, async ({ page }) => {
      await page.goto(route);
      // Wait briefly for Leaflet client map hydration on map route.
      if (route === "/map/") {
        await page.waitForTimeout(800);
      }
      const results = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
        // Exclude external OSM tile images from contrast checks if offline in CI.
        .exclude(".leaflet-tile-pane")
        .analyze();
      expect(results.violations).toEqual([]);
    });
  }
});
