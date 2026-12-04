import Link from "next/link";
import { redirect } from "next/navigation";

import { AuthForm } from "@/app/auth-form";
import { CreateTaskForm, TaskList } from "@/app/task-workspace";
import { KanbanBoard } from "@/app/kanban-board";
import { requireSession } from "@/lib/auth";
import { isApiHealthy } from "@/lib/health";
import { listTasks, taskSummary } from "@/lib/task-api";
import { taskListHref, taskPriorities, taskStatuses, type ColumnPages, type TaskQuery, type TaskStatus } from "@/lib/tasks";

const summaryLabels: Record<TaskStatus, string> = {
  pendente: "Pendentes",
  em_andamento: "Em andamento",
  concluida: "Concluídas",
  cancelada: "Canceladas",
};

export const dynamic = "force-dynamic";

export default async function Home({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const [user, params] = await Promise.all([requireSession(), searchParams]);
  const page = Number(params.page);
  const pageSize = Number(params.page_size);
  const query: TaskQuery = {
    view: params.view === "kanban" ? "kanban" : undefined,
    page: typeof params.page === "string" && Number.isInteger(page) && page >= 1 && page <= 2_147_483_647 ? page : 1,
    page_size: typeof params.page_size === "string" && Number.isInteger(pageSize) && pageSize >= 1 && pageSize <= 100 ? pageSize : 10,
    ...(typeof params.status === "string" && Object.hasOwn(taskStatuses, params.status) && { status: params.status as TaskQuery["status"] }),
    ...(typeof params.priority === "string" && Object.hasOwn(taskPriorities, params.priority) && { priority: params.priority as TaskQuery["priority"] }),
  };
  const kanban = query.view === "kanban";
  const columnPages: ColumnPages = {};
  const statuses = query.status ? [query.status] : Object.keys(taskStatuses) as TaskStatus[];
  if (kanban) {
    for (const status of statuses) {
      const value = params[`p_${status}`];
      const number = Number(value);
      if (typeof value === "string" && Number.isInteger(number) && number > 1 && number <= 2_147_483_647) {
        columnPages[status] = number;
      }
    }
  }
  const [apiHealthy, tasks, counts, columns] = await Promise.all([
    isApiHealthy(), kanban ? null : listTasks(query), taskSummary(),
    kanban ? Promise.all(statuses.map(async (status) => {
      const result = await listTasks({ ...query, status, page: columnPages[status] ?? 1 });
      if (result === "authentication-required") redirect("/login?erro=sessao");
      return { status, result };
    })) : [],
  ]);
  const correctedPages = { ...columnPages };
  let outsideBoard = false;
  for (const { status, result } of columns) {
    if (!result) continue;
    const last = Math.max(1, Math.ceil(result.total / result.page_size));
    if (result.page > last) {
      correctedPages[status] = last;
      outsideBoard = true;
    }
  }
  if (outsideBoard) redirect(taskListHref(query, correctedPages));
  if (tasks === "authentication-required") redirect("/login?erro=sessao");
  if (tasks) {
    const lastPage = Math.max(1, Math.ceil(tasks.total / tasks.page_size));
    // Deletion or a status/priority change may remove the last item of a page.
    if (query.page > lastPage) redirect(taskListHref({ ...query, page: lastPage }));
  }

  return (
    <main className="shell">
      <header className="masthead">
        <Link className="brand" href="/" aria-label="Athenas, página inicial">
          <span className="brand-mark" aria-hidden="true">A</span>
          ATHENAS
        </Link>
        <div className="account">
          <div className="account-profile">
            {user.display_name && <strong>{user.display_name}</strong>}
            <span>{user.email}</span>
          </div>
          <AuthForm action="/auth/logout" label="Sair" pendingLabel="Saindo…" />
        </div>
      </header>

      <section className="intro" aria-labelledby="intro-title">
        <h1 id="intro-title">Painel de tarefas</h1>
        <a className="create-shortcut" href="#create-title"><span aria-hidden="true">＋</span> Nova tarefa</a>
      </section>

      {counts && <nav className="summary-grid" aria-label="Tarefas por status">
        {(Object.keys(summaryLabels) as TaskStatus[]).map((status) => {
          const selected = query.status === status && !query.priority;
          return <Link key={status} className={`summary-item summary-${status}`}
            href={taskListHref({ view: query.view, status, page: 1, page_size: query.page_size })}
            aria-current={selected ? "page" : undefined}>
            <span className="summary-label">{summaryLabels[status]}</span>
            <strong>{counts[status]}</strong>
            <span className="summary-arrow" aria-hidden="true">↗</span>
          </Link>;
        })}
      </nav>}

      {params.erro === "saida" && (
        <p className="feedback error" role="alert">Não foi possível encerrar sua sessão. Tente sair novamente.</p>
      )}
      <nav className="view-switch" aria-label="Visualização das tarefas">
        <Link href={taskListHref({ ...query, view: undefined })} aria-current={!kanban ? "page" : undefined}>Lista</Link>
        <Link href={taskListHref({ ...query, view: "kanban" }, columnPages)} aria-current={kanban ? "page" : undefined}>Kanban</Link>
      </nav>
      <div className={kanban ? "workspace board-workspace" : "workspace"}>
        {kanban ? <KanbanBoard columns={columns} pages={columnPages} query={query} /> : <TaskList tasks={tasks} query={query} />}
        <CreateTaskForm />
      </div>

      <footer>
        <div className="api-status" title="A verificação da API não inclui o banco de dados.">
          <span className={`dot ${apiHealthy ? "online" : "offline"}`} aria-hidden="true" />
          <span>{apiHealthy ? "API conectada" : "API indisponível"}</span>
        </div>
      </footer>
    </main>
  );
}
