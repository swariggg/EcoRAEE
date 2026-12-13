// FOTOS: las tres fotos del proyecto. El inicio las usa como carrusel de fondo y el login como franja que avanza.
import { esc } from "./ui.js?v=20261212c";

export const FOTOS = [
  { src: "assets/img/raee-contenedor-lleno.webp", alt: "Contenedor de reciclaje verde lleno de celulares, monitores, teclados y cables en desuso" },
  { src: "assets/img/raee-laptops-verde.webp", alt: "Laptops en desuso apiladas sobre un contenedor de reciclaje verde" },
  { src: "assets/img/raee-contenedor-azul.webp", alt: "Monitor, teclado, fuente de poder y mouse viejos dentro de un contenedor de reciclaje azul" },
];

// Portada: las fotos del carrusel llenan todo el fondo sobre azul (el azul tapa la pixelación al ampliarlas) y cambian rápido;
// el título se escribe letra por letra con un halo oscuro alrededor para que se lea sobre cualquier foto. Es interactiva:
// las fotos y las cifras siguen al puntero, las cifras se inclinan, los botones son magnéticos y una cifra cambia la foto.
// cifras: [{ palabra, valor, dec, unidad }] x3 (una por foto); acciones: [{ href, texto, clase }]
const PAUSA_MS = 3800;
const TITULO = "Dale una nueva vida a cada equipo";

// Cada letra es un span con su turno (--k): el CSS las enciende una a una y mueve un cursor que las acompaña.
function titulo(texto) {
  let k = 0;
  const palabras = texto.split(" ").map((p) => `<span class="ph-p">${[...p].map((c) => `<span class="ph-c" style="--k:${k++}">${esc(c)}</span>`).join("")}</span>`);
  return { html: palabras.join(" "), letras: k };
}

export function portadaHtml({ cifras, acciones }) {
  const t = titulo(TITULO);
  const fondos = FOTOS.map((f, i) => `<img class="ph-img${i ? "" : " activa"}" src="${f.src}" alt="" decoding="async"${i ? ' loading="lazy"' : ""}>`).join("");
  const datos = cifras.map((c, i) => `<li class="ph-dato${i ? "" : " activa"}" style="--i:${i}" tabindex="0" data-foto="${i}">
      <span class="ph-palabra">${esc(c.palabra)}</span>
      <span class="ph-valor"><b data-contar="${Number(c.valor) || 0}" data-dec="${c.dec || 0}">0</b> <small>${esc(c.unidad || "")}</small></span></li>`).join("");
  const puntos = FOTOS.map((f, i) => `<button type="button" class="ph-punto${i ? "" : " activa"}" aria-label="Ver foto ${i + 1}: ${esc(f.alt)}" aria-current="${i ? "false" : "true"}"></button>`).join("");
  return `<section class="ph" aria-label="Portada" aria-roledescription="carrusel" style="--ph-pausa:${PAUSA_MS}ms;--ph-fin:${t.letras}">
    <div class="ph-fondo">${fondos}</div><div class="ph-velo"></div><div class="ph-luz" aria-hidden="true"></div>
    <div class="ph-contenido">
      <p class="ph-sobre">EcoRAEE Cloud</p>
      <h1 aria-label="${esc(TITULO)}"><span aria-hidden="true">${t.html}<i class="ph-cursor"></i></span></h1>
      <div class="ph-acciones">${acciones.map((a) => `<a class="btn ${a.clase || ""}" href="${a.href}" data-magnetico>${esc(a.texto)}</a>`).join("")}</div>
    </div>
    <ul class="ph-datos" aria-label="Cifras de su perfil">${datos}</ul>
    <div class="ph-puntos" role="group" aria-label="Fotos de la portada">${puntos}</div>
  </section>`;
}

export function activarPortada(raiz) {
  const sec = raiz.querySelector(".ph");
  if (!sec) return;
  const imgs = [...sec.querySelectorAll(".ph-img")], datos = [...sec.querySelectorAll(".ph-dato")], puntos = [...sec.querySelectorAll(".ph-punto")];
  imgs.forEach((im) => im.addEventListener("error", () => im.classList.add("sin-foto"), { once: true }));
  const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let actual = 0, reloj = null;
  const ir = (k) => {
    actual = (k + imgs.length) % imgs.length;
    [imgs, datos, puntos].forEach((lista) => lista.forEach((el, i) => el.classList.toggle("activa", i === actual)));
    puntos.forEach((pt, i) => pt.setAttribute("aria-current", i === actual ? "true" : "false"));
  };
  const parar = () => { clearInterval(reloj); reloj = null; };
  const seguir = () => { if (!reloj && !quieto) reloj = setInterval(() => ir(actual + 1), PAUSA_MS); };
  puntos.forEach((pt, i) => pt.addEventListener("click", () => { ir(i); parar(); seguir(); }));
  datos.forEach((d, i) => { d.addEventListener("click", () => { ir(i); parar(); seguir(); }); d.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); ir(i); } }); });
  // El carrusel se detiene solo con el teclado (foco) o si la pestaña no se ve; el puntero no lo frena para que siga moviéndose.
  sec.addEventListener("focusin", parar); sec.addEventListener("focusout", seguir);
  document.addEventListener("visibilitychange", () => (document.hidden ? parar() : seguir()));
  const vigila = setInterval(() => { if (!sec.isConnected) { parar(); clearInterval(vigila); } }, 2000);
  seguir();
  if (quieto || !matchMedia("(hover: hover) and (pointer: fine)").matches) return;

  // Interacción con el puntero: todo con transform/opacity y un solo requestAnimationFrame.
  let px = 0, py = 0, cx = 0, cy = 0, raf = 0;
  const pasoRaf = () => {
    cx += (px - cx) * 0.08; cy += (py - cy) * 0.08;
    sec.style.setProperty("--px", cx.toFixed(3)); sec.style.setProperty("--py", cy.toFixed(3));
    raf = Math.abs(px - cx) + Math.abs(py - cy) > 0.002 ? requestAnimationFrame(pasoRaf) : 0;
  };
  sec.addEventListener("pointermove", (e) => {
    const r = sec.getBoundingClientRect();
    px = (e.clientX - r.left) / r.width - 0.5; py = (e.clientY - r.top) / r.height - 0.5;
    sec.style.setProperty("--mx", `${e.clientX - r.left}px`); sec.style.setProperty("--my", `${e.clientY - r.top}px`);
    raf ||= requestAnimationFrame(pasoRaf);
  });
  sec.addEventListener("pointerleave", () => { px = 0; py = 0; raf ||= requestAnimationFrame(pasoRaf); });
  // Cifras: se inclinan hacia el puntero.
  datos.forEach((d) => {
    d.addEventListener("pointermove", (e) => {
      const r = d.getBoundingClientRect();
      d.style.setProperty("--ry", `${(((e.clientX - r.left) / r.width) - 0.5) * 10}deg`);
      d.style.setProperty("--rx", `${-(((e.clientY - r.top) / r.height) - 0.5) * 10}deg`);
    });
    d.addEventListener("pointerleave", () => { d.style.removeProperty("--ry"); d.style.removeProperty("--rx"); });
  });
  // Botones magnéticos: se acercan un poco al puntero.
  sec.querySelectorAll("[data-magnetico]").forEach((b) => {
    b.addEventListener("pointermove", (e) => {
      const r = b.getBoundingClientRect();
      b.style.setProperty("--tx", `${(e.clientX - (r.left + r.width / 2)) * 0.18}px`);
      b.style.setProperty("--ty", `${(e.clientY - (r.top + r.height / 2)) * 0.28}px`);
    });
    b.addEventListener("pointerleave", () => { b.style.removeProperty("--tx"); b.style.removeProperty("--ty"); });
  });
}
