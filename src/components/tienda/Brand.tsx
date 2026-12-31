import { Allura, Cormorant_Garamond } from "next/font/google";

const wordmark = Cormorant_Garamond({ subsets: ["latin"], weight: "600", style: "italic" });
const signature = Allura({ subsets: ["latin"], weight: "400" });

export function Wordmark() {
  return <span className={`${wordmark.className} wordmark`}>A<span>&amp;</span>V H²</span>;
}

export function Signature() {
  return <span className={`${signature.className} signature`}>a tu estilo</span>;
}

export function Intro() {
  return <div className="store-intro" aria-hidden="true">
    <Wordmark />
    <Signature />
  </div>;
}
