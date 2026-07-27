import { chromium } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";

const appUrl = process.env.QA_APP_URL ?? "http://127.0.0.1:8971";
const apiUrl = process.env.QA_API_URL ?? "http://127.0.0.1:8970";
const evidenceDir = path.resolve(
  process.cwd(),
  process.env.QA_EVIDENCE_DIR ?? "../../.omo/evidence/task-18/visual",
);
const weekStart = "2026-07-27";

await mkdir(evidenceDir, { recursive: true });
const browser = await chromium.launch({ channel: "chrome", headless: true });
const page = await browser.newPage({ viewport: { width: 375, height: 900 } });
const consoleErrors = [];
const pageErrors = [];
const requestFailures = [];

page.on("console", (message) => {
  if (message.type() === "error") consoleErrors.push(message.text());
});
page.on("pageerror", (error) => pageErrors.push(error.message));
page.on("requestfailed", (request) => {
  requestFailures.push({
    failure: request.failure(),
    method: request.method(),
    url: request.url(),
  });
});

const screenshot = async (name) => {
  await page.screenshot({ path: path.join(evidenceDir, name) });
};

try {
  const pantryBefore = await fetch(`${apiUrl}/api/pantry`).then((response) =>
    response.json());
  await page.goto(appUrl, { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "데모 시작하기" }).click();
  await page.getByText("데모 가족 불러옴").waitFor();
  await page.getByRole("tab", { name: "식단 조건" }).click();
  await page.getByLabel("식단 시작 월요일").fill(weekStart);
  await page.getByLabel("4주 선택").click();
  await page.getByText("계획 기간").scrollIntoViewIfNeeded();
  await screenshot("01-four-week-selected-375.png");

  await page.setViewportSize({ width: 768, height: 960 });
  await page.getByLabel("4주 식단 생성하기").click();
  await page.getByText("4주 식단을 새로 생성할까요?").waitFor();
  await page.getByLabel("식단 생성 확인").scrollIntoViewIfNeeded();
  await screenshot("02-four-week-confirm-768.png");

  const generateRequestPromise = page.waitForRequest(
    (request) =>
      request.method() === "POST"
      && request.url().endsWith("/api/meal-plans/generate"),
    { timeout: 30_000 },
  );
  const generateResponsePromise = page.waitForResponse(
    (response) =>
      response.request().method() === "POST"
      && response.url().endsWith("/api/meal-plans/generate"),
    { timeout: 30_000 },
  );
  await page.getByLabel("식단 생성 확인").click();
  const [generateRequestRecord, generateResponse] = await Promise.all([
    generateRequestPromise,
    generateResponsePromise,
  ]);
  const generatePostData = generateRequestRecord.postData();
  const generateRequest = {
    method: generateRequestRecord.method(),
    postData: generatePostData,
    url: generateRequestRecord.url(),
  };
  const generatedPlan = await generateResponse.json();
  if (!generateResponse.ok()) {
    throw new TypeError(`4주 식단 생성 실패: ${generateResponse.status()}`);
  }
  if (
    generatedPlan.period_weeks !== 4
    || generatedPlan.days.length !== 28
  ) {
    throw new TypeError("4주 생성 계약이 28일을 반환하지 않았습니다.");
  }
  const totalSlots = generatedPlan.days.reduce(
    (total, day) => total + day.meals.length,
    0,
  );
  if (totalSlots !== 84) throw new TypeError(`식사 슬롯 수 불일치: ${totalSlots}`);
  await page.getByText("4주 식단을 준비했어요.").waitFor({ timeout: 30_000 });

  const mealButtons = page.locator('[aria-label^="식사 상세 열기"]');
  await mealButtons.first().waitFor();
  if (await mealButtons.count() !== 21) {
    throw new TypeError("한 주 화면에 21개 식사 슬롯이 보이지 않습니다.");
  }
  await page.setViewportSize({ width: 375, height: 900 });
  await page.getByLabel("4주 식단 요약").scrollIntoViewIfNeeded();
  await screenshot("03-first-week-375.png");

  await page.getByLabel("다음 주 보기").click();
  await page.getByLabel("2주차 / 4주").waitFor();
  await page.setViewportSize({ width: 768, height: 960 });
  await page.getByLabel("4주 식단 탐색").scrollIntoViewIfNeeded();
  await screenshot("04-second-week-768.png");

  await page.getByLabel("다음 주 보기").click();
  await page.getByLabel("다음 주 보기").click();
  await page.getByLabel("4주차 / 4주").waitFor();
  if (await mealButtons.count() !== 21) {
    throw new TypeError("4주차 화면에 21개 식사 슬롯이 보이지 않습니다.");
  }
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.getByLabel("4주 식단 탐색").scrollIntoViewIfNeeded();
  await screenshot("05-fourth-week-1280.png");

  const fourthWeekDinner = mealButtons.last();
  await fourthWeekDinner.click();
  await page.getByText("조리 순서").waitFor();
  const lockPromise = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" && response.url().endsWith("/lock"),
  );
  await page.locator('[aria-label$="잠그기"]').click();
  const lockResponse = await lockPromise;
  const lockedMeal = await lockResponse.json();
  if (!lockResponse.ok() || lockedMeal.locked !== true) {
    throw new TypeError("4주차 식사 잠금에 실패했습니다.");
  }

  const optimizePromise = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" && response.url().endsWith("/optimize"),
    { timeout: 45_000 },
  );
  await page.getByLabel("잠금 유지하고 다시 최적화").click();
  const optimizeResponse = await optimizePromise;
  const optimized = await optimizeResponse.json();
  if (!optimizeResponse.ok()) {
    throw new TypeError(`4주 식단 최적화 실패: ${optimizeResponse.status()}`);
  }
  const retained = optimized.meal_plan.days
    .flatMap((day) => day.meals)
    .find((meal) => meal.id === lockedMeal.id);
  if (
    retained?.locked !== true
    || retained.recipe_id !== lockedMeal.recipe_id
  ) {
    throw new TypeError("잠근 4주차 식사가 최적화 후 유지되지 않았습니다.");
  }
  await page.getByText("잠금됨").last().scrollIntoViewIfNeeded();
  await screenshot("06-fourth-week-lock-retained-1280.png");

  const budgetResponse = await fetch(`${apiUrl}/api/household`, {
    body: JSON.stringify({ monthly_budget_krw: 1 }),
    headers: { "content-type": "application/json" },
    method: "PATCH",
  });
  if (!budgetResponse.ok) throw new TypeError("테스트 예산 설정에 실패했습니다.");
  const infeasiblePromise = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" && response.url().endsWith("/optimize"),
    { timeout: 45_000 },
  );
  await page.getByLabel("잠금 유지하고 다시 최적화").click();
  const infeasibleResponse = await infeasiblePromise;
  const infeasibleError = await infeasibleResponse.json();
  if (
    infeasibleResponse.status() !== 422
    || infeasibleError.error?.code !== "OVER_BUDGET"
  ) {
    throw new TypeError("잠금 불가능 시나리오가 typed error를 반환하지 않았습니다.");
  }
  await page.getByLabel("식단 최적화 다시 시도").waitFor();
  if (await mealButtons.count() !== 21) {
    throw new TypeError("최적화 실패 후 현재 주 식단이 유지되지 않았습니다.");
  }
  await page.setViewportSize({ width: 375, height: 900 });
  await page.getByLabel("식단 최적화 다시 시도").scrollIntoViewIfNeeded();
  await screenshot("07-infeasible-lock-error-375.png");

  const malformedResponse = await fetch(`${apiUrl}/api/meal-plans/generate`, {
    body: JSON.stringify({ period_weeks: 2, week_start: weekStart }),
    headers: { "content-type": "application/json" },
    method: "POST",
  });
  const malformedError = await malformedResponse.json();
  const pantryAfter = await fetch(`${apiUrl}/api/pantry`).then((response) =>
    response.json());
  if (
    malformedResponse.status !== 422
    || malformedError.error?.code !== "VALIDATION_ERROR"
  ) {
    throw new TypeError("잘못된 기간 요청이 typed validation error가 아닙니다.");
  }
  if (JSON.stringify(pantryBefore) !== JSON.stringify(pantryAfter)) {
    throw new TypeError("식단 생성이 팬트리 수량을 변경했습니다.");
  }
  const unexpectedConsoleErrors = consoleErrors.filter(
    (message) =>
      message
      !== "Failed to load resource: the server responded with a status of 422 (Unprocessable Entity)",
  );
  if (unexpectedConsoleErrors.length > 0 || pageErrors.length > 0) {
    throw new TypeError([...unexpectedConsoleErrors, ...pageErrors].join("\n"));
  }

  await writeFile(
    path.join(evidenceDir, "manual-readback.json"),
    `${JSON.stringify(
      {
        consoleErrors,
        differences: optimized.differences,
        generateRequest,
        generatedDays: generatedPlan.days.length,
        generatedSlots: totalSlots,
        infeasibleError,
        lockedMeal,
        malformedError,
        pageErrors,
        pantryUnchanged: true,
        periodWeeks: generatedPlan.period_weeks,
        retained,
      },
      null,
      2,
    )}\n`,
  );
} finally {
  await writeFile(
    path.join(evidenceDir, "manual-diagnostics.json"),
    `${JSON.stringify({ consoleErrors, pageErrors, requestFailures }, null, 2)}\n`,
  );
  await browser.close();
}
