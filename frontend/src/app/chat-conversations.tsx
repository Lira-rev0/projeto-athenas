"use client";

import Link from "next/link";
import { useActionState } from "react";
import { changeChatSelection } from "@/app/workspace-actions";
import { ActionFeedback } from "@/app/task-form";
import { initialActionState } from "@/lib/tasks";
import type { ChatChoices } from "@/lib/workspace";

function Conversation({ item }: { item: ChatChoices["items"][number] }) {
  const [feedback, action, pending] = useActionState(changeChatSelection, initialActionState);
  return <li>
    <form action={action} className="chat-choice">
      <input type="hidden" name="space_name" value={item.name} />
      <input type="hidden" name="operation" value={item.selected ? "exclude" : "include"} />
      <div><strong>{item.label}</strong><p className="row-meta">{item.selected ? "Incluída no Athenas" : "Disponível para incluir"}</p></div>
      <button type="submit" disabled={pending} aria-label={`${item.selected ? "Remover" : "Incluir"} conversa ${item.label}`}>
        {pending ? "Salvando…" : item.selected ? "Remover" : "Incluir"}
      </button>
    </form>
    <ActionFeedback state={feedback} />
  </li>;
}

export function ChatConversations({ choices, paginated }: { choices: ChatChoices | null; paginated: boolean }) {
  return <section className="workspace-card chat-conversations" aria-labelledby="chat-selection-title">
    <h2 id="chat-selection-title">Conversas do Google Chat</h2>
    <p className="section-note">Escolha até cinco conversas. Só as selecionadas aparecem em Mensagens e no briefing, com até cinco mensagens dos últimos sete dias por conversa.</p>
    <p className="section-note">Ao remover uma conversa, seus vínculos locais com tarefas também são removidos.</p>
    {!choices ? <p role="alert">Não foi possível listar as conversas. Confira o consentimento e a disponibilidade da Chat API para sua conta. <Link href="/integracoes">Tentar novamente</Link></p>
      : <>
        {choices.items.length ? <ul className="item-list">{choices.items.map(item => <Conversation item={item} key={`${item.name}-${item.selected}`} />)}</ul>
          : <p className="quiet-state">Nenhuma conversa disponível. Conversas diretas e grupos precisam ter pelo menos uma mensagem para aparecer.</p>}
        <nav className="picker-pages" aria-label="Paginação das conversas">
          {paginated && <Link href="/integracoes">Primeiras conversas</Link>}
          {choices.next_page_token && <Link href={`/integracoes?pagina_chat=${encodeURIComponent(choices.next_page_token)}`}>Próximas conversas</Link>}
        </nav>
      </>}
  </section>;
}
