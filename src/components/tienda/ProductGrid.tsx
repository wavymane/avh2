"use client";

import { useState } from "react";
import type { Collection, Product } from "@/types/product";
import SizeGuide from "./SizeGuide";
import CategoryFilter, { matchesSizes, useCategory } from "./CategoryFilter";
import SizeFilterControls, { selectStyle } from "./SizeFilterControls";
import ProductPhoto from "./ProductPhoto";
import SizeSelector from "./SizeSelector";
import { displayPrice } from "@/data/product-links";
import ColorSwatch from "./ColorSwatch";
import ProductBadges from "./ProductBadges";
import FilterBar from "./FilterBar";

function searchText(text: string) {
  return text.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "");
}

function colorTones(name: string) {
  return name.toLocaleLowerCase("es").split(/\s+con\s+/).map(part => {
    const tone = part.trim();
    return tone === "cafe" ? "café" : tone;
  }).filter(Boolean);
}

function ProductCard({ product }: { product: Product }) {
  const [chosenColor, setColor] = useState<string | null>(null);
  const color = product.colors.find(option => option.name === chosenColor)?.name ?? product.colors[0]?.name ?? null;
  const photo = product.colors.find(option => option.name === color)?.image ?? product.image;
  return <article id={`modelo-${product.id}`} tabIndex={-1} className="scroll-mt-32 overflow-hidden rounded-2xl border border-neutral-200 bg-white">
    <div className="relative">
      <ProductPhoto key={photo} filename={photo} name={color ? `${product.name}, ${color}` : product.name} includesBox={product.includesBox} />
      {product.isNew && <span className="pointer-events-none absolute left-3 top-3 rounded-full bg-(--accent) px-2.5 py-1 text-xs font-semibold text-(--ivory)">Nuevo</span>}
    </div>
    <div className="p-5">
      {product.collection === "Zapatos" ? <ProductBadges brand={product.brand} category={product.category} /> :
        <p className="mb-2 text-xs font-medium tracking-wider text-neutral-600 uppercase">
          {product.collection}{product.category && ` · ${product.category}`}
        </p>}
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-lg font-semibold">{product.name}</h3>
        <span className="text-sm font-medium">{displayPrice(product.price)}</span>
      </div>
      {product.description && <p className="mt-2 text-sm text-neutral-600">{product.description}</p>}
      {product.colors.length > 0 && <fieldset className="mt-3">
        <legend className="text-sm">Color</legend>
        <div className="mt-2 flex flex-wrap gap-3">{product.colors.map(option =>
          <ColorSwatch key={option.name} name={option.name} selected={option.name === color} onSelect={() => setColor(option.name)} />
        )}</div>
      </fieldset>}
      <SizeSelector key={color} product={product} color={color} />
    </div>
  </article>;
}

const icons: Record<Collection | "Todo", string> = {
  Todo: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  Zapatos: "M2 17V9l2-3c2 3 4 3 6 0l5 5 5 2q2 1 2 4v1H2z M2 15h20 M10 10l2-2m1 4 2-2",
  Relojes: "M19 12a7 7 0 1 1-14 0 7 7 0 1 1 14 0 M8 6l1-4h6l1 4M8 18l1 4h6l1-4M12 8v4l3 1",
  "Gafas de sol": "M2 10l2-5h2m16 5-2-5h-2M2 10h8v3a4 4 0 0 1-8 0zM14 10h8v3a4 4 0 0 1-8 0zM10 12q2-2 4 0",
  Manillas: "M4 8a9 9 0 1 0 16 0 M4 8a8 4 0 1 0 16 0 8 4 0 1 0-16 0 M12 12v3m-2 2 2-2 2 2-2 2z",
  Combos: "M2 8h20v4H2z M4 12v9h16v-9 M12 8v13 M12 8C1 8 6-4 12 8c6-12 11 0 0 0",
  Gorras: "M3 14V12a8 8 0 0 1 16 0v2H3Zm8-10q4 3 3 10m0 0 5 4q3 1 3-1l-3-3M3 14l9 4q4 2 7 0M10 3h2",
};

export default function ProductGrid({ products }: { products: Product[] }) {
  const { collection, selectCollection } = useCategory();
  const selected = collection ? products.filter(product => product.collection === collection) : products;
  return <section id="modelos" aria-label="Catálogo" className="min-h-60 scroll-mt-16 pt-5">
    <h2 className="sr-only">{collection ?? "Todo el catálogo"}</h2>
    <nav aria-label="Explorar colecciones" className="collection-strip">
      {(Object.keys(icons) as (keyof typeof icons)[]).map(label => {
        const value = label === "Todo" ? null : label;
        return <button key={label} type="button" aria-pressed={collection === value}
          aria-controls="resultados" onClick={() => selectCollection(value)}>
          <svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
            <path d={icons[label]} />
          </svg>
          {label}
        </button>;
      })}
    </nav>
    <Results key={collection ?? "all"} products={selected} />
  </section>;
}

// Referencias con pantalla digital (incluidas las mixtas) sin «Digital» en su nombre.
function isDigitalWatch(product: Product) {
  if (product.collection !== "Relojes") return false;
  if (/\bDIGITAL\b/i.test(product.name)) return true;
  const ref = product.name.match(/\bREF ([IR])(\d+)$/);
  if (!ref) return false;
  const number = Number(ref[2]);
  if (ref[1] === "I") return number >= 1 && number <= 38;
  return (number >= 27 && number <= 35) || (number >= 39 && number <= 43)
    || (number >= 164 && number <= 173) || (number >= 179 && number <= 185);
}

function Results({ products }: { products: Product[] }) {
  const { collection, selectCollection, filter, setFilter, sizeFilter, setSizeFilter, brand, setBrand, query } = useCategory();
  const shoes = collection === null || collection === "Zapatos";
  const [guide, setGuide] = useState(false);
  const terms = searchText(query).trim().split(/\s+/).filter(Boolean);
  const brands = [...new Set(products.map(product => product.brand))].sort((a, b) => a.localeCompare(b, "es"));
  const [order, setOrder] = useState("default");
  const [footwearType, setFootwearType] = useState("Todos");
  const [onlyNew, setOnlyNew] = useState(false);
  const [onlyDigital, setOnlyDigital] = useState(false);
  const [selectedTones, setSelectedTones] = useState<string[]>([]);
  function resetFilters() {
    setFilter("Todos");
    setSizeFilter({ mode: "all" });
    setBrand("");
    setFootwearType("Todos");
    setOnlyNew(false);
    setOnlyDigital(false);
    setSelectedTones([]);
    setOrder("default");
  }
  const tones = [...new Set(products.flatMap(product => product.colors.flatMap(option => colorTones(option.name))))]
    .sort((a, b) => a.localeCompare(b, "es"));
  const newCount = products.filter(product => product.isNew).length;
  const availableSizes = (product: Product) => product.variants.filter(v => v.stock > 0).map(v => v.size);
  const sizes = [...new Set(products.flatMap(availableSizes))].sort((a, b) => a - b);
  const matchingProducts = products.filter(product => {
    const digital = isDigitalWatch(product);
    if (onlyDigital && !digital) return false;
    const text = searchText(`${product.collection} ${product.name} ${product.brand} ${product.category ?? ""}${digital ? " digitales" : ""}`);
    return (footwearType === "Todos" || product.footwearType === footwearType)
      && (!onlyNew || product.isNew) && terms.every(term => text.includes(term)) && (filter === "Todos" || product.category === filter)
      && (!brand || product.brand === brand) && matchesSizes(availableSizes(product), sizeFilter);
  });
  const visible = selectedTones.length === 0 && sizeFilter.mode === "all" ? matchingProducts : matchingProducts.flatMap(product => {
    if (!product.colors.length && !selectedTones.length) return [product];
    const colors = product.colors.filter(option => {
      const tones = colorTones(option.name);
      if (!selectedTones.every(tone => tones.includes(tone))) return false;
      if (product.collection !== "Zapatos") return true;
      return product.variants.some(variant => variant.color === option.name && variant.stock > 0
        && matchesSizes([variant.size], sizeFilter));
    });
    return colors.length ? [{ ...product, colors }] : [];
  });
  if (order !== "default") visible.sort((a, b) => {
    if (a.price === null || b.price === null) return Number(a.price === null) - Number(b.price === null);
    return order === "ascending" ? a.price - b.price : b.price - a.price;
  });
  if (!products.length) return <>
    <FilterBar count={0} onReset={resetFilters}><p>Sin productos en esta colección.</p></FilterBar>
    <div id="resultados" aria-live="polite">
      <span className="sr-only">Sin productos en esta colección.</span>
      <button type="button" onClick={() => selectCollection(null)}
        className="cursor-pointer rounded-full border border-neutral-300 px-4 text-sm hover:border-neutral-600">Ver todo</button>
    </div>
  </>;
  return <>
    <div className="mb-3 flex flex-wrap items-center gap-3 text-sm">
      <span aria-live="polite" className="text-neutral-600">{visible.length} {visible.length === 1 ? "producto" : "productos"}</span>
      {newCount > 0 && <span className="rounded-full bg-[#ebd7b5] px-2 py-1 text-xs font-semibold text-(--ink)">{newCount} {newCount === 1 ? "nuevo" : "nuevos"}</span>}
      {shoes && <button type="button" aria-expanded={guide} onClick={() => setGuide(!guide)}
        className="ml-auto cursor-pointer underline underline-offset-4 hover:text-neutral-600">{guide ? "Cerrar guía" : "Guía de tallas"}</button>}
    </div>
    {shoes && guide && <SizeGuide sizes={sizes} />}
    <FilterBar count={visible.length} onReset={resetFilters}>
      {products.some(product => product.category) && <CategoryFilter />}
      {(collection === null || collection === "Relojes") &&
        <label className="flex min-h-10 cursor-pointer items-center justify-between gap-3 rounded-lg border border-neutral-300 px-3 py-2 font-medium hover:border-(--brass)">
          Relojes digitales
          <input type="checkbox" checked={onlyDigital} aria-controls="resultados"
            className="size-5 cursor-pointer accent-(--accent)"
            onChange={event => setOnlyDigital(event.target.checked)} />
        </label>}
      {shoes && <>
      <label>Tipo de calzado
        <select className={selectStyle} value={footwearType} onChange={event => setFootwearType(event.target.value)}>
          <option>Todos</option>
          <option>Guayos</option>
          <option>Tenis</option>
          <option>Botas</option>
        </select>
      </label>
      <SizeFilterControls sizes={sizes} />
      </>}
      <fieldset>
        <legend>Colores</legend>
        <select aria-label="Añadir color al filtro" aria-controls="resultados" value="" className={selectStyle}
          onChange={event => setSelectedTones([...selectedTones, event.target.value])}>
          <option value="" disabled>{selectedTones.length ? "Añadir otro color" : "Todos los colores"}</option>
          {tones.filter(tone => !selectedTones.includes(tone)).map(tone =>
            <option key={tone} value={tone}>{tone[0].toUpperCase() + tone.slice(1)}</option>)}
        </select>
        {selectedTones.length > 0 && <div className="mt-1 flex flex-wrap gap-1">
          {selectedTones.map(tone => <button key={tone} type="button" aria-label={`Quitar color ${tone}`}
            className="min-h-10 rounded-full border border-neutral-300 px-3 hover:border-neutral-700"
            onClick={() => setSelectedTones(current => current.filter(value => value !== tone))}>
            {tone} <span aria-hidden="true">×</span>
          </button>)}
        </div>}
      </fieldset>
      <button type="button" role="switch" aria-checked={onlyNew} aria-controls="resultados"
        onClick={() => setOnlyNew(active => !active)}
        className="group flex min-h-10 cursor-pointer items-center justify-between gap-3 self-end rounded-lg border border-neutral-300 px-3 py-2 text-left font-medium hover:border-(--brass)">
        Últimos agregados
        <span aria-hidden="true" className="flex h-6 w-11 shrink-0 items-center rounded-full bg-neutral-500 p-0.5 group-aria-checked:bg-(--accent) motion-safe:transition-colors motion-safe:duration-200">
          <span className="size-5 rounded-full bg-[#fff] group-aria-checked:translate-x-5 motion-safe:transition-transform motion-safe:duration-200 motion-safe:ease-out" />
        </span>
      </button>
      <label>Marca
        <select className={selectStyle} value={brand} onChange={event => setBrand(event.target.value)}>
          <option value="">Todas las marcas</option>
          {brands.map(name => <option key={name}>{name}</option>)}
        </select>
      </label>
      <label>Ordenar por precio
        <select className={selectStyle} value={order} onChange={event => setOrder(event.target.value)}>
          <option value="default">Predeterminado</option>
          <option value="ascending">Menor a mayor</option>
          <option value="descending">Mayor a menor</option>
        </select>
      </label>
    </FilterBar>
    {!visible.length && <p>No encontramos productos. Prueba otro texto o cambia los filtros.</p>}
    <div id="resultados" className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
      {visible.map(product => <ProductCard key={product.id} product={product} />)}
    </div>
  </>;
}
