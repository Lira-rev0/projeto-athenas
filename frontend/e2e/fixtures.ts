import { randomUUID } from "node:crypto";

import { test as base, expect, type APIRequestContext, type Page } from "@playwright/test";

import type { Task, TaskPriority, TaskStatus } from "../src/lib/tasks";

type TaskInput = {
  description?: string | null;
  priority?: TaskPriority;
  status?: TaskStatus;
  due_at?: string | null;
};

type TaskFixtures = {
  prefix: string;
  api: APIRequestContext;
  create: (title: string, input?: TaskInput) => Promise<Task>;
};

import { apiOrigin, webOrigin } from "./origins";

export { apiOrigin, webOrigin };

export async function signIn(page: Page) {
  await page.goto("/login");
  const provider = page.waitForRequest(`${apiOrigin.replace("127.0.0.1", "localhost")}/_oidc/authorize?*`);
  await page.getByRole("button", { name: "Entrar com Google" }).click();
  await provider;
  await expect(page.getByRole("button", { name: "Sair", exact: true })).toBeVisible();
  await expect(page).toHaveURL("/hoje");
}

export const test = base.extend<{ tasks: TaskFixtures }>({
  tasks: async ({ page, playwright }, runTest) => {
    await signIn(page);
    const api = await playwright.request.newContext({
      baseURL: apiOrigin,
      storageState: await page.context().storageState(),
      // Browser flows can outlast Uvicorn's keep-alive timeout. Do not reuse
      // an idle setup connection during cleanup through Docker's port mapping.
      extraHTTPHeaders: { Connection: "close", Origin: webOrigin },
    });
    const prefix = `E2E ${randomUUID()} `;
    const ids = new Set<string>();

    try {
      const initial = await api.get("/tasks?page_size=1");
      expect(initial.ok(), "The isolated E2E API must be available").toBeTruthy();
      expect(
        (await initial.json()).total,
        "E2E database must be empty. Recreate only the athenas-e2e stack and its volume before running the suite.",
      ).toBe(0);
      await runTest({
        api,
        prefix,
        create: async (title, input = {}) => {
          const response = await api.post("/tasks", {
            data: { ...input, title: `${prefix}${title}` },
          });
          expect(response.status()).toBe(201);
          const task: Task = await response.json();
          ids.add(task.id);
          return task;
        },
      });
    } finally {
      try {
        // Also find records created in the browser before an assertion failed.
        // Collect every ID before deleting so offset pagination cannot skip rows.
        for (let page = 1; ; page += 1) {
          const response = await api.get(`/tasks?page=${page}&page_size=100`);
          expect(response.ok(), "Read test records for cleanup").toBeTruthy();
          const result: { items: Task[]; total: number } = await response.json();
          for (const task of result.items) {
            if (task.title.startsWith(prefix)) ids.add(task.id);
          }
          if (page * 100 >= result.total) break;
        }
        for (const id of ids) {
          const response = await api.delete(`/tasks/${id}`);
          expect([204, 404], "Delete only records owned by this test").toContain(response.status());
        }
      } finally {
        await api.dispose();
      }
    }
  },
});

export { expect };
