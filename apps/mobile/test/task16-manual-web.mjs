import { chromium } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";

const appUrl = process.env.QA_APP_URL ?? "http://127.0.0.1:8961";
const apiUrl = process.env.QA_API_URL ?? "http://127.0.0.1:8960";
const evidenceDir = path.resolve(
  process.cwd(),
  process.env.QA_EVIDENCE_DIR ?? "../../.omo/evidence/task-16",
);
const weekStart = "2026-07-27";
const fridayDate = "2026-07-31";

await mkdir(evidenceDir, { recursive: true });
const browser = await chromium.launch({ channel: "chrome", headless: true });
const page = await browser.newPage({ viewport: { width: 375, height: 900 } });
const pageErrors = [];
const consoleErrors = [];
const requestCounts = { check: 0, optimize: 0, purchase: 0, shopping: 0 };

page.on("pageerror", (error) => pageErrors.push(error.message));
page.on("console", (message) => {
  if (message.type() === "error") consoleErrors.push(message.text());
});
page.on("request", (request) => {
  const url = request.url();
  if (request.method() === "PATCH" && url.includes("/shopping-list-items/")) {
    requestCounts.check += 1;
  }
  if (request.method() === "POST" && url.endsWith("/optimize")) {
    requestCounts.optimize += 1;
  }
  if (request.method() === "POST" && url.endsWith("/api/purchases")) {
    requestCounts.purchase += 1;
  }
  if (request.method() === "POST" && url.endsWith("/shopping-list")) {
    requestCounts.shopping += 1;
  }
});

const screenshot = async (name) => {
  await page.screenshot({ path: path.join(evidenceDir, name) });
};

const assertFullyInViewport = async (locator, label) => {
  const bounds = await locator.evaluate((element) => {
    const rect = element.getBoundingClientRect();
    return { bottom: rect.bottom, top: rect.top, viewportHeight: window.innerHeight };
  });
  if (bounds.top < 0 || bounds.bottom > bounds.viewportHeight) {
    throw new TypeError(`${label}가 캡처 영역 밖에 있습니다: ${JSON.stringify(bounds)}`);
  }
};

const centerAfterLayoutSettles = async (locator, label) => {
  await locator.evaluate((element) =>
    element.scrollIntoView({ block: "center", inline: "nearest" }));
  await page.evaluate(() =>
    new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  await locator.evaluate((element) =>
    element.scrollIntoView({ block: "center", inline: "nearest" }));
  await assertFullyInViewport(locator, label);
};

const addPantryItem = async ({ name, quantity, storage, unit }) => {
  await page.getByRole("button", { name: "재료 추가하기" }).click();
  await page.getByLabel("재료 이름").fill(name);
  await page.getByLabel("수량").fill(quantity);
  await page.getByLabel("단위").fill(unit);
  await page.getByRole("button", { name: storage }).click();
  const responsePromise = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" && response.url().endsWith("/api/pantry"),
  );
  await page.getByRole("button", { name: "저장하기" }).click();
  const response = await responsePromise;
  if (!response.ok()) throw new TypeError(`${name} 저장 실패: ${response.status()}`);
  await page.getByText(name, { exact: true }).waitFor();
};

const fridayDinner = (plan) => {
  const day = plan.days.find((candidate) => candidate.plan_date === fridayDate);
  const meal = day?.meals.find((candidate) => candidate.slot === "dinner");
  if (meal === undefined) throw new TypeError("금요일 저녁 식사가 없습니다.");
  return meal;
};

try {
  await page.goto(`${appUrl}/settings`, { waitUntil: "networkidle" });
  await page.getByLabel("구성원 이름 (쉼표로 구분)").fill("엄마, 아빠, 민준, 서연");
  await page.getByLabel("가족 구성원 수").fill("4");
  await page.getByLabel("월 식비 예산 (원)").fill("800000");
  await page.getByLabel("선호 요리 (쉼표로 구분)").fill("한식, 간편식, 면요리");
  const settingsPromise = page.waitForResponse(
    (response) =>
      response.request().method() === "PATCH" && response.url().endsWith("/api/household"),
  );
  await page.getByRole("button", { name: "설정 저장" }).click();
  const settingsResponse = await settingsPromise;
  if (!settingsResponse.ok()) {
    throw new TypeError(`가족 설정 저장 실패: ${settingsResponse.status()}`);
  }
  await page.getByText("설정을 저장했어요.").waitFor();
  await page.getByText("현재 월 식비 예산").scrollIntoViewIfNeeded();
  await screenshot("01-household-settings-375.png");

  await page.goto(appUrl, { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "데모 시작하기" }).click();
  await page.getByText("데모 가족 불러옴").waitFor();
  await addPantryItem({ name: "양파", quantity: "3", storage: "실온", unit: "개" });
  await addPantryItem({ name: "달걀", quantity: "10", storage: "냉장", unit: "개" });
  await addPantryItem({ name: "김치", quantity: "1", storage: "냉장", unit: "kg" });
  const [initialPantryResponse, initialIngredientsResponse] = await Promise.all([
    fetch(`${apiUrl}/api/pantry`),
    fetch(`${apiUrl}/api/ingredients`),
  ]);
  const initialPantry = await initialPantryResponse.json();
  const initialIngredients = await initialIngredientsResponse.json();
  const initialNames = new Map(
    initialIngredients.map((ingredient) => [ingredient.id, ingredient.display_name_ko]),
  );
  const initialPantrySummary = initialPantry
    .map((item) => ({
      name: initialNames.get(item.ingredient_id),
      quantity: item.quantity,
      unit: item.unit,
    }))
    .sort((left, right) => left.name.localeCompare(right.name, "ko-KR"));
  const expectedPantry = [
    { name: "김치", quantity: 1, unit: "kg" },
    { name: "달걀", quantity: 10, unit: "개" },
    { name: "양파", quantity: 3, unit: "개" },
  ];
  if (JSON.stringify(initialPantrySummary) !== JSON.stringify(expectedPantry)) {
    throw new TypeError(`팬트리 입력 readback 불일치: ${JSON.stringify(initialPantrySummary)}`);
  }
  await page.setViewportSize({ width: 768, height: 960 });
  await page.getByText("우리 집 팬트리").scrollIntoViewIfNeeded();
  await screenshot("02-pantry-three-items-768.png");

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
  const generatedPlan = await generateResponse.json();
  const mealButtons = page.locator('[aria-label^="식사 상세 열기"]');
  await mealButtons.first().waitFor();
  const slotCount = await mealButtons.count();
  if (slotCount !== 21) {
    throw new TypeError(`식사 슬롯이 21개가 아닙니다: ${slotCount}`);
  }
  await page.setViewportSize({ width: 375, height: 900 });
  await page.getByLabel("주간 식단 요약").scrollIntoViewIfNeeded();
  await screenshot("03-one-week-plan-375.png");

  const fridayButton = page.locator('[aria-label^="식사 상세 열기 금요일 저녁"]');
  await fridayButton.click();
  await page.getByText("조리 순서").waitFor();
  const fridayBefore = fridayDinner(generatedPlan);
  const fridayLabelBefore = await fridayButton.getAttribute("aria-label");
  if (fridayLabelBefore === null) throw new TypeError("금요일 저녁 레이블이 없습니다.");
  const lockPromise = page.waitForResponse((response) => response.url().endsWith("/lock"));
  await page.getByLabel("금요일 저녁 잠그기").click();
  const lockResponse = await lockPromise;
  if (!lockResponse.ok()) throw new TypeError(`잠금 실패: ${lockResponse.status()}`);
  await page.getByText("잠금됨").first().waitFor();

  const optimizePromise = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" && response.url().endsWith("/optimize"),
  );
  await page.getByLabel("잠금 유지하고 다시 최적화").click();
  const optimizeResponse = await optimizePromise;
  if (!optimizeResponse.ok()) {
    throw new TypeError(`재최적화 실패: ${optimizeResponse.status()}`);
  }
  const optimizedPayload = await optimizeResponse.json();
  await page.getByLabel("잠금 유지하고 다시 최적화").waitFor();
  const fridayAfter = fridayDinner(optimizedPayload.meal_plan);
  const fridayLabelAfter = await fridayButton.getAttribute("aria-label");
  if (
    fridayBefore.recipe_id !== fridayAfter.recipe_id
    || fridayLabelAfter !== `${fridayLabelBefore} 잠금됨`
  ) {
    throw new TypeError("금요일 저녁이 재최적화 후 유지되지 않았습니다.");
  }
  await page.setViewportSize({ width: 768, height: 960 });
  await centerAfterLayoutSettles(fridayButton, "금요일 저녁 잠금 카드");
  await screenshot("04-friday-locked-retained-768.png");
  await assertFullyInViewport(fridayButton, "금요일 저녁 잠금 카드");

  const shoppingPromise = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" && response.url().endsWith("/shopping-list"),
  );
  await page.getByLabel("장보기 목록 만들기").click();
  const shoppingResponse = await shoppingPromise;
  if (!shoppingResponse.ok()) {
    throw new TypeError(`장보기 목록 생성 실패: ${shoppingResponse.status()}`);
  }
  const shoppingList = await shoppingResponse.json();
  await page.getByLabel("장보기 비용 요약").waitFor();
  if (shoppingList.items.length === 0) throw new TypeError("장보기 목록이 비었습니다.");
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.getByLabel("장보기 비용 요약").scrollIntoViewIfNeeded();
  await screenshot("05-shopping-list-budget-1280.png");

  const firstItem = shoppingList.items[0];
  const checkPromise = page.waitForResponse(
    (response) =>
      response.request().method() === "PATCH"
      && response.url().includes(`/shopping-list-items/${firstItem.id}`),
  );
  await page.getByLabel(`${firstItem.ingredient_name} 구매 완료 표시`).click();
  const checkResponse = await checkPromise;
  if (!checkResponse.ok()) throw new TypeError(`체크 저장 실패: ${checkResponse.status()}`);
  await page.getByLabel(`${firstItem.ingredient_name} 구매 완료 해제`).waitFor();

  const actualPrice = firstItem.estimated_price_krw + 1_234;
  const actualPriceInput = page.getByRole("textbox", {
    exact: true,
    name: `${firstItem.ingredient_name} 실제 구매가`,
  });
  await actualPriceInput.fill(String(actualPrice));
  const purchasePromise = page.waitForResponse(
    (response) =>
      response.request().method() === "POST" && response.url().endsWith("/api/purchases"),
  );
  await page.getByRole("button", {
    exact: true,
    name: `${firstItem.ingredient_name} 실제 구매가 반영`,
  }).click();
  const purchaseResponse = await purchasePromise;
  if (!purchaseResponse.ok()) {
    throw new TypeError(`실제 구매가 저장 실패: ${purchaseResponse.status()}`);
  }
  await page.getByText("실제 구매가를 예상 합계에 반영했어요.").waitFor();
  const expectedForecast =
    shoppingList.total_estimated_price_krw - firstItem.estimated_price_krw + actualPrice;
  const expectedForecastText = new Intl.NumberFormat("ko-KR", {
    currency: "KRW",
    maximumFractionDigits: 0,
    style: "currency",
  }).format(expectedForecast);
  const summaryText = await page.getByLabel("장보기 비용 요약").innerText();
  if (!summaryText.includes(expectedForecastText)) {
    throw new TypeError("실구매 반영 예상 합계가 바뀌지 않았습니다.");
  }
  await actualPriceInput.scrollIntoViewIfNeeded();
  await screenshot("06-checked-purchase-cost-1280.png");

  const [householdResponse, pantryResponse, planResponse, listResponse, historyResponse] =
    await Promise.all([
      fetch(`${apiUrl}/api/household`),
      fetch(`${apiUrl}/api/pantry`),
      fetch(`${apiUrl}/api/meal-plans/${generatedPlan.id}`),
      fetch(`${apiUrl}/api/shopping-lists/${shoppingList.id}`),
      fetch(`${apiUrl}/api/purchases/history`),
    ]);
  if (
    !householdResponse.ok
    || !pantryResponse.ok
    || !planResponse.ok
    || !listResponse.ok
    || !historyResponse.ok
  ) {
    throw new TypeError("최종 API readback 중 하나가 실패했습니다.");
  }
  const household = await householdResponse.json();
  const pantry = await pantryResponse.json();
  const planReadback = await planResponse.json();
  const listReadback = await listResponse.json();
  const purchaseHistory = await historyResponse.json();
  const ingredientsResponse = await fetch(`${apiUrl}/api/ingredients`);
  const ingredients = await ingredientsResponse.json();
  const names = new Map(ingredients.map((ingredient) => [ingredient.id, ingredient.display_name_ko]));
  const pantrySummary = pantry
    .map((item) => ({ name: names.get(item.ingredient_id), quantity: item.quantity, unit: item.unit }))
    .sort((left, right) => left.name.localeCompare(right.name, "ko-KR"));
  const readbackFriday = fridayDinner(planReadback);
  const checkedItem = listReadback.items.find((item) => item.id === firstItem.id);
  if (household.member_count !== 4 || household.members.length !== 4) {
    throw new TypeError("4인 가족 설정 readback이 일치하지 않습니다.");
  }
  if (readbackFriday.recipe_id !== fridayBefore.recipe_id || !readbackFriday.locked) {
    throw new TypeError("API readback에서 금요일 저녁 잠금이 유지되지 않았습니다.");
  }
  if (checkedItem?.checked !== true || purchaseHistory.length !== 1) {
    throw new TypeError("체크 또는 구매 이력 readback이 일치하지 않습니다.");
  }
  if (purchaseHistory[0].actual_price_krw !== actualPrice) {
    throw new TypeError("실제 구매가 readback이 일치하지 않습니다.");
  }
  if (Object.values(requestCounts).some((count) => count !== 1)) {
    throw new TypeError(`중복 요청이 있습니다: ${JSON.stringify(requestCounts)}`);
  }

  const bodyText = await page.locator("body").innerText();
  if (bodyText.includes("\uFFFD")) throw new TypeError("한글 hydration이 손상되었습니다.");
  const consoleErrorsBeforeOffline = [...consoleErrors];
  await page.route("**/api/**", (route) => route.abort("internetdisconnected"));
  await page.setViewportSize({ width: 375, height: 900 });
  await page.goto(appUrl, { waitUntil: "networkidle" });
  await page.getByRole("button", { name: "데모 시작하기" }).click();
  await page.getByText("인터넷 연결을 확인하고 다시 시도해 주세요.").waitFor();
  await screenshot("07-api-unavailable-recovery-375.png");

  const result = {
    consoleErrorsBeforeOffline,
    expectedForecast,
    fridayDinner: {
      generatedRecipeId: fridayBefore.recipe_id,
      locked: readbackFriday.locked,
      optimizedRecipeId: fridayAfter.recipe_id,
      readbackRecipeId: readbackFriday.recipe_id,
    },
    household: {
      memberCount: household.member_count,
      members: household.members.map((member) => member.name),
      monthlyBudgetKrw: household.monthly_budget_krw,
    },
    offlineRecoveryVisible: true,
    pageErrors,
    pantryAfterShopping: pantrySummary,
    pantryBeforeShopping: initialPantrySummary,
    purchase: {
      actualPriceKrw: actualPrice,
      historyCount: purchaseHistory.length,
      itemName: firstItem.ingredient_name,
    },
    requestCounts,
    shopping: {
      checked: checkedItem.checked,
      expectedForecastKrw: expectedForecast,
      itemCount: shoppingList.items.length,
      listId: shoppingList.id,
      originalEstimateKrw: shoppingList.total_estimated_price_krw,
      summaryText,
    },
    slotCount,
    unexpectedConsoleErrors: consoleErrorsBeforeOffline,
    viewportCoverage: ["375x900", "768x960", "1280x900"],
    weekStart,
  };
  await writeFile(
    path.join(evidenceDir, "runtime-api-readback.json"),
    `${JSON.stringify(result, null, 2)}\n`,
  );
  if (pageErrors.length > 0 || consoleErrorsBeforeOffline.length > 0) {
    throw new TypeError(
      [...pageErrors, ...consoleErrorsBeforeOffline].join("\n"),
    );
  }
  process.stdout.write(`${JSON.stringify(result)}\n`);
} finally {
  await browser.close();
}
