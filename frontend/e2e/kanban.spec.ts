import { expect, test } from "./fixtures";

test("arrasta entre colunas e mantém o status ao recarregar ou voltar à lista", async ({ page, tasks }) => {
  const task = await tasks.create("Conferir pauta", { priority: "alta", description: "Revisar os tópicos." });
  await page.goto("/");
  await page.getByRole("link", { name: "Kanban", exact: true }).click();
  const board = page.getByRole("region", { name: "Quadro Kanban" });
  const lane = (name: string) => board.getByRole("region", { name, exact: true });
  const card = lane("Pendente").getByRole("article", { name: task.title });
  await expect(card.getByText("Revisar os tópicos.")).toBeVisible();
  await expect(lane("Cancelada").getByText("Nenhuma tarefa")).toBeVisible();
  await card.dragTo(lane("Em andamento"));
  await expect(lane("Em andamento").getByRole("article", { name: task.title })).toBeVisible();
  await expect(lane("Pendente").getByText("Nenhuma tarefa")).toBeVisible();
  await page.reload();
  await expect(lane("Em andamento").getByRole("article", { name: task.title })).toBeVisible();
  await page.getByRole("link", { name: "Lista", exact: true }).click();
  await expect(page.getByLabel(`Status de ${task.title}`, { exact: true })).toHaveValue("em_andamento");
});

test("filtra, pagina uma coluna e move sua última tarefa pelo teclado no celular", async ({ page, tasks }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const older = await tasks.create("Revisar ata", { priority: "alta" });
  const latest = await tasks.create("Preparar reunião", { priority: "alta" });
  await tasks.create("Fora do filtro", { priority: "baixa" });
  await page.goto("/?view=kanban&page_size=1");
  await page.getByLabel("Filtrar por prioridade").selectOption("alta");
  await page.getByRole("button", { name: "Aplicar filtros" }).click();
  const pending = page.getByRole("region", { name: "Pendente", exact: true });
  await expect(pending.getByRole("article", { name: latest.title })).toBeVisible();
  await pending.getByRole("link", { name: "Próxima" }).click();
  const move = pending.getByRole("combobox", { name: `Mover ${older.title} para` });
  await move.focus();
  await move.press("ArrowDown");
  await expect(page.getByRole("region", { name: "Em andamento", exact: true })
    .getByRole("article", { name: older.title })).toBeVisible();
  await expect(pending.getByRole("article", { name: latest.title })).toBeVisible();
  await expect(page).not.toHaveURL(/p_pendente=2/);
  await expect(page.getByLabel("Filtrar por prioridade")).toHaveValue("alta");
  await page.getByRole("link", { name: "Limpar filtros" }).click();
  await expect(page.getByRole("link", { name: "Kanban", exact: true })).toHaveAttribute("aria-current", "page");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});
