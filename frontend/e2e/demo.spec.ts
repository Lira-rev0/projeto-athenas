import { randomUUID } from "node:crypto";
import { resolve } from "node:path";
import { expect, test, type Page } from "@playwright/test";
import { demoOrigin } from "./origins";

const capture = process.env.CAPTURE_DEMO === "1";
const evidenceDir = resolve(__dirname, "../../docs/demo");
const demoApi = "http://127.0.0.1:8500";

async function enterDemo(page: Page) {
  await page.goto(`${demoOrigin}/login`);
  await page.getByRole("button", { name: "Entrar na demonstração" }).click();
  await expect(page).toHaveURL(`${demoOrigin}/hoje`);
}

async function navigate(page: Page, name: string, pathname: string) {
  const link = page.getByRole("navigation").getByRole("link", { name, exact: true }).first();
  await link.click();
  await expect(page).toHaveURL(`${demoOrigin}${pathname}`);
}

test("percorre o workspace, persiste mudanças e consulta as fontes", async ({ page }) => {
  test.setTimeout(100_000);
  await page.setViewportSize({ width: 1280, height: 900 });
  await enterDemo(page);
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  if (capture) await page.screenshot({ path: resolve(evidenceDir, "mvp-hoje.png"), fullPage: true });

  await navigate(page, "Tarefas", "/");
  const title = "Conferir a pauta de sexta-feira";
  const form = page.getByRole("form", { name: "Nova tarefa", exact: true });
  await form.getByLabel(/^Título/).fill(title);
  await form.getByLabel("Prioridade", { exact: true }).selectOption("alta");
  await form.getByRole("button", { name: "Criar tarefa" }).click();
  await expect(form.getByRole("status")).toHaveText("Tarefa criada com sucesso.");
  await page.getByRole("link", { name: "Kanban", exact: true }).click();
  const lane = page.getByRole("region", { name: "Em andamento", exact: true });
  await page.getByRole("combobox", { name: `Mover ${title} para` }).selectOption("em_andamento");
  await expect(lane.getByRole("article", { name: title })).toBeVisible();
  await page.reload();
  await expect(lane.getByRole("article", { name: title })).toBeVisible();
  await navigate(page, "Agenda", "/agenda");
  const snapshot = await page.request.get(`${demoApi}/workspace`);
  expect(snapshot.ok()).toBe(true);
  const data = await snapshot.json();
  await expect(page.getByText(data.events[0].title, { exact: true }).first()).toBeVisible();
  await navigate(page, "Mensagens", "/mensagens");
  const message = data.messages.find((m: { source: string }) => m.source === "gmail");
  const card = page.getByRole("article", { name: message.subject, exact: true });
  await card.getByRole("combobox").selectOption({ label: title });
  await card.getByRole("button", { name: "Associar tarefa", exact: true }).click();
  const unlink = card.getByRole("button", { name: `Remover vínculo com ${title}` });
  await expect(unlink).toBeVisible();
  await page.reload();
  await expect(unlink).toBeVisible();
  if (capture) await page.screenshot({ path: resolve(evidenceDir, "mvp-mensagens.png") });
  await unlink.click();
  await expect(unlink).toHaveCount(0);

  await navigate(page, "Briefing", "/briefing");
  await expect(page.getByRole("region", { name: "Fontes consultadas" })
    .getByRole("link").filter({ hasText: data.briefing.references[0].label })).toBeVisible();
  await navigate(page, "Assistente", "/assistente");
  await page.getByRole("textbox", { name: "Sua pergunta" }).fill("Quais tarefas precisam de atenção?");
  await page.getByRole("button", { name: "Perguntar", exact: true }).click();
  const sources = page.getByRole("region", { name: "Fontes consultadas" });
  await expect(sources.getByRole("link").first()).toBeVisible();
  if (capture) await page.screenshot({ path: resolve(evidenceDir, "mvp-assistente.png") });
  const firstReference = sources.getByRole("link").first();
  const destination = await firstReference.getAttribute("href");
  expect(destination).toBeTruthy();
  await firstReference.click();
  await expect(page).toHaveURL(new URL(destination!, demoOrigin).href);
  await expect(page.getByRole("heading", { name: data.briefing.references[0].label, exact: true })).toBeVisible();
  await navigate(page, "Integrações", "/integracoes");
  await expect(page.getByText("Google Calendar", { exact: true }).first()).toBeVisible();
  await page.getByRole("button", { name: "Sair", exact: true }).click();
  await expect(page).toHaveURL(`${demoOrigin}/login`);
  expect((await page.request.get(`${demoApi}/workspace`)).status()).toBe(401);
  if (capture) {
    const video = page.video();
    await page.context().close();
    await video?.saveAs(resolve(evidenceDir, "mvp-jornada.webm"));
  }
});

test("duas visitas têm sessões independentes, inclusive no celular", async ({ page, browser }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  // Browsers share cookies on the same host even when ports differ.
  const existingCookie = "x".repeat(43);
  await page.context().addCookies([{ name: "athenas_session", value: existingCookie, url: demoOrigin }]);
  await enterDemo(page);
  if (capture) await page.screenshot({ path: resolve(evidenceDir, "mvp-celular.png"), fullPage: true });
  const headers = { Origin: demoOrigin };
  const title = `Pauta exclusiva ${randomUUID()}`;
  const created = await page.request.post(`${demoApi}/tasks`, { headers, data: { title } });
  expect(created.status()).toBe(201);
  const task = await created.json();
  const second = await browser.newContext();
  try {
    const other = await second.newPage();
    await enterDemo(other);
    const response = await other.request.get(`${demoApi}/tasks/${task.id}`);
    expect(response.status()).toBe(404);
    const workspace = await (await other.request.get(`${demoApi}/workspace`)).json();
    expect(workspace.tasks.some((t: { id: string }) => t.id === task.id)).toBe(false);
    const denied = await other.request.put(`${demoApi}/workspace/messages/${encodeURIComponent(workspace.messages[0].id)}/tasks/${task.id}`, { headers });
    expect(denied.status()).toBe(404);
    await other.getByRole("button", { name: "Sair", exact: true }).click();
    for (const path of ["/hoje", "/agenda", "/mensagens", "/assistente", "/integracoes"]) {
      await page.goto(`${demoOrigin}${path}`);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    }
    expect((await page.request.get(`${demoApi}/tasks/${task.id}`)).status()).toBe(200);
    await page.getByRole("button", { name: "Sair", exact: true }).click();
    await expect(page).toHaveURL(`${demoOrigin}/login`);
    const remaining = await page.context().cookies();
    expect(remaining.find(cookie => cookie.name === "athenas_session")?.value).toBe(existingCookie);
    expect(remaining.some(cookie => cookie.name === "athenas_demo_session")).toBe(false);
  } finally {
    await second.close();
  }
});
