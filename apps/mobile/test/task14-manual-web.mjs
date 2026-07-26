import { chromium } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";

const appUrl = process.env.QA_APP_URL ?? "http://127.0.0.1:8914";
const apiUrl = process.env.QA_API_URL ?? "http://127.0.0.1:8913";
const evidenceDir = path.resolve(
  process.cwd(),
  process.env.QA_EVIDENCE_DIR ?? "../../.omo/evidence/task-14",
);
const fridayDate = "2026-07-31";

await mkdir(evidenceDir, { recursive: true });
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 375, height: 900 } });
const runtimeErrors = [];
const optimizeRequests = [];
page.on("console", (message) => {
  if (message.type() === "error") runtimeErrors.push(`console: ${message.text()}`);
});
page.on("pageerror", (error) => runtimeErrors.push(`page: ${error.message}`));
page.on("request", (request) => {
  if (request.url().endsWith("/optimize")) optimizeRequests.push(request.url());
});

const mealButtons = () => page.locator('[aria-label^="식사 상세 열기"]');
const findFridayDinner = (plan) => {
  const friday = plan.days.find((day) => day.plan_date === fridayDate);
  if (friday === undefined) throw new TypeError("Friday is missing");
  const dinner = friday.meals.find((meal) => meal.slot === "dinner");
  if (dinner === undefined) throw new TypeError("Friday dinner is missing");
  return dinner;
};

try {
  await page.goto(appUrl, { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "데모 시작하기" }).click();
  await page.getByText("데모 가족 불러옴").waitFor();
  await page.getByRole("tab", { name: "식단 조건" }).click();
  await page.getByLabel("식단 시작 월요일").fill("2026-07-27");
  await page.getByLabel("1주 식단 생성하기").click();
  const [generateResponse] = await Promise.all([
    page.waitForResponse((response) =>
      response.url().endsWith("/api/meal-plans/generate"),
    ),
    page.getByLabel("식단 생성 확인").click(),
  ]);
  const generatedPlan = await generateResponse.json();
  await mealButtons().first().waitFor();
  if ((await mealButtons().count()) !== 21) {
    throw new TypeError(`expected 21 meal slots, got ${await mealButtons().count()}`);
  }
  await mealButtons().first().scrollIntoViewIfNeeded();
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "calendar-375.png"),
  });

  await mealButtons().first().click();
  await page.getByText("조리 순서").waitFor();
  await page.getByLabel(/다른 메뉴 찾기$/).click();
  await page.getByText("바꿀 메뉴를 확인해 주세요").waitFor();
  await page.getByLabel("메뉴 교체 취소").click();
  await page.getByText("바꿀 메뉴를 확인해 주세요").waitFor({ state: "hidden" });

  await page.setViewportSize({ width: 768, height: 960 });
  const fridayButton = page.locator(
    '[aria-label^="식사 상세 열기 금요일 저녁"]',
  );
  await fridayButton.click();
  await page.getByText("조리 순서").waitFor();
  await page.getByText("조리 순서").scrollIntoViewIfNeeded();
  const fridayLabelBefore = await fridayButton.getAttribute("aria-label");
  if (fridayLabelBefore === null) throw new TypeError("Friday label is missing");
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "friday-detail-768.png"),
  });

  const [lockResponse] = await Promise.all([
    page.waitForResponse((response) => response.url().endsWith("/lock")),
    page.getByLabel("금요일 저녁 잠그기").click(),
  ]);
  if (!lockResponse.ok()) throw new TypeError(`lock failed: ${lockResponse.status()}`);
  await page.getByText("잠금됨").first().waitFor();
  const replacementButton = page.getByLabel("금요일 저녁 다른 메뉴 찾기");
  if (!(await replacementButton.isDisabled())) {
    throw new TypeError("locked replacement remained enabled");
  }

  const optimizeButton = page.getByLabel("잠금 유지하고 다시 최적화");
  const optimizeResponsePromise = page.waitForResponse((response) =>
    response.url().endsWith("/optimize"),
  );
  await optimizeButton.evaluate((element) => {
    element.click();
    element.click();
  });
  const optimizeResponse = await optimizeResponsePromise;
  if (!optimizeResponse.ok()) {
    throw new TypeError(`optimize failed: ${optimizeResponse.status()}`);
  }
  await page.waitForLoadState("networkidle");
  if (optimizeRequests.length !== 1) {
    throw new TypeError(`expected one optimize request, got ${optimizeRequests.length}`);
  }
  const optimizeRequestCountBeforeFallback = optimizeRequests.length;
  const optimizedPayload = await optimizeResponse.json();
  const readbackResponse = await fetch(
    `${apiUrl}/api/meal-plans/${generatedPlan.id}`,
  );
  if (!readbackResponse.ok) {
    throw new TypeError(`plan readback failed: ${readbackResponse.status}`);
  }
  const readbackPlan = await readbackResponse.json();
  const generatedFriday = findFridayDinner(generatedPlan);
  const optimizedFriday = findFridayDinner(optimizedPayload.meal_plan);
  const readbackFriday = findFridayDinner(readbackPlan);
  if (
    generatedFriday.recipe_id !== optimizedFriday.recipe_id
    || generatedFriday.recipe_id !== readbackFriday.recipe_id
    || !readbackFriday.locked
  ) {
    throw new TypeError("locked Friday dinner changed after optimization");
  }
  const fridayLabelAfter = await fridayButton.getAttribute("aria-label");
  if (fridayLabelAfter !== `${fridayLabelBefore} 잠금됨`) {
    throw new TypeError("Friday dinner DOM recipe changed");
  }

  await page.setViewportSize({ width: 1280, height: 900 });
  await fridayButton.scrollIntoViewIfNeeded();
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "locked-optimized-1280.png"),
  });
  const runtimeErrorsBeforeFallback = [...runtimeErrors];

  await page.route("**/api/meal-plans/*/optimize", (route) =>
    route.fulfill({
      body: JSON.stringify({
        error: { code: "OVER_BUDGET", message: "infeasible" },
      }),
      contentType: "application/json",
      status: 422,
    }),
  );
  await page.getByLabel("잠금 유지하고 다시 최적화").click();
  await page.getByText(
    "조건에 맞는 식단을 만들지 못했어요.\n기존 계획을 유지했어요.",
  ).waitFor();
  if ((await mealButtons().count()) !== 21) {
    throw new TypeError("visible plan disappeared after infeasible optimization");
  }
  await page.setViewportSize({ width: 375, height: 900 });
  await page.getByText(/기존 계획을 유지했어요/).scrollIntoViewIfNeeded();
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "optimization-error-375.png"),
  });
  await page.unroute("**/api/meal-plans/*/optimize");

  const [malformedResponse, staleResponse] = await Promise.all([
    fetch(`${apiUrl}/api/meal-plans/not-a-uuid`),
    fetch(`${apiUrl}/api/meal-plans/00000000-0000-4000-8000-000000000999`),
  ]);
  const result = {
    generatedFriday,
    fridayLabelAfter,
    fridayLabelBefore,
    malformedIdStatus: malformedResponse.status,
    optimizeRequestCount: optimizeRequests.length,
    optimizeRequestCountBeforeFallback,
    optimizedFriday,
    readbackFriday,
    runtimeErrors,
    runtimeErrorsBeforeFallback,
    slotCount: await mealButtons().count(),
    stalePlanStatus: staleResponse.status,
  };
  await writeFile(
    path.join(evidenceDir, "manual-readback.json"),
    `${JSON.stringify(result, null, 2)}\n`,
  );
  if (malformedResponse.status !== 422 || staleResponse.status !== 404) {
    throw new TypeError("malformed or stale plan probes returned unexpected status");
  }
  if (runtimeErrorsBeforeFallback.length > 0) {
    throw new TypeError(runtimeErrorsBeforeFallback.join("\n"));
  }
  process.stdout.write(`${JSON.stringify(result)}\n`);
} finally {
  await browser.close();
}
