"use client";

import { useEffect, useRef } from "react";
import { Allura, Cormorant_Garamond } from "next/font/google";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { Collection } from "@/types/product";
import { useCategory } from "./CategoryFilter";
import Sidebar, { closeSidebar } from "./Sidebar";

const collections: (Collection | null)[] = [null, "Zapatos", "Relojes", "Gafas de sol", "Manillas", "Combos"];
const wordmark = Cormorant_Garamond({ subsets: ["latin"], weight: "600", style: "italic" });
const signature = Allura({ subsets: ["latin"], weight: "400" });

function applyTheme(theme: "light" | "dark") {
  const root = document.documentElement;
  root.dataset.switchingTheme = "";
  root.dataset.theme = theme;
  // Pintar el nuevo tema antes de restaurar las transiciones de los controles.
  requestAnimationFrame(() => requestAnimationFrame(() => {
    if (root.dataset.theme === theme) delete root.dataset.switchingTheme;
  }));
}

function ThemePicker() {
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => {
    const system = window.matchMedia("(prefers-color-scheme: dark)");
    try {
      const saved = localStorage.getItem("catalog-theme");
      if (saved === "light" || saved === "dark") applyTheme(saved);
    } catch { /* La selección sigue funcionando sin almacenamiento local. */ }
    function sync() {
      const theme = document.documentElement.dataset.theme;
      if (input.current) input.current.checked = theme === "dark" || (theme !== "light" && system.matches);
    }
    sync();
    system.addEventListener("change", sync);
    return () => system.removeEventListener("change", sync);
  }, []);

  return <label className="relative inline-flex h-10 w-[76px] shrink-0 cursor-pointer items-center sm:order-3">
    <input ref={input} type="checkbox" role="switch" aria-label="Usar tema oscuro" className="peer absolute inset-0 z-10 size-full cursor-pointer opacity-0"
      onChange={({ target: { checked } }) => {
        const value = checked ? "dark" : "light";
        if (document.startViewTransition && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
          document.startViewTransition(() => applyTheme(value));
        } else {
          applyTheme(value);
        }
        try { localStorage.setItem("catalog-theme", value); } catch { /* Solo para esta visita. */ }
      }} />
    <span aria-hidden="true" className="absolute inset-0 rounded-full border border-neutral-300 bg-neutral-100 peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2" />
    <span aria-hidden="true" className="absolute left-1 size-8 rounded-full border border-neutral-400 bg-white transition-transform duration-200 ease-out peer-checked:translate-x-9 motion-reduce:transition-none" />
    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" className="absolute left-[10px] size-5">
      <circle cx="12" cy="12" r="4" /><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5" />
    </svg>
    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" className="absolute right-[10px] size-5">
      <path d="M20.5 14A9 9 0 0 1 10 3.5 9 9 0 1 0 20.5 14Z" />
    </svg>
  </label>;
}

export default function StoreHeader() {
  const { query, setQuery, collection, selectCollection, filters } = useCategory();
  const menu = useRef<HTMLDialogElement>(null);
  const pathname = usePathname();

  if (pathname.startsWith("/producto/")) {
    return <header className="border-b border-neutral-200 bg-white">
      <div className="mx-auto flex max-w-4xl items-center justify-between px-4 py-3">
        <Link href="/" className="rounded-full border border-neutral-300 px-4 py-2 text-sm hover:border-(--brass)">← Ver catálogo</Link>
        <span className={`${wordmark.className} text-3xl`}>A&amp;V H²</span>
      </div>
    </header>;
  }

  return (
    <header className="sticky top-0 z-40 border-b border-neutral-200 bg-white/95 backdrop-blur-sm">
      <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3 sm:gap-6">
        <button type="button" aria-label="Abrir menú" aria-haspopup="dialog" aria-controls="menu-catalogo"
          onClick={() => menu.current?.showModal()}
          className="flex shrink-0 cursor-pointer items-center justify-center gap-2 rounded-full border border-neutral-300 text-sm font-medium hover:border-(--brass) sm:px-4">
          <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
            <path d="M3 6h18M3 12h18M3 18h18" />
          </svg>
          <span className="hidden sm:inline">Menú</span>
        </button>
        <Sidebar dialog={menu} id="menu-catalogo" side="left" title="Menú">
            <div className="menu-brand">
              <p className={wordmark.className}>A<span>&amp;</span>V H²</p>
              <svg aria-hidden="true" viewBox="0 0 16 56" fill="currentColor">
                <path d="M7.5 0h1v17h-1zm0 39h1v17h-1zM8 18Q9 27 16 28Q9 29 8 38Q7 29 0 28Q7 27 8 18" />
              </svg>
              <p className={signature.className}>a tu estilo</p>
            </div>
            <nav aria-label="Colecciones" className="grid gap-2">
              {collections.map(name => (
                <button type="button" key={name ?? "all"} aria-pressed={collection === name}
                  className="collection flex cursor-pointer items-center justify-between rounded-xl border border-transparent px-4 py-3 text-left font-medium hover:border-(--brass)"
                  onClick={() => {
                    selectCollection(name);
                    closeSidebar(menu.current);
                    window.scrollTo({ top: 0, behavior: "instant" });
                  }}>
                  {name ?? "Todo el catálogo"}
                  <span aria-hidden="true">{collection === name ? "✓" : "→"}</span>
                </button>
              ))}
            </nav>
            <div className="group mt-auto flex items-center justify-between border-t border-neutral-200 pt-4 text-sm">
              <span className="group-has-checked:hidden">Modo claro</span>
              <span className="hidden group-has-checked:inline">Modo oscuro</span>
              <ThemePicker />
            </div>
        </Sidebar>
        <div role="search" className="relative min-w-0 grow">
          <input type="search" aria-label="Buscar por producto, referencia o marca" placeholder={collection ? `Buscar en ${collection.toLowerCase()}` : "Buscar en el catálogo"} aria-controls="resultados"
            className="w-full rounded-full border border-neutral-300 bg-neutral-50 px-4 py-2 text-sm"
            value={query} onChange={event => {
              const next = event.target.value;
              if (!query.trim() && next.trim()) document.getElementById("modelos")?.scrollIntoView();
              setQuery(next);
            }} />
        </div>
        <button type="button" aria-label="Abrir filtros" aria-haspopup="dialog" aria-controls="filtros-catalogo"
          onClick={() => filters.current?.showModal()}
          className="flex shrink-0 cursor-pointer items-center justify-center gap-2 rounded-full border border-neutral-300 px-3 text-sm font-medium hover:border-(--brass) sm:px-4">
          <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
            <path d="M3 5h5m4 0h9M3 12h11m4 0h3M3 19h3m4 0h11M8 3v4m6 3v4M6 17v4" />
          </svg>
          Filtros
        </button>
      </div>
    </header>
  );
}
