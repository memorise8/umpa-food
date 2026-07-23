import { createServer } from "node:http";
import { readFile, rm } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
import { spawn } from "node:child_process";
import { once } from "node:events";

import { chromium } from "@playwright/test";

const mobileRoot = process.cwd();
const outputRoot = join(mobileRoot, "dist");
const expoBinary = join(mobileRoot, "node_modules", ".bin", "expo");
const malformedApiBaseUrl = "not a URL";
const validApiBaseUrl = "http://localhost:8000";

const mimeTypes = {
  ".css": "text/css",
  ".html": "text/html",
  ".js": "text/javascript",
  ".json": "application/json",
  ".png": "image/png",
};

const run = (command, argumentsList, options) =>
  new Promise((resolve, reject) => {
    const child = spawn(command, argumentsList, options);
    child.once("error", reject);
    child.once("exit", (code) => {
      if (code === 0) {
        resolve();
        return;
      }

      reject(new Error(`${command} exited with ${code ?? "unknown"}`));
    });
  });

const createStaticServer = () =>
  createServer(async (request, response) => {
    const pathName = new URL(request.url ?? "/", "http://127.0.0.1").pathname;
    const relativePath = pathName === "/" ? "index.html" : pathName.slice(1);
    const filePath = normalize(join(outputRoot, relativePath));

    if (!filePath.startsWith(outputRoot)) {
      response.writeHead(403).end();
      return;
    }

    try {
      const content = await readFile(filePath);
      response.writeHead(200, {
        "content-type": mimeTypes[extname(filePath)] ?? "application/octet-stream",
      }).end(content);
    } catch {
      response.writeHead(404).end();
    }
  });

const verifyMalformedConfiguration = async () => {
  await run(expoBinary, ["export", "--platform", "web", "--clear"], {
    cwd: mobileRoot,
    env: {
      ...process.env,
      EXPO_PUBLIC_API_BASE_URL: validApiBaseUrl,
    },
  });
  await run("corepack", ["pnpm", "run", "export:web"], {
    cwd: mobileRoot,
    env: {
      ...process.env,
      EXPO_PUBLIC_API_BASE_URL: malformedApiBaseUrl,
    },
  });

  const server = createStaticServer();
  server.listen(4173, "127.0.0.1");
  await once(server, "listening");

  const browser = await chromium.launch({
    args: ["--no-sandbox"],
    executablePath: "/usr/bin/google-chrome",
    headless: true,
  });
  const results = [];

  try {
    for (const [width, height] of [[375, 844], [768, 1024], [1280, 900]]) {
      const page = await browser.newPage({ viewport: { height, width } });
      const healthRequests = [];
      const pageErrors = [];
      page.on("pageerror", (error) => pageErrors.push(error.message));
      page.on("request", (request) => {
        if (request.url().endsWith("/health")) {
          healthRequests.push(request.url());
        }
      });

      await page.goto("http://127.0.0.1:4173/", { waitUntil: "networkidle" });
      await page.getByText("앱 연결 설정을 확인해 주세요", { exact: true }).waitFor({
        state: "visible",
        timeout: 5_000,
      });
      await page.getByText("EXPO_PUBLIC_API_BASE_URL에 올바른 서버 주소를 설정해 주세요.", {
        exact: true,
      }).waitFor({ state: "visible", timeout: 5_000 });
      const retryButton = page.getByText("다시 시도", { exact: true });
      const retryBox = await retryButton.boundingBox();

      if (retryBox === null) {
        throw new Error(`${width}px malformed configuration did not render its retry control`);
      }

      await page.mouse.click(
        retryBox.x + retryBox.width / 2,
        retryBox.y + retryBox.height / 2,
      );
      await page.waitForTimeout(100);

      if (healthRequests.length > 0) {
        throw new Error(`${width}px malformed configuration sent ${healthRequests.length} health request(s)`);
      }

      if (pageErrors.length > 0) {
        throw new Error(`${width}px malformed configuration had page errors: ${pageErrors.join(" | ")}`);
      }

      results.push({
        healthRequests: healthRequests.length,
        pageErrors: pageErrors.length,
        state: "configuration",
        width,
      });

      await page.close();
    }
    console.log(JSON.stringify({ scenario: "malformed-public-api-base-url", viewports: results }));
  } finally {
    await browser.close();
    await new Promise((resolve) => server.close(resolve));
  }
};

try {
  await verifyMalformedConfiguration();
} finally {
  await rm(outputRoot, { force: true, recursive: true });
}
