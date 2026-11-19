import { expect, test } from "@playwright/test";

test("exige autenticação na API e oculta as tarefas para visitantes", async ({ page, request }) => {
  const tasks = await request.get("http://127.0.0.1:8300/tasks");
  expect(tasks.status()).toBe(401);
  expect(await tasks.json()).toEqual({ detail: "Authentication required" });

  const home = await page.goto("/");
  expect(home?.status()).toBe(200);
  await expect(page.getByRole("heading", { name: "Autenticação necessária" })).toBeVisible();
  await expect(page.getByText("API conectada", { exact: true })).toBeVisible();
  await expect(page.getByRole("form", { name: "Nova tarefa" })).toHaveCount(0);
});
