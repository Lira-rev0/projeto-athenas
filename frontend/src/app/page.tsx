import Link from "next/link";
import { redirect } from "next/navigation";

import { AuthForm } from "@/app/auth-form";
import { CreateTaskForm, TaskList } from "@/app/task-workspace";
import { requireSession } from "@/lib/auth";
import { isApiHealthy } from "@/lib/health";
import { listTasks } from "@/lib/task-api";
import { taskListHref, taskPriorities, taskStatuses, type TaskQuery } from "@/lib/tasks";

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
    page: typeof params.page === "string" && Number.isInteger(page) && page >= 1 && page <= 2_147_483_647 ? page : 1,
    page_size: typeof params.page_size === "string" && Number.isInteger(pageSize) && pageSize >= 1 && pageSize <= 100 ? pageSize : 10,
    ...(typeof params.status === "string" && Object.hasOwn(taskStatuses, params.status) && { status: params.status as TaskQuery["status"] }),
    ...(typeof params.priority === "string" && Object.hasOwn(taskPriorities, params.priority) && { priority: params.priority as TaskQuery["priority"] }),
  };
  const [apiHealthy, tasks] = await Promise.all([isApiHealthy(), listTasks(query)]);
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
        <p className="eyebrow">CLAREZA PARA O SEU DIA</p>
        <h1 id="intro-title">Organize o que importa.</h1>
        <p className="lead">Tire as pendências da cabeça. Reúna suas tarefas, defina prioridades e acompanhe cada próximo passo.</p>
      </section>

      {params.erro === "saida" && (
        <p className="feedback error" role="alert">Não foi possível encerrar sua sessão. Tente sair novamente.</p>
      )}
      <div className="workspace">
        <CreateTaskForm />
        <TaskList tasks={tasks} query={query} />
      </div>

      <footer>
        <div className="api-status" title="A verificação da API não inclui o banco de dados.">
          <span className={`dot ${apiHealthy ? "online" : "offline"}`} aria-hidden="true" />
          <span>{apiHealthy ? "API conectada" : "API indisponível"}</span>
        </div>
        <p>Projeto Athenas · Um passo de cada vez.<br />Conexão verificada ao carregar a página; não inclui o banco.</p>
      </footer>
    </main>
  );
}
