import { getProducts } from "@/data/products";
import ProductGrid from "@/components/tienda/ProductGrid";

export const metadata = {
  title: "A&V H² — a tu estilo",
  description: "Explora el catálogo de A&V H²: zapatos, relojes, gafas de sol, manillas y combos de reloj con manilla.",
};

export default async function Page() {
  const products = await getProducts();
  return (
    <main className="mx-auto max-w-6xl px-4 pb-12">
      <h1 className="sr-only">Catálogo de A&amp;V H²</h1>
      <ProductGrid products={products} />
    </main>
  );
}
