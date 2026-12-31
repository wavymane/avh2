"use client";

import { createContext, useContext, useRef, useState, type ReactNode, type RefObject } from "react";
import type { Category, Collection } from "@/types/product";

type Filter = Category | "Todos";
export type SizeFilter = { mode: "all" } | { mode: "exact"; size: number } | { mode: "range"; from: number; to: number };
const FilterContext = createContext<{
  filters: RefObject<HTMLDialogElement | null>;
  collection: Collection | null; selectCollection: (value: Collection | null) => void;
  filter: Filter; setFilter: (value: Filter) => void;
  brand: string; setBrand: (value: string) => void;
  query: string; setQuery: (value: string) => void;
  sizeFilter: SizeFilter; setSizeFilter: (value: SizeFilter) => void;
} | null>(null);

export function matchesSizes(available: number[], selection: SizeFilter) {
  if (selection.mode === "all") return true;
  if (selection.mode === "exact") return available.includes(selection.size);
  return available.some(size => size >= selection.from && size <= selection.to);
}

export function CategoryProvider({ children }: { children: ReactNode }) {
  const filters = useRef<HTMLDialogElement>(null);
  const [collection, setCollection] = useState<Collection | null>(null);
  const [filter, setFilter] = useState<Filter>("Todos");
  const [brand, setBrand] = useState("");
  const [query, setQuery] = useState("");
  const [sizeFilter, setSizeFilter] = useState<SizeFilter>({ mode: "all" });
  function selectCollection(value: Collection | null) {
    setCollection(value);
    setFilter("Todos");
    setBrand("");
    setSizeFilter({ mode: "all" });
    setQuery("");
  }
  return <FilterContext.Provider value={{ filters, collection, selectCollection, filter, setFilter, sizeFilter, setSizeFilter, brand, setBrand, query, setQuery }}>{children}</FilterContext.Provider>;
}

export function useCategory() {
  const context = useContext(FilterContext);
  if (!context) throw new Error("Missing CategoryProvider");
  return context;
}

export default function CategoryFilter() {
  const { filter, setFilter } = useCategory();
  const options: Filter[] = ["Todos", "Mujer", "Hombre", "Unisex", "Niños"];
  return <label>Para quién<select value={filter}
    onChange={event => {
      const next = options.find(option => option === event.target.value);
      if (next) setFilter(next);
    }}
    className="mt-1 block w-full rounded-lg border border-neutral-400 bg-white px-3 py-2">
    {options.map(option => <option key={option}>{option}</option>)}
  </select></label>;
}
