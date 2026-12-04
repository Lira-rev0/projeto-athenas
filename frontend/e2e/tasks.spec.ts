import { type Page } from "@playwright/test";

import { expect, test } from "./fixtures";


function taskCard(page: Page, title: string) {
  return page.getByRole("article").filter({
    has: page.getByRole("heading", { name: title, exact: true }),
  });
}

test("painel no celular mostra totais da conta além da página e permite navegar por status", async ({ page, tasks }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await tasks.create("Preparar pauta");
  await tasks.create("Registrar decisões", { status: "concluida" });
  await tasks.create("Enviar convite", { status: "concluida" });
  await page.goto("/?page_size=1&priority=alta");
  const summary = page.getByRole("navigation", { name: "Tarefas por status" });
  const completed = summary.getByRole("link", { name: /Concluídas 2/ });
  await completed.click();
  await expect(completed).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("article")).toHaveCount(1);
  await expect(page.getByLabel("Filtrar por prioridade")).toHaveValue("");
  await expect(page.getByText("Página 1 de 2", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Nova tarefa", exact: true }).click();
  await expect(page.locator("#create-title")).toBeFocused();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test("carrega, cria, edita todos os campos e limpa descrição e prazo", async ({ page, tasks }) => {
  const title = `${tasks.prefix}Preparar apresentação fictícia`;
  const editedTitle = `${tasks.prefix}Revisar apresentação fictícia`;
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Painel de tarefas" })).toBeVisible();
  await expect(page.getByText("API conectada", { exact: true })).toBeVisible();

  const createForm = page.getByRole("form", { name: "Nova tarefa", exact: true });
  await createForm.getByLabel(/^Título/).fill(title);
  await createForm.getByLabel(/^Descrição/).fill("Conteúdo fictício para demonstração.");
  await createForm.getByLabel("Prioridade", { exact: true }).selectOption("alta");
  await createForm.getByLabel(/^Prazo/).fill("2030-10-15T14:30");
  await createForm.getByRole("button", { name: "Criar tarefa" }).click();
  await expect(createForm.getByRole("status")).toHaveText("Tarefa criada com sucesso.");
  await expect(taskCard(page, title)).toBeVisible();
  await expect(createForm.getByLabel(/^Título/)).toHaveValue("");

  await taskCard(page, title).getByRole("button", { name: `Editar tarefa ${title}`, exact: true }).click();
  const editForm = page.getByRole("form", { name: `Editar tarefa ${title}`, exact: true });
  await expect(editForm.getByLabel(/^Prazo/)).toHaveValue("2030-10-15T14:30");
  await editForm.getByLabel(/^Título/).fill(editedTitle);
  await editForm.getByLabel(/^Descrição/).fill("Descrição revisada, ainda fictícia.");
  await editForm.getByLabel("Prioridade", { exact: true }).selectOption("urgente");
  await editForm.getByLabel("Status", { exact: true }).selectOption("em_andamento");
  await editForm.getByLabel(/^Prazo/).fill("2030-11-20T09:15");
  await editForm.getByRole("button", { name: "Salvar alterações", exact: true }).click();

  const editedCard = taskCard(page, editedTitle);
  await expect(editedCard).toBeVisible();
  await expect(editedCard.getByText("Descrição revisada, ainda fictícia.", { exact: true })).toBeVisible();
  await expect(editedCard.getByLabel(`Status de ${editedTitle}`, { exact: true })).toHaveValue("em_andamento");
  await page.reload();
  await editedCard.getByRole("button", { name: `Editar tarefa ${editedTitle}`, exact: true }).click();
  const reopen = page.getByRole("form", { name: `Editar tarefa ${editedTitle}`, exact: true });
  await expect(reopen.getByLabel(/^Prazo/)).toHaveValue("2030-11-20T09:15");
  await expect(reopen.getByLabel("Prioridade", { exact: true })).toHaveValue("urgente");
  await reopen.getByRole("button", { name: "Limpar descrição", exact: true }).click();
  await reopen.getByRole("button", { name: "Limpar prazo", exact: true }).click();
  await expect(reopen.getByLabel(/^Descrição/)).toHaveValue("");
  await expect(reopen.getByLabel(/^Prazo/)).toHaveValue("");
  await reopen.getByRole("button", { name: "Salvar alterações", exact: true }).click();
  await expect(reopen).toBeHidden();
  await page.reload();
  await editedCard.getByRole("button", { name: `Editar tarefa ${editedTitle}`, exact: true }).click();
  await expect(reopen.getByLabel(/^Descrição/)).toHaveValue("");
  await expect(reopen.getByLabel(/^Prazo/)).toHaveValue("");

  // Cancelled edits must leave persisted data intact.
  await reopen.getByLabel(/^Título/).fill(`${tasks.prefix}Rascunho descartado`);
  await reopen.getByRole("button", { name: "Cancelar edição", exact: true }).click();
  await page.reload();
  await expect(editedCard).toBeVisible();
});

test("editar só o título preserva prazo com microssegundos e campos omitidos", async ({ page, tasks }) => {
  const task = await tasks.create("Prazo preciso", {
    description: "Descrição original fictícia.",
    priority: "alta",
    due_at: "2030-10-15T17:30:00.123456Z",
  });
  const newTitle = `${tasks.prefix}Somente título revisado`;
  await page.goto("/");
  await taskCard(page, task.title).getByRole("button", { name: `Editar tarefa ${task.title}`, exact: true }).click();
  const form = page.getByRole("form", { name: `Editar tarefa ${task.title}`, exact: true });
  await expect(form.getByLabel(/^Título/)).toBeFocused();
  await form.getByLabel(/^Título/).fill(newTitle);
  // A concurrent change must survive a PATCH that only edits the title.
  expect((await tasks.api.patch(`/tasks/${task.id}`, {
    data: { description: "Descrição atualizada por outra sessão fictícia." },
  })).status()).toBe(200);
  await form.getByRole("button", { name: "Salvar alterações", exact: true }).click();
  await expect(taskCard(page, newTitle)).toBeVisible();
  const response = await tasks.api.get(`/tasks/${task.id}`);
  expect(response.status()).toBe(200);
  expect(await response.json()).toMatchObject({
    title: newTitle,
    description: "Descrição atualizada por outra sessão fictícia.",
    priority: task.priority,
    status: task.status,
    due_at: task.due_at,
  });
});

test("filtra por status e prioridade, combina e limpa filtros com URL reproduzível", async ({ page, tasks }) => {
  const pendingHigh = await tasks.create("Pendente alta", { priority: "alta" });
  const doneHigh = await tasks.create("Concluída alta", { status: "concluida", priority: "alta" });
  const pendingLow = await tasks.create("Pendente baixa", { priority: "baixa" });
  await page.goto("/");

  await page.getByLabel("Filtrar por status", { exact: true }).selectOption("concluida");
  await page.getByRole("button", { name: "Aplicar filtros", exact: true }).click();
  await expect(taskCard(page, doneHigh.title)).toBeVisible();
  await expect(taskCard(page, pendingHigh.title)).toHaveCount(0);
  await expect(taskCard(page, pendingLow.title)).toHaveCount(0);
  await expect(page).toHaveURL(/status=concluida/);

  await page.getByRole("link", { name: "Limpar filtros", exact: true }).click();
  await expect(page.getByLabel("Filtrar por status", { exact: true })).toHaveValue("");
  await expect(taskCard(page, pendingLow.title)).toBeVisible();
  await page.getByLabel("Filtrar por prioridade", { exact: true }).selectOption("alta");
  await page.getByRole("button", { name: "Aplicar filtros", exact: true }).click();
  await expect(taskCard(page, doneHigh.title)).toBeVisible();
  await expect(taskCard(page, pendingHigh.title)).toBeVisible();
  await expect(taskCard(page, pendingLow.title)).toHaveCount(0);

  await page.getByLabel("Filtrar por status", { exact: true }).selectOption("pendente");
  await page.getByRole("button", { name: "Aplicar filtros", exact: true }).click();
  await expect(taskCard(page, pendingHigh.title)).toBeVisible();
  await expect(taskCard(page, doneHigh.title)).toHaveCount(0);
  await expect(page).toHaveURL(/status=pendente/);
  await expect(page).toHaveURL(/priority=alta/);
  await page.reload();
  await expect(page.getByLabel("Filtrar por status", { exact: true })).toHaveValue("pendente");
  await expect(page.getByLabel("Filtrar por prioridade", { exact: true })).toHaveValue("alta");
  await expect(taskCard(page, pendingHigh.title)).toBeVisible();

  await page.goBack();
  await expect(taskCard(page, doneHigh.title)).toBeVisible();
  await page.goForward();
  await expect(taskCard(page, doneHigh.title)).toHaveCount(0);
  await page.getByRole("link", { name: "Limpar filtros", exact: true }).click();
  await expect(taskCard(page, pendingLow.title)).toBeVisible();
  await expect(page.getByLabel("Filtrar por status", { exact: true })).toHaveValue("");
  await expect(page.getByLabel("Filtrar por prioridade", { exact: true })).toHaveValue("");
});

test("pagina com filtros e mantém uma página válida após excluir seu último item", async ({ page, tasks }) => {
  const records = [];
  for (let index = 1; index <= 5; index += 1) {
    records.push(await tasks.create(`Página ${index}`, { priority: "alta" }));
  }
  await tasks.create("Fora do filtro", { status: "concluida", priority: "baixa" });
  await page.goto("/?status=pendente&priority=alta&page_size=2");
  const pagination = page.getByRole("navigation", { name: "Paginação de tarefas", exact: true });
  await expect(pagination.getByText("Página 1 de 3", { exact: true })).toBeVisible();
  await expect(pagination.getByRole("button", { name: "Página anterior", exact: true })).toBeDisabled();
  await expect(taskCard(page, records[4].title)).toBeVisible();
  await expect(taskCard(page, records[3].title)).toBeVisible();
  await expect(page.getByRole("article")).toHaveCount(2);

  await pagination.getByRole("link", { name: "Próxima página", exact: true }).click();
  await expect(pagination.getByText("Página 2 de 3", { exact: true })).toBeVisible();
  await expect(taskCard(page, records[2].title)).toBeVisible();
  await expect(taskCard(page, records[1].title)).toBeVisible();
  await expect(page).toHaveURL(/status=pendente/);
  await expect(page).toHaveURL(/priority=alta/);
  await expect(page).toHaveURL(/page_size=2/);
  await pagination.getByRole("link", { name: "Página anterior", exact: true }).click();
  await expect(pagination.getByText("Página 1 de 3", { exact: true })).toBeVisible();
  await pagination.getByRole("link", { name: "Próxima página", exact: true }).click();
  await expect(pagination.getByText("Página 2 de 3", { exact: true })).toBeVisible();
  await pagination.getByRole("link", { name: "Próxima página", exact: true }).click();
  await expect(pagination.getByText("Página 3 de 3", { exact: true })).toBeVisible();
  await expect(pagination.getByRole("button", { name: "Próxima página", exact: true })).toBeDisabled();
  await expect(taskCard(page, records[0].title)).toBeVisible();
  await expect(page.getByRole("article")).toHaveCount(1);

  page.once("dialog", (dialog) => dialog.accept());
  await taskCard(page, records[0].title).getByRole("button", { name: `Excluir tarefa ${records[0].title}`, exact: true }).click();
  await expect(pagination.getByText("Página 2 de 2", { exact: true })).toBeVisible();
  await expect(page.getByRole("article")).toHaveCount(2);

  // Changing filters while on another page restarts from the first page.
  await page.getByLabel("Filtrar por prioridade", { exact: true }).selectOption("urgente");
  await page.getByRole("button", { name: "Aplicar filtros", exact: true }).click();
  await expect(page.getByRole("article")).toHaveCount(0);
  await expect(pagination.getByText("Página 1 de 1", { exact: true })).toBeVisible();
});

test("altera status e confirma ou cancela exclusão", async ({ page, tasks }) => {
  const task = await tasks.create("Revisão fictícia");
  await page.goto("/");
  const card = taskCard(page, task.title);
  await card.getByLabel(`Status de ${task.title}`, { exact: true }).selectOption("concluida");
  await card.getByRole("button", { name: "Salvar status", exact: true }).click();
  await expect(page.getByText("Status atualizado.", { exact: true })).toBeVisible();
  await page.reload();
  await expect(card.getByLabel(`Status de ${task.title}`, { exact: true })).toHaveValue("concluida");

  page.once("dialog", (dialog) => dialog.dismiss());
  await card.getByRole("button", { name: `Excluir tarefa ${task.title}`, exact: true }).click();
  await expect(card).toBeVisible();
  page.once("dialog", (dialog) => dialog.accept());
  await card.getByRole("button", { name: `Excluir tarefa ${task.title}`, exact: true }).click();
  await expect(card).toHaveCount(0);
  await page.reload();
  await expect(card).toHaveCount(0);
});

test("exibe erro útil quando a tarefa é removida durante a edição", async ({ page, tasks }) => {
  const task = await tasks.create("Removida em outra sessão");
  await page.goto("/");
  await taskCard(page, task.title).getByRole("button", { name: `Editar tarefa ${task.title}`, exact: true }).click();
  const form = page.getByRole("form", { name: `Editar tarefa ${task.title}`, exact: true });
  await form.getByLabel(/^Descrição/).fill("Alteração que não pode mais ser salva.");
  expect((await tasks.api.delete(`/tasks/${task.id}`)).status()).toBe(204);
  await form.getByRole("button", { name: "Salvar alterações", exact: true }).click();
  await expect(form.getByRole("status")).toHaveText("Esta tarefa não existe mais. Atualize a lista.");
  await expect(form.getByLabel(/^Descrição/)).toHaveValue("Alteração que não pode mais ser salva.");
  await page.reload();
  await expect(taskCard(page, task.title)).toHaveCount(0);
});
