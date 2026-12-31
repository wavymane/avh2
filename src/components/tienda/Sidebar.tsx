"use client";

import type { ReactNode, RefObject } from "react";

type Props = {
  dialog: RefObject<HTMLDialogElement | null>;
  side: "left" | "right";
  id: string;
  title: string;
  children: ReactNode;
};

export function closeSidebar(dialog: HTMLDialogElement | null) {
  if (!dialog?.open || dialog.dataset.closing) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    dialog.close();
    return;
  }
  dialog.dataset.closing = "true";
  const finish = () => {
    dialog.close();
    delete dialog.dataset.closing;
  };
  // Mantener el diálogo en la capa superior hasta terminar el deslizamiento.
  const animation = dialog.animate(
    [{ transform: getComputedStyle(dialog).transform }, { transform: "translateX(var(--exit-x))" }],
    { duration: 180, easing: "ease-in" }
  );
  animation.finished.then(finish, finish);
}

export default function Sidebar({ dialog, side, id, title, children }: Props) {
  const close = () => closeSidebar(dialog.current);
  return <dialog ref={dialog} id={id} aria-label={title} data-side={side}
    className="store-menu bg-white text-neutral-900"
    onCancel={event => { event.preventDefault(); close(); }}
    onClick={event => { if (event.target === event.currentTarget) close(); }}>
    <div className="flex min-h-full flex-col gap-5 p-5">
      <div className="flex items-center justify-between gap-3">
        <span className="text-xl font-semibold">{title}</span>
        <button type="button" aria-label={`Cerrar ${title.toLowerCase()}`} onClick={close}
          className="grid size-10 shrink-0 cursor-pointer place-items-center rounded-full border border-neutral-300 p-0 hover:border-(--brass)">
          <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
            <path d="M5 5l14 14M19 5 5 19" />
          </svg>
        </button>
      </div>
      {children}
    </div>
  </dialog>;
}
