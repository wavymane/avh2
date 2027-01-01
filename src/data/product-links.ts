import type { Collection, Product } from "@/types/product";

export const photoFolders = {
  Zapatos: "zapatos", Relojes: "relojes", "Gafas de sol": "gafas", Manillas: "manillas", Combos: "combos", Gorras: "gorras",
} satisfies Record<Collection, string>;

export function photoUrl(image: string) {
  return `/${image.split("/").map(encodeURIComponent).join("/")}`;
}

export const storefront = "https://avh2.vercel.app";
const pesos = new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 0 });

export function displayPrice(price: number | null) {
  return price === null ? "Precio por confirmar" : pesos.format(price);
}

export function productSlug(product: Product, color: string | null) {
  const name = [product.collection, product.name, color].filter(Boolean).join(" ")
    .normalize("NFD").replace(/\p{M}/gu, "").toLowerCase()
    .replace(/[^a-z0-9]+/g, "-").replace(/-$/, "");
  // Hay fichas que se ven iguales al normalizar las referencias y los acentos.
  let key = 0;
  for (const char of `${product.id}:${color}`) key = (Math.imul(key, 31) + char.charCodeAt(0)) >>> 0;
  return `${name}-${key.toString(36)}`;
}

export function productUrl(product: Product, color: string | null) {
  return `${storefront}/producto/${productSlug(product, color)}/`;
}

export function orderMessage(product: Product, color: string | null, size?: number) {
  return [
    "¡Hola! Quiero pedir este producto:",
    `${product.collection}: ${product.name}`,
    ...(product.includesBox ? ["Caja incluida"] : []),
    `Color: ${color ?? "El de la foto"}`,
    ...(size === undefined ? [] : [`Talla EU: ${size}`]),
    `Precio: ${displayPrice(product.price)}`,
    "",
    productUrl(product, color),
  ].join("\n");
}
