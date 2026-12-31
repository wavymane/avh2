import { getProducts } from "@/data/products";
import ProductGrid from "@/components/tienda/ProductGrid";
import Image from "next/image";
import { Signature, Wordmark } from "@/components/tienda/Brand";

export const metadata = {
  title: "A&V H² — a tu estilo",
  description: "Explora el catálogo de A&V H²: zapatos, relojes, gafas de sol, manillas y combos de reloj con manilla.",
};

export default async function Page() {
  const products = await getProducts();
  return (
    <main id="inicio" className="mx-auto max-w-6xl scroll-mt-20 px-4 pb-12">
      <div className="store-hero">
        <Image src="/portada.webp" width={1440} height={960} preload
          alt="Tenis blancos con franjas negras, gafas de sol y reloj bajo la luz de la tarde" />
        <div className="hero-copy">
          <p>Calzado y accesorios</p>
          <h1><Wordmark /><Signature /></h1>
          <a href="#modelos" className="rounded-full">
            Explorar catálogo
            <svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 4v16m-7-7 7 7 7-7" />
            </svg>
          </a>
        </div>
      </div>
      <ProductGrid products={products} />
    </main>
  );
}
