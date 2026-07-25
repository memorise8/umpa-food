import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { extname, join, normalize, resolve } from "node:path";
import { once } from "node:events";

import { chromium } from "@playwright/test";

const mobileRoot = process.cwd();
const repositoryRoot = resolve(mobileRoot, "../..");
const apiRoot = join(repositoryRoot, "services/api");
const apiBinary = join(apiRoot, ".venv", "bin", "uvicorn");
const expoBinary = join(mobileRoot, "node_modules", ".bin", "expo");
const apiBaseUrl = "http://127.0.0.1:8017";
const webBaseUrl = "http://127.0.0.1:8081";
const mimeTypes = {
  ".css": "text/css",
  ".html": "text/html",
  ".js": "text/javascript",
  ".json": "application/json",
  ".png": "image/png",
};

const run = (command, argumentsList, options) =>
  new Promise((resolveRun, reject) => {
    const child = spawn(command, argumentsList, options);
    let output = "";
    child.stdout?.on("data", (chunk) => {
      output += chunk.toString();
    });
    child.stderr?.on("data", (chunk) => {
      output += chunk.toString();
    });
    child.once("error", reject);
    child.once("exit", (code) => {
      if (code === 0) {
        resolveRun(output);
        return;
      }
      reject(new Error(`${command} exited with ${code ?? "unknown"}\n${output}`));
    });
  });

const waitForApi = async () => {
  for (let attempt = 0; attempt < 50; attempt += 1) {
    try {
      const response = await fetch(`${apiBaseUrl}/health`);
      if (response.ok) {
        return;
      }
    } catch (error) {
      if (!(error instanceof TypeError)) {
        throw error;
      }
    }
    await new Promise((resolveWait) => setTimeout(resolveWait, 100));
  }
  throw new Error("API did not become ready");
};

const createProductionFallbackServer = (outputRoot) =>
  createServer(async (request, response) => {
    const pathName = new URL(request.url ?? "/", webBaseUrl).pathname;
    const requestedPath =
      pathName === "/" ? "index.html" : normalize(pathName.slice(1));
    const requestedFile = join(outputRoot, requestedPath);
    const filePath =
      extname(pathName) === "" ? join(outputRoot, "index.html") : requestedFile;

    if (!filePath.startsWith(outputRoot)) {
      response.writeHead(403).end();
      return;
    }

    try {
      const content = await readFile(filePath);
      response
        .writeHead(200, {
          "content-type": mimeTypes[extname(filePath)] ?? "application/octet-stream",
        })
        .end(content);
    } catch {
      response.writeHead(404).end();
    }
  });

const verifySettingsProduction = async () => {
  const temporaryRoot = await mkdtemp(join(tmpdir(), "umpa-food-settings-web-"));
  const outputRoot = join(temporaryRoot, "dist");
  const databaseUrl = `sqlite:///${join(temporaryRoot, "settings.db")}`;
  const apiEnvironment = { ...process.env, API_DATABASE_URL: databaseUrl };
  let apiProcess;
  let server;
  let browser;

  try {
    await run("uv", ["run", "python", "-m", "app.seed"], {
      cwd: apiRoot,
      env: apiEnvironment,
    });
    apiProcess = spawn(
      apiBinary,
      [
        "app.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        "8017",
      ],
      { cwd: apiRoot, env: apiEnvironment, stdio: "pipe" },
    );
    await waitForApi();

    await run(
      expoBinary,
      [
        "export",
        "--platform",
        "web",
        "--clear",
        "--output-dir",
        outputRoot,
      ],
      {
        cwd: mobileRoot,
        env: { ...process.env, EXPO_PUBLIC_API_BASE_URL: apiBaseUrl },
      },
    );

    server = createProductionFallbackServer(outputRoot);
    server.listen(8081, "127.0.0.1");
    await once(server, "listening");

    browser = await chromium.launch({
      executablePath: "/usr/bin/google-chrome",
      headless: true,
    });
    const results = [];

    for (const [width, height] of [
      [375, 844],
      [768, 1024],
      [1280, 900],
    ]) {
      const page = await browser.newPage({ viewport: { height, width } });
      const pageErrors = [];
      page.on("pageerror", (error) => pageErrors.push(error.message));

      await page.goto(`${webBaseUrl}/settings`, { waitUntil: "networkidle" });
      await page.getByTestId("persisted-budget").waitFor();
      const readyPageErrors = pageErrors.length;
      await page.getByTestId("budget-input").fill("910000");
      await page.getByTestId("save-settings").click();
      await page.getByText("설정을 저장했어요.", { exact: true }).waitFor();
      const savedPageErrors = pageErrors.length;

      await page.reload({ waitUntil: "networkidle" });
      await page.getByTestId("persisted-budget").getByText("₩910,000").waitFor();
      const reloadedPageErrors = pageErrors.length;

      await page.route("**/api/household", (route) => route.abort("failed"));
      await page.reload({ waitUntil: "networkidle" });
      await page
        .getByText(
          "설정을 불러오지 못했어요.\n연결을 확인한 뒤 다시 시도해 주세요.",
          { exact: true },
        )
        .waitFor();
      const retryVisible = await page
        .getByText("다시 시도", { exact: true })
        .isVisible();
      results.push({
        offlinePageErrors: pageErrors.length,
        readyPageErrors,
        reloadedPageErrors,
        retryVisible,
        savedPageErrors,
        width,
      });
      await page.close();
    }

    const failedStates = results.filter(
      (result) =>
        result.readyPageErrors !== 0 ||
        result.savedPageErrors !== 0 ||
        result.reloadedPageErrors !== 0 ||
        result.offlinePageErrors !== 0,
    );
    if (failedStates.length > 0) {
      throw new Error(
        `Production settings emitted page errors:\n${JSON.stringify(failedStates)}`,
      );
    }
    console.log(
      JSON.stringify({ scenario: "production-settings-hydration", viewports: results }),
    );
  } finally {
    await browser?.close();
    if (server !== undefined) {
      await new Promise((resolveClose) => server.close(resolveClose));
    }
    if (apiProcess !== undefined) {
      apiProcess.kill("SIGTERM");
      await once(apiProcess, "exit");
    }
    await rm(temporaryRoot, { force: true, recursive: true });
  }
};

await verifySettingsProduction();
