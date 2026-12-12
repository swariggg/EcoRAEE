// FOTOS: las tres fotos del proyecto. El inicio las usa como carrusel de fondo y el login como franja que avanza.
import { esc } from "./ui.js?v=20261212a";

export const FOTOS = [
  { src: "assets/img/raee-contenedor-lleno.webp", alt: "Contenedor de reciclaje verde lleno de celulares, monitores, teclados y cables en desuso" },
  { src: "assets/img/raee-laptops-verde.webp", alt: "Laptops en desuso apiladas sobre un contenedor de reciclaje verde" },
  { src: "assets/img/raee-contenedor-azul.webp", alt: "Monitor, teclado, fuente de poder y mouse viejos dentro de un contenedor de reciclaje azul" },
];

// Portada: la foto del carrusel llena todo el fondo (cambia sola con fundido y zoom lento), el título aparece palabra
// por palabra sobre un panel de vidrio que desenfoca la foto, y abajo van las cifras del rol sincronizadas con la foto.
// cifras: [{ palabra, valor, dec, unidad }] x3 (una por foto); acciones: [{ href, texto, clase }]
const PAUSA_MS = 6500;
const TITULO = [["Dale una"], ["nueva", 1], ["vida a cada"], ["equipo", 1]];

export function portadaHtml({ cifras, acciones }) {
  let n = 0;
  const palabras = TITULO.map(([t, acento]) => t.split(" ").map((w) => `<span class="ph-w${acento ? " acento" : ""}" style="--d:${400 + 110 * n++}ms"><span>${esc(w)}</span></span>`).join(" ")).join(" ");
  const fondos = FOTOS.map((f, i) => `<img class="ph-img${i ? "" : " activa"}" src="${f.src}" alt="" decoding="async"${i ? ' loading="lazy"' : ""}>`).join("");
  const datos = cifras.map((c, i) => `<li class="ph-dato${i ? "" : " activa"}" style="--i:${i}">
      <span class="ph-palabra">${esc(c.palabra)}</span>
      <span class="ph-valor"><b data-contar="${Number(c.valor) || 0}" data-dec="${c.dec || 0}">0</b> <small>${esc(c.unidad || "")}</small></span></li>`).join("");
  const puntos = FOTOS.map((f, i) => `<button type="button" class="ph-punto${i ? "" : " activa"}" aria-label="Ver foto ${i + 1}: ${esc(f.alt)}" aria-current="${i ? "false" : "true"}"></button>`).join("");
  return `<section class="ph" aria-label="Portada" aria-roledescription="carrusel">
    <div class="ph-fondo">${fondos}</div><div class="ph-velo"></div>
    <div class="ph-contenido"><div class="ph-vidrio">
      <p class="ph-sobre">EcoRAEE Cloud</p>
      <h1>${palabras}</h1>
      <div class="ph-acciones">${acciones.map((a) => `<a class="btn ${a.clase || ""}" href="${a.href}">${esc(a.texto)}</a>`).join("")}</div>
    </div></div>
    <ul class="ph-datos" aria-label="Cifras de su perfil">${datos}</ul>
    <div class="ph-puntos" role="group" aria-label="Fotos de la portada">${puntos}</div>
  </section>`;
}

export function activarPortada(raiz) {
  const sec = raiz.querySelector(".ph");
  if (!sec) return;
  const imgs = [...sec.querySelectorAll(".ph-img")], datos = [...sec.querySelectorAll(".ph-dato")], puntos = [...sec.querySelectorAll(".ph-punto")];
  imgs.forEach((im) => im.addEventListener("error", () => im.classList.add("sin-foto"), { once: true }));
  let actual = 0, reloj = null;
  const ir = (k) => {
    actual = (k + imgs.length) % imgs.length;
    [imgs, datos, puntos].forEach((lista) => lista.forEach((el, i) => el.classList.toggle("activa", i === actual)));
    puntos.forEach((pt, i) => pt.setAttribute("aria-current", i === actual ? "true" : "false"));
  };
  const parar = () => { clearInterval(reloj); reloj = null; };
  const seguir = () => { if (!reloj && !matchMedia("(prefers-reduced-motion: reduce)").matches) reloj = setInterval(() => ir(actual + 1), PAUSA_MS); };
  puntos.forEach((pt, i) => pt.addEventListener("click", () => { ir(i); parar(); seguir(); }));
  sec.addEventListener("mouseenter", parar); sec.addEventListener("mouseleave", seguir);
  sec.addEventListener("focusin", parar); sec.addEventListener("focusout", seguir);
  // Si el inicio se reemplaza por otra pantalla, el reloj se detiene solo.
  const vigila = setInterval(() => { if (!sec.isConnected) { parar(); clearInterval(vigila); } }, 2000);
  seguir();
}
