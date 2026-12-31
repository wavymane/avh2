"use client";

import type { ReactNode } from "react";
import { useCategory } from "./CategoryFilter";
import Sidebar, { closeSidebar } from "./Sidebar";

type Props = { children: ReactNode; count: number; onReset: () => void };

export default function FilterBar({ children, count, onReset }: Props) {
  const { filters } = useCategory();
  return <Sidebar dialog={filters} side="right" title="Filtros" id="filtros-catalogo">
    <div className="grid gap-4 text-sm [&>*]:min-w-0">{children}</div>
    <div className="sticky bottom-0 mt-auto flex items-center gap-3 border-t border-neutral-200 bg-white py-3 text-sm font-medium">
      <button type="button" onClick={onReset} className="cursor-pointer rounded-full px-2 underline underline-offset-4 hover:text-neutral-600">
        Limpiar
      </button>
      <button type="button" aria-live="polite" className="grow cursor-pointer rounded-full bg-neutral-900 px-3 py-2 text-white hover:opacity-90"
        onClick={() => {
          closeSidebar(filters.current);
          window.scrollTo({ top: 0, behavior: "instant" });
        }}>
        Ver {count} {count === 1 ? "resultado" : "resultados"}
      </button>
    </div>
  </Sidebar>;
}
