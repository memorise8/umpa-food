import { chromium } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";

const appUrl = process.env.QA_APP_URL ?? "http://127.0.0.1:8924";
const apiUrl = process.env.QA_API_URL ?? "http://127.0.0.1:8923";
const evidenceDir = path.resolve(
  process.cwd(),
  process.env.QA_EVIDENCE_DIR ?? "../../.omo/evidence/task-15",
);

await mkdir(evidenceDir, { recursive: true });
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 375, height: 900 } });
const runtimeErrors = [];
const requests = { check: 0, purchase: 0, shopping: 0 };
page.on("console", (message) => {
  if (message.type() === "error") runtimeErrors.push(`console: ${message.text()}`);
});
page.on("pageerror", (error) => runtimeErrors.push(`page: ${error.message}`));
page.on("request", (request) => {
  const url = request.url();
  if (request.method() === "PATCH" && url.includes("/shopping-list-items/")) {
    requests.check += 1;
  }
  if (request.method() === "POST" && url.endsWith("/api/purchases")) {
    requests.purchase += 1;
  }
  if (request.method() === "POST" && url.endsWith("/shopping-list")) {
    requests.shopping += 1;
  }
});

try {
  await page.goto(appUrl, { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "데모 시작하기" }).click();
  await page.getByText("데모 가족 불러옴").waitFor();
  await page.getByRole("tab", { name: "식단 조건" }).click();
  await page.getByLabel("식단 시작 월요일").fill("2026-07-27");
  await page.getByLabel("1주 식단 생성하기").click();
  await page.getByLabel("식단 생성 확인").click();
  await page.locator('[aria-label^="식사 상세 열기"]').first().waitFor();

  await page.route("**/api/meal-plans/*/shopping-list", (route) =>
    route.abort("internetdisconnected"),
  );
  await page.getByLabel("장보기 목록 만들기").click();
  await page.getByLabel("장보기 목록 다시 시도").waitFor();
  await page.getByText("인터넷 연결을 확인하고 다시 시도해 주세요.").waitFor();
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "shopping-offline-375.png"),
  });
  await page.unroute("**/api/meal-plans/*/shopping-list");

  const shoppingResponsePromise = page.waitForResponse(
    (response) =>
      response.request().method() === "POST"
      && response.url().endsWith("/shopping-list"),
  );
  await page.getByLabel("장보기 목록 다시 시도").click();
  const shoppingResponse = await shoppingResponsePromise;
  if (!shoppingResponse.ok()) {
    throw new TypeError(`shopping create failed: ${shoppingResponse.status()}`);
  }
  const shoppingList = await shoppingResponse.json();
  await page.getByLabel("장보기 비용 요약").waitFor();
  await page.getByLabel("장보기 비용 요약").scrollIntoViewIfNeeded();
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "shopping-summary-375.png"),
  });

  const firstItem = shoppingList.items[0];
  if (firstItem === undefined) throw new TypeError("shopping list is empty");
  const itemName = firstItem.ingredient_name;
  const check = page.getByLabel(`${itemName} 구매 완료 표시`);
  await check.scrollIntoViewIfNeeded();
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "shopping-item-math-375.png"),
  });
  const checkResponsePromise = page.waitForResponse(
    (response) =>
      response.request().method() === "PATCH"
      && response.url().includes(`/shopping-list-items/${firstItem.id}`),
  );
  await check.evaluate((element) => {
    element.click();
    element.click();
  });
  const checkResponse = await checkResponsePromise;
  if (!checkResponse.ok()) {
    throw new TypeError(`shopping check failed: ${checkResponse.status()}`);
  }
  await page.getByLabel(`${itemName} 구매 완료 해제`).waitFor();
  const shoppingReadbackResponse = await fetch(
    `${apiUrl}/api/shopping-lists/${shoppingList.id}`,
  );
  const shoppingReadback = await shoppingReadbackResponse.json();
  const checkedReadback = shoppingReadback.items.find(
    (item) => item.id === firstItem.id,
  );
  if (checkedReadback?.checked !== true || requests.check !== 1) {
    throw new TypeError("checked state did not persist exactly once");
  }

  await page.setViewportSize({ width: 768, height: 960 });
  const actualInput = page.getByRole("textbox", {
    exact: true,
    name: `${itemName} 실제 구매가`,
  });
  const actualSubmit = page.getByRole("button", {
    exact: true,
    name: `${itemName} 실제 구매가 반영`,
  });
  await actualInput.fill("-1");
  const invalidMessage = page.getByText("0원 이상의 숫자를 입력해 주세요.");
  await invalidMessage.waitFor();
  if (!(await actualSubmit.isDisabled()) || requests.purchase !== 0) {
    throw new TypeError("invalid actual price did not block submission");
  }
  await invalidMessage.scrollIntoViewIfNeeded();
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "invalid-actual-price-768.png"),
  });

  const actualPrice = firstItem.estimated_price_krw + 1_234;
  await actualInput.fill(String(actualPrice));
  const purchaseResponsePromise = page.waitForResponse(
    (response) =>
      response.request().method() === "POST"
      && response.url().endsWith("/api/purchases"),
  );
  await actualSubmit.evaluate((element) => {
    element.click();
    element.click();
  });
  const purchaseResponse = await purchaseResponsePromise;
  if (!purchaseResponse.ok()) {
    throw new TypeError(`purchase failed: ${purchaseResponse.status()}`);
  }
  await page.getByText("실제 구매가를 예상 합계에 반영했어요.").waitFor();
  if (requests.purchase !== 1) {
    throw new TypeError(`expected one purchase request, got ${requests.purchase}`);
  }
  const expectedForecast =
    shoppingList.total_estimated_price_krw
    - firstItem.estimated_price_krw
    + actualPrice;
  const summaryText = await page.getByLabel("장보기 비용 요약").innerText();
  const expectedForecastText = new Intl.NumberFormat("ko-KR", {
    currency: "KRW",
    maximumFractionDigits: 0,
    style: "currency",
  }).format(expectedForecast);
  if (!summaryText.includes(expectedForecastText)) {
    throw new TypeError("reconciled forecast did not change");
  }

  const historyResponse = await fetch(`${apiUrl}/api/purchases/history`);
  const history = await historyResponse.json();
  if (history.length !== 1 || history[0].actual_price_krw !== actualPrice) {
    throw new TypeError("purchase API readback did not match");
  }
  const bodyText = await page.locator("body").innerText();
  if (bodyText.includes("\uFFFD") || !bodyText.includes("이번 주 장보기")) {
    throw new TypeError("Korean text hydration is malformed");
  }
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.getByLabel("장보기 비용 요약").scrollIntoViewIfNeeded();
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "actual-price-summary-1280.png"),
  });
  await actualSubmit.evaluate((element) => {
    element.scrollIntoView({ block: "start" });
    const scrollingElement = element.closest('[style*="overflow"]');
    if (scrollingElement instanceof HTMLElement) {
      scrollingElement.scrollTop += 160;
    }
  });
  await page.waitForTimeout(100);
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "actual-price-item-1280.png"),
  });

  const unexpectedRuntimeErrors = runtimeErrors.filter(
    (message) => !message.includes("ERR_INTERNET_DISCONNECTED"),
  );
  const result = {
    actualPrice,
    checkedReadback: checkedReadback.checked,
    expectedForecast,
    historyCount: history.length,
    itemName,
    requests,
    runtimeErrors,
    unexpectedRuntimeErrors,
    shoppingListId: shoppingList.id,
    summaryText,
  };
  await writeFile(
    path.join(evidenceDir, "manual-readback.json"),
    `${JSON.stringify(result, null, 2)}\n`,
  );
  if (unexpectedRuntimeErrors.length > 0) {
    throw new TypeError(unexpectedRuntimeErrors.join("\n"));
  }
  process.stdout.write(`${JSON.stringify(result)}\n`);
} finally {
  await browser.close();
}
