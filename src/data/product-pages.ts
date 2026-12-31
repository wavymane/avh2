import { mkdir } from "node:fs/promises";
import path from "node:path";
import sharp from "sharp";
import type { Product } from "@/types/product";
import { getProducts } from "./products";
import { productSlug } from "./product-links";

type Detail = { product: Product; color: string | null; image: string };

async function indexProducts() {
  const pages = new Map<string, Detail>();
  for (const product of await getProducts()) {
    const options = product.colors.length ? product.colors : [{ name: null, image: product.image }];
    for (const { name: color, image } of options) {
      const slug = productSlug(product, color);
      if (pages.has(slug)) throw new Error(`Enlace duplicado: ${slug}`);
      pages.set(slug, { product, color, image });
    }
  }
  return pages;
}

// Compartir el índice entre las fichas que genera cada proceso de compilación.
let index: ReturnType<typeof indexProducts> | undefined;
function getIndex() {
  if (process.env.NODE_ENV !== "production") return indexProducts();
  return index ??= indexProducts();
}

export async function getProductPage(slug: string) {
  return (await getIndex()).get(slug);
}

export async function getProductSlugs() {
  const pages = await getIndex();
  const directory = path.join(process.cwd(), "public", "vistas-previas");
  await mkdir(directory, { recursive: true });
  const slugs = [...pages.keys()];
  for (let i = 0; i < slugs.length; i += 6) {
    await Promise.all(slugs.slice(i, i + 6).map(async slug => {
      const { image } = pages.get(slug)!;
      await sharp(path.join(process.cwd(), "public", "imagenes", image))
        .rotate().resize(600, 600, { fit: "contain", background: "white" })
        .jpeg({ quality: 78 }).toFile(path.join(directory, `${slug}.jpg`));
    }));
  }
  return slugs;
}
