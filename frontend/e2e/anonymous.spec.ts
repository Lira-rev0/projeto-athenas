import { expect, test } from "@playwright/test";

import { apiOrigin, signIn, webOrigin } from "./fixtures";

test("exige autenticação na API e oculta as tarefas para visitantes", async ({ page, request }) => {
  const config = await request.get(`${apiOrigin}/auth/status`);
  expect((await config.json()).demo_enabled).toBe(false);
  const demo = await request.post(`${apiOrigin}/auth/demo`, { headers: { Origin: webOrigin }, maxRedirects: 0 });
  expect([403, 404]).toContain(demo.status());
  const tasks = await request.get(`${apiOrigin}/tasks`);
  expect(tasks.status()).toBe(401);
  expect(await tasks.json()).toEqual({ detail: "Authentication required" });

  await page.goto("/?page=2", { waitUntil: "domcontentloaded" });
  await expect(page).toHaveURL("/login");
  await expect(page.getByRole("heading", { name: "Entre no Athenas" })).toBeVisible();
  await expect(page.getByText(/endereço de e-mail verificado e nome do perfil/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Entrar com Google" })).toBeEnabled();
  await expect(page.getByRole("form", { name: "Nova tarefa" })).toHaveCount(0);
});

test("login pelo provedor, sessão entre navegações e logout que revoga a sessão", async ({
  page, playwright,
}) => {
  await signIn(page);
  await expect(page.getByText("Pessoa de Teste", { exact: true })).toBeVisible();
  await expect(page.getByText("navegador@example.test", { exact: true })).toBeVisible();
  await page.getByRole("navigation", { name: "Navegação principal" })
    .getByRole("link", { name: "Tarefas", exact: true }).click();
  await expect(page).toHaveURL("/");
  await expect(page.getByRole("form", { name: "Nova tarefa" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("form", { name: "Nova tarefa" })).toBeVisible();

  const cookies = await page.context().cookies();
  expect(cookies.find(({ name }) => name === "athenas_session")).toMatchObject({
    httpOnly: true, sameSite: "Lax", path: "/", domain: "127.0.0.1",
  });
  expect(cookies.some(({ name }) => name === "athenas_oauth")).toBe(false);
  const beforeLogout = await playwright.request.newContext({
    baseURL: apiOrigin,
    storageState: await page.context().storageState(),
  });
  try {
    expect((await beforeLogout.get("/auth/session")).status()).toBe(200);
    const forged = await page.request.post("/auth/logout", {
      headers: { Origin: "http://localhost:3300" },
    });
    expect(forged.status()).toBe(403);
    await page.getByRole("button", { name: "Sair", exact: true }).click();
    await expect(page).toHaveURL("/login");
    expect((await beforeLogout.get("/auth/session")).status()).toBe(401);
    expect((await page.context().cookies()).some(({ name }) => name === "athenas_session")).toBe(false);
    await page.goto("/");
    await expect(page).toHaveURL("/login");
  } finally {
    await beforeLogout.dispose();
  }
});

test("Server Action redireciona quando a sessão expira com a página aberta", async ({ page }) => {
  await signIn(page);
  await page.goto("/");
  const form = page.getByRole("form", { name: "Nova tarefa" });
  await form.getByLabel(/^Título/).fill("Tarefa que não pode ser criada com sessão expirada");
  expect((await page.request.post(`${apiOrigin}/_e2e/expire`, {
    headers: { Origin: webOrigin },
  })).status()).toBe(204);
  await form.getByRole("button", { name: "Criar tarefa" }).click();
  await expect(page).toHaveURL("/login?erro=sessao");
  const login = page.getByRole("region", { name: "Entre no Athenas" });
  await expect(login.getByRole("alert")).toHaveText(/Sua sessão expirou/);
  await expect(page.getByRole("button", { name: "Entrar com Google" })).toBeEnabled();
  await page.goto("/?priority=alta");
  await expect(page).toHaveURL("/login?erro=sessao");
});

test("mantém tarefas e briefing acessíveis quando os conectores estão indisponíveis", async ({ page }) => {
  await signIn(page);
  await page.goto("/integracoes");
  await expect(page.getByRole("heading", { name: "Integrações", exact: true })).toBeVisible();
  const calendar = page.locator("section").filter({ has: page.getByRole("heading", { name: "Google Calendar", exact: true }) });
  await expect(calendar.getByText("Indisponível", { exact: true })).toBeVisible();
  await expect(calendar.getByRole("button", { name: "Conectar" })).toHaveCount(0);
  await page.goto("/briefing");
  await expect(page.getByRole("heading", { name: "Limites desta consulta" })).toBeVisible();
  await page.goto("/");
  await expect(page.getByRole("form", { name: "Nova tarefa" })).toBeVisible();
});
