import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const CHROME = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";
const BASE_URL = "https://ifood-comer-fora-2027.web.app";
const OUT_DIR = path.resolve("docs", "assets_pdf");

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

async function getDebugTarget() {
  for (let i = 0; i < 40; i++) {
    try {
      const res = await fetch("http://127.0.0.1:9229/json/list");
      const targets = await res.json();
      const page = targets.find((t) => t.type === "page");
      if (page?.webSocketDebuggerUrl) return page.webSocketDebuggerUrl;
    } catch {
      // retry
    }
    await sleep(250);
  }
  throw new Error("Chrome DevTools CDP não respondeu na porta 9229.");
}

class CdpClient {
  constructor(wsUrl) {
    this.id = 0;
    this.pending = new Map();
    this.ws = new WebSocket(wsUrl);
    this.ready = new Promise((resolve, reject) => {
      this.ws.addEventListener("open", resolve);
      this.ws.addEventListener("error", reject);
    });
    this.ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(ev.data.toString());
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(JSON.stringify(msg.error)));
        else resolve(msg.result);
      }
    });
  }

  async send(method, params = {}) {
    await this.ready;
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }

  close() {
    this.ws.close();
  }
}

async function waitForSelectorOrBody(cdp, expression, timeoutMs = 15000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await cdp.send("Runtime.evaluate", {
        expression,
        returnByValue: true,
      });
      if (res?.result?.value) return true;
    } catch {
      // retry
    }
    await sleep(400);
  }
  return false;
}

async function capture(cdp, filename) {
  const { data } = await cdp.send("Page.captureScreenshot", { format: "png" });
  const outPath = path.join(OUT_DIR, filename);
  fs.writeFileSync(outPath, Buffer.from(data, "base64"));
  console.log(`Screenshot salvo: ${outPath} (${fs.statSync(outPath).size} bytes)`);
}

async function main() {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const tmpProfile = fs.mkdtempSync(path.join(os.tmpdir(), "cdp-ifood-"));

  const chrome = spawn(
    CHROME,
    [
      "--headless=new",
      "--disable-gpu",
      "--no-sandbox",
      "--remote-debugging-port=9229",
      "--window-size=1440,900",
      `--user-data-dir=${tmpProfile}`,
      "about:blank",
    ],
    { stdio: "ignore" }
  );

  let cdp;
  try {
    const wsUrl = await getDebugTarget();
    cdp = new CdpClient(wsUrl);
    await cdp.send("Page.enable");
    await cdp.send("Runtime.enable");
    await cdp.send("Emulation.setDeviceMetricsOverride", {
      width: 1440,
      height: 900,
      deviceScaleFactor: 2,
      mobile: false,
    });

    // 1. Abrir raiz e configurar localStorage para /interno
    await cdp.send("Page.navigate", { url: `${BASE_URL}/` });
    await sleep(2500);
    await cdp.send("Runtime.evaluate", {
      expression: `localStorage.setItem("ifood_internal_session", JSON.stringify({
        email: "marina.silva@ifood.com.br",
        nome: "Marina Silva",
        cargo: "Expansão · Sul/Sudeste",
        loggedAt: new Date().toISOString()
      }));`,
    });

    await cdp.send("Page.navigate", { url: `${BASE_URL}/interno` });
    await waitForSelectorOrBody(
      cdp,
      `document.body.innerText.includes("Base Mapeada") || document.body.innerText.includes("Visão Executiva")`
    );
    await sleep(2500);
    await capture(cdp, "screen_interno.png");

    // 2. /diagnostico?loja=260
    await cdp.send("Page.navigate", { url: `${BASE_URL}/diagnostico?loja=260` });
    await waitForSelectorOrBody(
      cdp,
      `document.body.innerText.includes("Bagzinho") && document.body.innerText.includes("Comer Fora")`
    );
    await sleep(2500);
    await capture(cdp, "screen_diagnostico.png");

    // 3. /parceiro?loja=260
    await cdp.send("Runtime.evaluate", {
      expression: `localStorage.setItem("ifood_partner_session", JSON.stringify({
        restauranteId: 260,
        codigoParceiro: "IFD-SP-00260",
        nomeFantasia: "La da Esquina (Moema)",
        cidade: "São Paulo",
        email: "gestao@ifdsp00260.com.br",
        loggedAt: new Date().toISOString()
      }));`,
    });
    await cdp.send("Page.navigate", { url: `${BASE_URL}/parceiro?loja=260` });
    await waitForSelectorOrBody(
      cdp,
      `document.body.innerText.includes("La da Esquina") || document.body.innerText.includes("Visão da Unidade")`
    );
    await sleep(2500);
    await capture(cdp, "screen_parceiro.png");
  } finally {
    cdp?.close();
    chrome.kill("SIGKILL");
    await sleep(500);
    fs.rmSync(tmpProfile, { recursive: true, force: true });
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
