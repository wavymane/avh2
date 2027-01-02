import type { Collection } from "@/types/product";

const accessories = [
  "Bvlgari", "Cartier", "Casio", "Chanel", "Diray", "TAG Heuer", "Guess", "Hublot", "iTaiTek",
  "Richard Mille", "Rolex", "Tommy Hilfiger", "Tous", "Lacoste", "Emporio Armani", "Fendi",
  "Versace", "Gucci", "Dior", "Diesel", "Alo", "Off-White", "Superdry", "Porsche", "Oakley",
  "Oakland Athletics", "Chicago White Sox", "New York Yankees", "Chicago Cubs", "Curren",
];

const aliases: Record<string, string[]> = {
  "Miu Miu": ["MIU MIU", "MIUMIU"],
  Prada: ["PRADA"],
  Fairwhale: ["FAIRWHALE"],
  Invicta: ["INVICTA"],
  Loto: ["LOTO"],
  "Q&Q": ["Q&Q"],
  Quartz: ["QUARTZ"],
  Swatch: ["SWATCH"],
  TechnoMarine: ["TECHNOMARINE"],
  Adidas: ["AD", "ADIDAS", "ADISTAR", "SAMBA", "SUPER STAR", "SUPERSTAR"],
  "New Balance": ["NB", "NEW B", "NEW BALANCE"],
  Nike: ["NIKE", "AF1", "FREE METCON", "A BATHING APE", "GUAYO NIKE", "R1 DUNK LOW", "OFF-WHITE", "OFF WHITE"],
  Amiri: ["AMIRI"],
  Jordan: ["JORDAN", "RETRO 1", "GUAYO JORDAN"],
  On: ["ON", "ONRUNNING", "CLOUDTEC"],
  Hoka: ["HOKA"],
  Converse: ["CONVERSE"],
  Vans: ["VANS"],
  Timberland: ["TIMBERLAND"],
  Valentino: ["VALENTINO"],
  "Louis Vuitton": ["LOUIS VUITTON", "LUIS VUITTON", "LV"],
  "Alexander McQueen": ["ALEXANDER MC", "ALEXANDER MCQUEEN"],
  Bape: ["BAPE"],
  "Dolce & Gabbana": ["DOLCE & GABBANA", "DOLCE GABBANA"],
  "Hugo Boss": ["HUGO BOSS", "HUGO"],
  Puma: ["PUMA"],
  Reebok: ["REEBOK"],
  "Under Armour": ["UNDER ARMOUR", "BOTA UNDER"],
  "Le Coq Sportif": ["LECOQ SPORT", "LE COQ SPORTIF"],
};

export function brandFor(model: string, collection: Collection = "Zapatos"): string {
  const name = model.trim().toUpperCase().replace(/\s+/g, " ");
  if (collection !== "Zapatos") {
    const brand = accessories.find(label => name.startsWith(`${label.toUpperCase()} `));
    if (brand) return brand;
  }
  for (const [brand, prefixes] of Object.entries(aliases)) {
    if (prefixes.some(prefix => name === prefix || name.startsWith(`${prefix} `))) return brand;
  }
  return "Marca por confirmar";
}
