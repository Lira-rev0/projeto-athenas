"use client";

import { useEffect, useState } from "react";

export function AuthForm({
  action,
  label,
  pendingLabel,
  className,
}: {
  action: string;
  label: string;
  pendingLabel: string;
  className?: string;
}) {
  const [pending, setPending] = useState(false);

  useEffect(() => {
    const reset = () => setPending(false);
    window.addEventListener("pageshow", reset);
    return () => window.removeEventListener("pageshow", reset);
  }, []);

  return (
    <form action={action} method="post" onSubmit={() => setPending(true)} aria-busy={pending}>
      <button className={className} type="submit" disabled={pending} aria-live="polite">
        {pending ? pendingLabel : label}
      </button>
    </form>
  );
}
