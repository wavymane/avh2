"use client";

import Image from "next/image";
import { photoUrl } from "@/data/product-links";
import { useRef, useState } from "react";

type Props = { filename: string; name: string; includesBox?: boolean };

export default function ProductPhoto({ filename, name, includesBox }: Props) {
  const [view, setView] = useState("Reloj");
  const [failed, setFailed] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  const src = view === "Reloj" ? photoUrl(filename) : `/caja-cartier/${view === "Caja abierta" ? "abierta" : "cerrada"}.jpeg`;
  const alt = view === "Reloj" ? name : `${view} incluida con ${name}`;

  return (
    <>
    <div className="relative grid aspect-square place-items-center overflow-hidden bg-neutral-100 text-neutral-900">
      {failed ? <span>Foto no disponible</span> : (
        <button type="button" aria-label={`Ampliar foto: ${alt}`} aria-haspopup="dialog"
          className="product-photo relative h-full w-full cursor-zoom-in focus-visible:-outline-offset-4"
          onClick={() => { setExpanded(true); dialog.current?.showModal(); }}>
          <Image key={src} src={src} alt={alt} fill sizes="(min-width: 1024px) 32vw, (min-width: 640px) 48vw, 100vw"
            className="object-contain" onError={() => setFailed(true)} />
        </button>
      )}
      <dialog ref={dialog} aria-label={`Foto ampliada: ${name}`} className="photo-viewer"
        onClose={() => setExpanded(false)}
        onClick={event => { if (event.target === event.currentTarget) dialog.current?.close(); }}>
        {expanded && <div className="relative flex h-full flex-col overflow-hidden rounded-2xl bg-neutral-100">
          <div className="flex items-center justify-between gap-4 bg-white px-4 py-2">
            <strong>{name}</strong>
            <button type="button" onClick={() => dialog.current?.close()}
              className="rounded-full border border-neutral-300 px-4 py-2">Cerrar</button>
          </div>
          <div className="relative grow"><Image src={src} alt={alt} fill sizes="96vw" className="object-contain" /></div>
        </div>}
      </dialog>
    </div>
    {includesBox && <fieldset className="mx-4 mt-3">
      <legend className="mb-1 text-sm font-medium">Caja incluida</legend>
      <div className="flex flex-wrap gap-1">
        {["Reloj", "Caja abierta", "Caja cerrada"].map(label =>
          <button type="button" key={label} aria-pressed={view === label}
            onClick={() => { setFailed(false); setView(label); }}
            className="cursor-pointer rounded-lg border border-neutral-300 px-2 text-xs aria-pressed:bg-neutral-900 aria-pressed:text-white">
            {label}
          </button>)}
      </div>
    </fieldset>}
    </>
  );
}
