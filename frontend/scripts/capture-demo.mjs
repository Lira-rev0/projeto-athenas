import { mkdir, mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium, expect } from "@playwright/test";

// The simulator and the recorded identity belong to the isolated E2E stack.
const origin = "http://127.0.0.1:3300";
const api = "http://127.0.0.1:8300";
const output = fileURLToPath(new URL("../../docs/demo/", import.meta.url));
const temp = await mkdtemp(join(tmpdir(), "athenas-demo-"));
const browser = await chromium.launch({ slowMo: 220 });
const account = await browser.newContext({ baseURL: origin, locale: "pt-BR" });
const ids = [];
try {
  const login = await account.newPage();
  await login.goto("/login");
  const provider = login.waitForRequest("http://localhost:8300/_oidc/authorize?*");
  await login.getByRole("button", { name: "Entrar com Google" }).click();
  await provider;
  await expect(login.getByText("navegador@example.test", { exact: true })).toBeVisible();
  const before = await account.request.get(api + "/tasks");
  expect((await before.json()).total, "Use um banco E2E vazio para a captura").toBe(0);
  for (const [title, description, status, priority] of [
    ["Consolidar os resultados da semana", "Conferir os indicadores da apresentação.", "concluida", "media"],
    ["Revisar o protótipo com design", "Validar a jornada de cadastro no celular.", "pendente", "media"],
    ["Preparar a pauta de lançamento", "Alinhar os marcos e as decisões com a equipe de produto.", "em_andamento", "alta"],
  ]) {
    const created = await account.request.post(api + "/tasks", {
      headers: { Origin: origin }, data: { title, description, status, priority },
    });
    expect(created.status()).toBe(201);
    ids.push((await created.json()).id);
  }
  await mkdir(output, { recursive: true });
  const desktop = { width: 1360, height: 930 };
  const context = await browser.newContext({
    baseURL: origin, viewport: desktop, locale: "pt-BR", timezoneId: "America/Sao_Paulo",
    storageState: await account.storageState(), recordVideo: { dir: temp, size: desktop },
  });
  const page = await context.newPage();
  await page.goto("/");
  const summary = page.getByRole("navigation", { name: "Tarefas por status" });
  await expect(summary.getByRole("link", { name: /Pendentes 1/ })).toBeVisible();
  await page.screenshot({ path: join(output, "painel.png") });
  // Hold each verified screen long enough to read in the exported video.
  const holdFrame = () => new Promise((resolve) => setTimeout(resolve, 2000));
  await holdFrame();
  await summary.getByRole("link", { name: /Em andamento 1/ }).click();
  const task = page.getByRole("article", { name: "Preparar a pauta de lançamento" });
  await expect(task).toBeVisible();
  await holdFrame();
  await task.getByRole("combobox").selectOption("concluida");
  await task.getByRole("button", { name: "Salvar status" }).click();
  await expect(summary.getByRole("link", { name: /Concluídas 2/ })).toBeVisible();
  await holdFrame();
  await summary.getByRole("link", { name: /Concluídas 2/ }).click();
  await expect(task).toBeVisible();
  await holdFrame();
  await context.close();
  await page.video().saveAs(join(output, "jornada.webm"));
  await login.setViewportSize({ width: 390, height: 844 });
  await login.goto("/");
  await expect(login.getByRole("article")).toHaveCount(3);
  await login.screenshot({ path: join(output, "celular.png") });
} finally {
  try {
    for (const id of ids) {
      const deleted = await account.request.delete(api + "/tasks/" + id, { headers: { Origin: origin } });
      expect(deleted.status()).toBe(204);
    }
  } finally {
    await browser.close();
    await rm(temp, { recursive: true, force: true });
  }
}
