"use client";

import { useActionState, useRef, useState } from "react";
import { askWorkspace, type QuestionState } from "@/app/workspace-actions";
import { References, SourceGaps } from "@/app/workspace-items";

const suggestions = ["Quais tarefas devo priorizar?", "Quais são meus próximos compromissos?", "Quais mensagens estão ligadas a tarefas?"];

export function Assistant({ demo, openai }: { demo: boolean; openai: boolean }) {
  const [state, submit, pending] = useActionState(askWorkspace, {} as QuestionState);
  const [question, setQuestion] = useState("");
  const field = useRef<HTMLTextAreaElement>(null);
  return <div className="assistant-grid">
    <section className="workspace-card assistant-prompt">
      <h2>Consultar meu espaço</h2>
      <p className="section-note">{demo ? "A demonstração responde por regras usando os dados fictícios da sua sessão." :
        "Consulte suas prioridades, compromissos e mensagens. As respostas por regras usam os itens disponíveis na sessão."}</p>
      <form action={submit} aria-busy={pending}>
        <label htmlFor="question">Sua pergunta</label>
        <textarea ref={field} id="question" name="question" maxLength={500} required rows={4}
          value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="O que merece minha atenção hoje?" />
        {!demo && openai && <label className="opt-in"><input type="checkbox" name="use_openai" />
          Pedir à OpenAI que priorize minhas tarefas. Autorizo o envio desta pergunta e de títulos, prioridades, status e prazos de até dez tarefas do Athenas.</label>}
        <button className="primary-button" type="submit" disabled={pending || !question.trim()}>{pending ? "Consultando…" : "Perguntar"}</button>
      </form>
      {state.error && <p role="alert" className="feedback error">{state.error}</p>}
    </section>
    <aside className="workspace-card question-examples"><h2>Perguntas de exemplo</h2>
      {suggestions.map((example) => <button type="button" key={example} disabled={pending}
        onClick={() => { setQuestion(example); field.current?.focus(); }}>{example} <span aria-hidden="true">↗</span></button>)}
    </aside>
    {state.reply && <section className="workspace-card assistant-answer" aria-label="Resposta do assistente" aria-live="polite">
      <div className="card-heading"><h2>Resposta</h2><span className="mode-label">{state.reply.mode === "openai" ? "OpenAI" : "Por regras"}</span></div>
      <p className="row-meta">{state.question}</p>
      <p className="answer-text">{state.reply.text}</p>
      <References items={state.reply.references} /><SourceGaps gaps={state.reply.gaps} />
    </section>}
  </div>;
}
