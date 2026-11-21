// Portada del inicio: título a la izquierda y una franja de fotos que avanza sola de derecha a izquierda.
// La página se baja con el scroll normal; la franja no depende del scroll.
// Se detiene al pasar el mouse o al enfocarla con el teclado, y queda quieta con "reducir movimiento".
import { icono } from "./ilustraciones.js?v=20261122k";
import { esc } from "./ui.js?v=20261122k";

export const FOTOS = [
  { src: "assets/img/raee-contenedor-lleno.webp", alt: "Contenedor de reciclaje verde lleno de celulares, monitores, teclados y cables en desuso" },
  { src: "assets/img/raee-laptops-verde.webp", alt: "Laptops en desuso apiladas sobre un contenedor de reciclaje verde" },
  { src: "assets/img/raee-contenedor-azul.webp", alt: "Monitor, teclado, fuente de poder y mouse viejos dentro de un contenedor de reciclaje azul" },
];

// cifras: [{ palabra, valor, unidad }] x3; acciones: [{ href, texto, clase }]
export function portadaHtml({ cifras, acciones }) {
  const tarjetas = (copia) => FOTOS.map((f, i) => {
    const c = cifras[i];
    return `<figure class="hz-tarjeta hz-t${i + 1}"${copia ? ' aria-hidden="true"' : ""}>
      <div class="hz-foto"><img src="${f.src}" alt="${copia ? "" : esc(f.alt)}" decoding="async"></div>
      <figcaption><span class="hz-palabra">${esc(c.palabra)}</span>
        <span class="hz-dato"><b>${esc(c.valor)}</b>${c.unidad ? ` ${esc(c.unidad)}` : ""}<i>0${i + 1}</i></span></figcaption>
    </figure>`;
  }).join("");
  return `<section class="hz" aria-label="Portada">
    <div class="hz-texto">
      <h1>Dale una <em>nueva</em> vida a cada <em>equipo</em></h1>
      <div class="hz-acciones">${acciones.map((a) => `<a class="btn ${a.clase || ""}" href="${a.href}">${esc(a.texto)} ${icono("flechaDer")}</a>`).join("")}</div>
    </div>
    <div class="hz-banda">
      <div class="hz-pista">${tarjetas(false)}${tarjetas(true)}</div>
    </div>
  </section>`;
}

export function activarPortada(raiz) {
  const sec = raiz.querySelector(".hz");
  if (!sec) return;
  // Si falta una foto, la tarjeta conserva su fondo y la franja sigue moviéndose.
  sec.querySelectorAll("img").forEach((im) => im.addEventListener("error", () => im.closest(".hz-foto")?.classList.add("sin-foto"), { once: true }));
}
