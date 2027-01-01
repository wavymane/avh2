import type { Metadata } from "next";
import { notFound } from "next/navigation";
import ProductPhoto from "@/components/tienda/ProductPhoto";
import SizeSelector from "@/components/tienda/SizeSelector";
import { displayPrice, photoUrl, productUrl, storefront } from "@/data/product-links";
import { getProductPage, getProductSlugs } from "@/data/product-pages";

type Props = { params: Promise<{ slug: string }> };

export async function generateStaticParams() {
  return (await getProductSlugs()).map(slug => ({ slug }));
}

async function detail({ params }: Props) {
  const { slug } = await params;
  const page = await getProductPage(slug);
  if (!page) notFound();
  const { product, color } = page;
  const name = [product.name, color].filter(Boolean).join(" · ");
  return { ...page, name, url: productUrl(product, color), preview: `${storefront}/vistas-previas/${slug}.jpg` };
}

export async function generateMetadata(props: Props): Promise<Metadata> {
  const { product, name, url, preview } = await detail(props);
  const title = `${name} | A&V H²`;
  const description = `${product.collection} · ${name} · ${displayPrice(product.price)}. Pide por WhatsApp.`;
  return {
    title, description, alternates: { canonical: url },
    openGraph: {
      title, description, url, type: "website", siteName: "A&V H²", locale: "es_CO",
      images: [{ url: preview, width: 600, height: 600, type: "image/jpeg", alt: name }],
    },
  };
}

export default async function ProductPage(props: Props) {
  const { product, color, image, name, url } = await detail(props);
  const schema = {
    "@context": "https://schema.org", "@type": "Product", name, url,
    image: `${storefront}${photoUrl(image)}`,
    color: color ?? undefined, category: product.collection,
    offers: product.price === null ? undefined : {
      "@type": "Offer", url, price: product.price, priceCurrency: "COP",
    },
  };
  return <main className="mx-auto max-w-4xl px-4 py-6">
    <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(schema).replace(/</g, "\\u003c") }} />
    <article className="grid overflow-hidden rounded-2xl border border-neutral-200 bg-white md:grid-cols-2 md:items-center">
      <div><ProductPhoto filename={image} name={name} includesBox={product.includesBox} /></div>
      <div className="p-5 md:p-8">
        <p className="text-sm text-neutral-600">{product.collection}{product.category && ` · ${product.category}`}</p>
        <h1 className="mt-2 text-2xl font-semibold">{product.name}</h1>
        <p className="mt-2 text-xl">{displayPrice(product.price)}</p>
        {product.description && <p className="mt-2 text-sm">{product.description}</p>}
        {color && <p className="mt-4 text-sm">Color: {color}</p>}
        <SizeSelector product={product} color={color} />
      </div>
    </article>
  </main>;
}
