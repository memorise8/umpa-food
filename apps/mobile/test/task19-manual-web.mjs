import { chromium } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";

const appUrl = process.env.QA_APP_URL ?? "http://127.0.0.1:8081";
const apiUrl = process.env.QA_API_URL ?? "http://127.0.0.1:8000";
const evidenceDir = path.resolve(
  process.cwd(),
  process.env.QA_EVIDENCE_DIR ?? "../../.omo/evidence/task-19/browser",
);
const weekStart = "2026-07-27";

await mkdir(evidenceDir, { recursive: true });
const browser = await chromium.launch({ channel: "chrome", headless: true });
const page = await browser.newPage({ viewport: { height: 900, width: 375 } });
const consoleErrors = [];
const pageErrors = [];
const requests = { history: 0, purchase: 0 };

page.on("console", (message) => {
  if (message.type() === "error") consoleErrors.push(message.text());
});
page.on("pageerror", (error) => pageErrors.push(error.message));
page.on("request", (request) => {
  if (request.url().includes("/api/price-history")) requests.history += 1;
  if (request.url().endsWith("/api/purchases")) requests.purchase += 1;
});

const screenshot = async (name) => {
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, name),
  });
};

try {
  await page.goto(appUrl, { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "데모 시작하기" }).click();
  await page.getByText("데모 가족 불러옴").waitFor();
  await page.getByRole("tab", { name: "식단 조건" }).click();
  await page.getByLabel("식단 시작 월요일").fill(weekStart);
  await page.getByLabel("1주 식단 생성하기").click();
  const generatePromise = page.waitForResponse(
    (response) =>
      response.request().method() === "POST"
      && response.url().endsWith("/api/meal-plans/generate"),
  );
  await page.getByLabel("식단 생성 확인").click();
  const generateResponse = await generatePromise;
  if (!generateResponse.ok()) {
    throw new TypeError(`식단 생성 실패: ${generateResponse.status()}`);
  }
  const plan = await generateResponse.json();

  const shoppingPromise = page.waitForResponse(
    (response) =>
      response.request().method() === "POST"
      && response.url().endsWith("/shopping-list"),
  );
  await page.getByLabel("장보기 목록 만들기").click();
  const shoppingResponse = await shoppingPromise;
  if (!shoppingResponse.ok()) {
    throw new TypeError(`장보기 목록 생성 실패: ${shoppingResponse.status()}`);
  }
  const shoppingList = await shoppingResponse.json();
  const item = shoppingList.items[0];
  if (item === undefined) throw new TypeError("장보기 항목이 없습니다.");
  await page.getByLabel("장보기 비용 요약").waitFor();
  await page.getByText(/가격 기준/).first().scrollIntoViewIfNeeded();
  await screenshot("01-estimate-and-source-375.png");

  for (const fixture of [
    { expires_at: "2026-07-20T00:00:00Z", quantity: 2 },
    { expires_at: "2026-07-29T00:00:00Z", quantity: 3 },
  ]) {
    const pantryResponse = await fetch(`${apiUrl}/api/pantry`, {
      body: JSON.stringify({
        ...fixture,
        household_id: shoppingList.household_id,
        ingredient_id: item.ingredient_id,
        storage_location: "refrigerator",
        unit: item.package_unit,
      }),
      headers: { "content-type": "application/json" },
      method: "POST",
    });
    if (!pantryResponse.ok) {
      throw new TypeError(`폐기 위험 픽스처 저장 실패: ${pantryResponse.status}`);
    }
  }

  const input = page.getByRole("textbox", {
    exact: true,
    name: `${item.ingredient_name} 실제 구매가`,
  });
  const submit = page.getByRole("button", {
    exact: true,
    name: `${item.ingredient_name} 실제 구매가 반영`,
  });
  await input.fill("-1");
  if (!(await submit.isDisabled()) || requests.purchase !== 0) {
    throw new TypeError("음수 구매가가 요청 전에 차단되지 않았습니다.");
  }
  await page.setViewportSize({ height: 960, width: 768 });
  await input.scrollIntoViewIfNeeded();
  await screenshot("02-negative-price-rejected-768.png");

  const actualPrice = item.estimated_price_krw + 1_234;
  await input.fill(String(actualPrice));
  const purchasePromise = page.waitForResponse(
    (response) =>
      response.request().method() === "POST"
      && response.url().endsWith("/api/purchases"),
  );
  const historyPromise = page.waitForResponse(
    (response) =>
      response.request().method() === "GET"
      && response.url().includes("/api/price-history"),
  );
  await submit.evaluate((element) => {
    element.click();
    element.click();
  });
  const [purchaseResponse, historyResponse] = await Promise.all([
    purchasePromise,
    historyPromise,
  ]);
  if (!purchaseResponse.ok() || !historyResponse.ok()) {
    throw new TypeError(
      `구매/이력 저장 실패: ${purchaseResponse.status()}/${historyResponse.status()}`,
    );
  }
  await page.getByText("실제 구매가를 예상 합계에 반영했어요.").waitFor();
  const historyCard = page.getByLabel("가격 기록과 폐기 위험");
  await historyCard.waitFor();
  const historyText = await historyCard.innerText();
  if (
    !historyText.includes(`${item.ingredient_name} ·`)
    || !historyText.includes("폐기 위험")
    || !historyText.includes("소비기한 지남")
    || !historyText.includes("3일 안에 소비 권장")
  ) {
    throw new TypeError(`가격/폐기 이력 표시 불일치: ${historyText}`);
  }

  const expectedForecast =
    shoppingList.total_estimated_price_krw - item.estimated_price_krw + actualPrice;
  const expectedBudgetDelta = plan.summary.weekly_budget_krw - expectedForecast;
  const summaryText = await page.getByLabel("장보기 비용 요약").innerText();
  const krw = (value) =>
    new Intl.NumberFormat("ko-KR", {
      currency: "KRW",
      maximumFractionDigits: 0,
      style: "currency",
    }).format(value);
  if (
    !summaryText.includes(krw(expectedForecast))
    || !summaryText.includes(`${expectedBudgetDelta >= 0 ? "+" : ""}${krw(expectedBudgetDelta)}`)
  ) {
    throw new TypeError(`예상 합계/예산 조정 불일치: ${summaryText}`);
  }
  if (requests.purchase !== 1 || requests.history !== 1) {
    throw new TypeError(`중복 요청이 발생했습니다: ${JSON.stringify(requests)}`);
  }

  await page.setViewportSize({ height: 900, width: 1280 });
  await historyCard.scrollIntoViewIfNeeded();
  await screenshot("03-history-reconciliation-1280.png");
  await page.setViewportSize({ height: 900, width: 375 });
  await historyCard.scrollIntoViewIfNeeded();
  await screenshot("04-history-reconciliation-375.png");

  const apiHistoryResponse = await fetch(
    `${apiUrl}/api/price-history?as_of=2026-07-27T23%3A59%3A59Z`,
  );
  const apiHistory = await apiHistoryResponse.json();
  const signalStatuses = new Set(
    apiHistory.pantry_signals.map((signal) => signal.status),
  );
  if (
    !apiHistoryResponse.ok
    || apiHistory.purchases[0]?.actual_price_krw !== actualPrice
    || !signalStatuses.has("expired")
    || !signalStatuses.has("expiring_soon")
  ) {
    throw new TypeError(`API 이력 readback 불일치: ${JSON.stringify(apiHistory)}`);
  }

  const result = {
    actualPrice,
    apiHistory,
    consoleErrors,
    expectedBudgetDelta,
    expectedForecast,
    historyText,
    pageErrors,
    requests,
    summaryText,
    viewports: ["375x900", "768x960", "1280x900"],
  };
  await writeFile(
    path.join(evidenceDir, "runtime-readback.json"),
    `${JSON.stringify(result, null, 2)}\n`,
  );
  if (consoleErrors.length > 0 || pageErrors.length > 0) {
    throw new TypeError([...consoleErrors, ...pageErrors].join("\n"));
  }
  process.stdout.write(`${JSON.stringify(result)}\n`);
} finally {
  await browser.close();
}
