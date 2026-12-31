import type { Product } from "@/types/product";

export default function ProductBadges({ brand, category }: Pick<Product, "brand" | "category">) {
  return (
    <div className="mb-2 flex flex-wrap gap-1.5 text-xs font-medium">
      <span className="rounded-full bg-neutral-900 px-2 py-0.5 text-white">
        <span className="sr-only">Marca: </span>{brand}
      </span>
      <span className="rounded-full border border-[#d4b586] bg-[#f7ebd8] px-2 py-0.5 text-(--ink)">
        <span className="sr-only">Categoría: </span>{category ?? "Categoría por confirmar"}
      </span>
    </div>
  );
}
