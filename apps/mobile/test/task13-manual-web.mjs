import { chromium } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";

const appUrl = process.env.QA_APP_URL ?? "http://127.0.0.1:8081";
const apiUrl = process.env.QA_API_URL ?? "http://127.0.0.1:8765";
const evidenceDir = path.resolve(
  process.cwd(),
  process.env.QA_EVIDENCE_DIR ?? "../../.omo/evidence/task-13",
);

await mkdir(evidenceDir, { recursive: true });
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 375, height: 900 } });
const runtimeErrors = [];
page.on("console", (message) => {
  if (message.type() === "error") runtimeErrors.push(`console: ${message.text()}`);
});
page.on("pageerror", (error) => runtimeErrors.push(`page: ${error.message}`));

const addPantryItem = async ({ name, quantity, unit, storage }) => {
  await page.getByRole("button", { name: "재료 추가하기" }).click();
  await page.getByLabel("재료 이름").fill(name);
  await page.getByLabel("수량").fill(quantity);
  await page.getByLabel("단위").fill(unit);
  await page.getByRole("button", { name: storage }).click();
  await page.getByRole("button", { name: "저장하기" }).click();
  await page.getByText(name, { exact: true }).waitFor();
};

try {
  await page.goto(appUrl, { waitUntil: "networkidle" });
  await page.screenshot({
    path: path.join(evidenceDir, "invitation-375.png"),
  });
  await page.getByRole("button", { name: "데모 시작하기" }).click();
  await page.getByText("데모 가족 불러옴").waitFor();
  await page.getByRole("tab", { name: "팬트리" }).click();

  await page.getByRole("button", { name: "재료 추가하기" }).click();
  await page.getByLabel("재료 이름").fill("양파");
  await page.getByLabel("수량").fill("-3");
  await page.getByRole("button", { name: "저장하기" }).click();
  await page.getByText("수량은 0보다 큰 숫자로 입력해 주세요.").waitFor();
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "invalid-quantity-375.png"),
  });
  await page.getByLabel("수량").fill("3");
  await page.getByLabel("단위").fill("개");
  await page.getByRole("button", { name: "실온" }).click();
  await page.getByRole("button", { name: "저장하기" }).click();
  await page.getByText("양파", { exact: true }).waitFor();

  await addPantryItem({
    name: "달걀",
    quantity: "10",
    storage: "냉장",
    unit: "개",
  });
  await addPantryItem({
    name: "김치",
    quantity: "1",
    storage: "냉장",
    unit: "kg",
  });
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "pantry-loaded-375.png"),
  });

  await page.getByRole("button", { name: "수정" }).first().click();
  await page.getByLabel("구매일").fill("2026-07-26");
  await page.getByRole("button", { name: "저장하기" }).click();
  await page.getByText(/2026년 7월 26일/).waitFor();

  await page.setViewportSize({ width: 768, height: 960 });
  await page.getByRole("button", { name: "삭제" }).first().click();
  const deletePrompt = page.getByText("양파 삭제할까요?");
  await deletePrompt.waitFor();
  await page.getByRole("button", { name: "삭제하기" }).scrollIntoViewIfNeeded();
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "delete-confirm-768.png"),
  });
  await page.getByRole("button", { name: "취소" }).last().click();
  await deletePrompt.waitFor({ state: "hidden" });

  await page.getByRole("tab", { name: "식단 조건" }).click();
  await page.getByRole("button", { name: "1주 식단 생성하기" }).click();
  const generationPrompt = page.getByText("일주일 식단을 새로 생성할까요?");
  await generationPrompt.waitFor();
  await page.getByRole("button", { name: "생성 확인" }).scrollIntoViewIfNeeded();
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "generation-confirm-768.png"),
  });
  const [generateResponse] = await Promise.all([
    page.waitForResponse(
      (response) =>
        response.url().endsWith("/api/meal-plans/generate") &&
        response.request().method() === "POST",
    ),
    page.getByRole("button", { name: "생성 확인" }).click(),
  ]);
  const generatedPlan = await generateResponse.json();
  await page.getByText("일주일 식단을 준비했어요.").waitFor({
    timeout: 30_000,
  });

  await page.setViewportSize({ width: 1280, height: 900 });
  await page.getByText(/예상 식비/).scrollIntoViewIfNeeded();
  await page.screenshot({
    fullPage: true,
    path: path.join(evidenceDir, "generation-success-1280.png"),
  });

  const [pantryResponse, ingredientResponse, plansResponse] = await Promise.all([
    fetch(`${apiUrl}/api/pantry`),
    fetch(`${apiUrl}/api/ingredients`),
    page.locator("body").innerText(),
  ]);
  if (!pantryResponse.ok) throw new Error(`pantry readback: ${pantryResponse.status}`);
  if (!ingredientResponse.ok) {
    throw new Error(`ingredient readback: ${ingredientResponse.status}`);
  }
  const pantry = await pantryResponse.json();
  const ingredients = await ingredientResponse.json();
  const ingredientNames = new Map(
    ingredients.map((ingredient) => [ingredient.id, ingredient.display_name_ko]),
  );
  const pantrySummary = pantry
    .map((item) => ({
      name: ingredientNames.get(item.ingredient_id),
      quantity: item.quantity,
      storage: item.storage_location,
      unit: item.unit,
    }))
    .sort((left, right) => left.name.localeCompare(right.name, "ko-KR"));
  const readback = {
    generatedPlan,
    pantry,
    pantrySummary,
    renderedPlan: plansResponse.includes("일주일 식단을 준비했어요."),
    runtimeErrors,
  };
  await writeFile(
    path.join(evidenceDir, "manual-readback.json"),
    `${JSON.stringify(readback, null, 2)}\n`,
  );
  if (runtimeErrors.length > 0) throw new Error(runtimeErrors.join("\n"));
  if (pantry.length !== 3) throw new Error(`expected 3 pantry items, got ${pantry.length}`);
  const exactPantry = JSON.stringify(pantrySummary);
  const expectedPantry = JSON.stringify([
    { name: "김치", quantity: 1, storage: "refrigerator", unit: "kg" },
    { name: "달걀", quantity: 10, storage: "refrigerator", unit: "개" },
    { name: "양파", quantity: 3, storage: "room", unit: "개" },
  ]);
  if (exactPantry !== expectedPantry) {
    throw new Error(`unexpected pantry readback: ${exactPantry}`);
  }

  await page.route("**/api/**", (route) => route.abort("internetdisconnected"));
  await page.setViewportSize({ width: 375, height: 900 });
  await page.reload({ waitUntil: "networkidle" });
  await page.getByRole("button", { name: "데모 시작하기" }).click();
  await page.getByText("인터넷 연결을 확인하고 다시 시도해 주세요.").waitFor();
  await page.evaluate(() => {
    for (const element of document.querySelectorAll("*")) element.scrollTop = 0;
  });
  await page.screenshot({
    path: path.join(evidenceDir, "offline-recovery-375.png"),
  });
} finally {
  await browser.close();
}
