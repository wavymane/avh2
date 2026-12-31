import { readdir } from "node:fs/promises";
import path from "node:path";
import { brandFor } from "./brands";
import { isPhoto, latestAdditions, photoDetails } from "./new-arrivals";
import type { Category, Collection, Product } from "@/types/product";

function collectionFor(name: string): Collection {
  if (/^combos?\b/i.test(name)) return "Combos";
  if (/^reloj(?:es)?\b/i.test(name)) return "Relojes";
  if (/^gafas?\b/i.test(name)) return "Gafas de sol";
  if (/^(?:manillas?|pulseras?)\b/i.test(name)) return "Manillas";
  return "Zapatos";
}

function accessoryCategory(text: string): Category | null {
  switch (text.toLowerCase()) {
    case "dama": return "Mujer";
    case "caballero": return "Hombre";
    case "unisex": return "Unisex";
    case "niños": return "Niños";
    default: return null;
  }
}

function displayName(name: string): string {
  return name
    .replace(/^(?:LUIS VUITTON|LV)(?=\s|$)/i, "LOUIS VUITTON")
    .replace(/(^|\s)NIÑ(?=\s|$)/giu, " ")
    .replace(/\b(?:D|H|Hombre)\b/gi, "")
    .replace(/(\d)[DH]\b/gi, "$1")
    .replace(/\s+/g, " ")
    .trim();
}

function footwearTypeFor(name: string, image: string): Product["footwearType"] {
  // Hay dos fichas «NIKE ZOOM»: solo esta foto corresponde a guayos.
  if (image.toUpperCase() === "NIKE ZOOM_75000_40-43.JPG") return "Guayos";
  if (/\b(?:guayos?|f50|predator|mercurial|tiempo)\b/i.test(name) || /^nike colores 889\b/i.test(name)) return "Guayos";
  if (/\bbotas?\b/i.test(name) || ["TIMBERLAND 447", "JORDAN RETRO1 HIGH"].includes(displayName(name).toUpperCase())) return "Botas";
  return "Tenis";
}

function categoryFor(sizes: Set<number>): Category | null {
  const values = [...sizes];
  const women = values.some(size => size >= 36 && size <= 39);
  const men = values.some(size => size >= 40 && size <= 44);
  if (women && men) return "Unisex";
  if (women) return "Mujer";
  if (men) return "Hombre";
  return values.some(size => size < 36) ? "Niños" : null;
}

function parseSizes(text: string): Set<number> {
  const sizes = new Set<number>();
  for (const part of text.split(",")) {
    const match = /^(\d{2})(?:-(\d{2}))?$/.exec(part.trim());
    if (!match) continue;
    const first = Number(match[1]);
    const last = Number(match[2] ?? match[1]);
    for (let size = first; size <= last; size++) sizes.add(size);
  }
  return sizes;
}

export async function getProducts(): Promise<Product[]> {
  const entries = await readdir(path.join(process.cwd(), "public", "imagenes"), { withFileTypes: true });
  const photos = entries.filter(entry => entry.isFile() && isPhoto(entry.name))
    .map(entry => entry.name).sort((a, b) => a.localeCompare(b, "es", { numeric: true }));

  const products = new Map<string, Product>();
  const additions = await latestAdditions(photos);
  for (const image of photos) {
    const { name, priceText, sizeText, color, key } = photoDetails(image);
    const collection = collectionFor(name);
    const shoes = collection === "Zapatos";
    const model = shoes ? name : name.replace(/^(?:combos?|reloj(?:es)?|gafas?(?: de sol)?|manillas?|pulseras?)\s+/i, "");
    const entry: Product = products.get(key) ?? {
      id: key.replace(/\s/g, "-"),
      isNew: additions.has(key),
      name: shoes ? displayName(model) : model,
      brand: brandFor(model),
      collection,
      footwearType: shoes ? footwearTypeFor(name, image) : null,
      image,
      colors: [],
      category: shoes ? null : accessoryCategory(sizeText),
      price: /^\d+$/.test(priceText) ? Math.round(Number(priceText) * (shoes ? 1.8 : 1)) : null,
      variants: [],
    };
    if (color && !entry.colors.some(option => option.name === color)) {
      entry.colors.push({ name: color, image });
    }
    if (!shoes) {
      products.set(key, entry);
      continue;
    }
    const available = parseSizes(sizeText);
    const first = Math.min(36, ...available);
    const last = available.size && Math.max(...available) < 36 ? 35 : Math.max(44, ...available);
    for (let size = first; size <= last; size++) {
      const variant = entry.variants.find(option => option.color === color && option.size === size);
      if (!variant) entry.variants.push({ size, color, stock: available.has(size) ? 1 : 0 });
      else if (available.has(size)) variant.stock = 1;
    }
    entry.category = categoryFor(new Set(entry.variants.filter(v => v.stock > 0).map(v => v.size)));
    products.set(key, entry);
  }
  return [...products.values()];
}
