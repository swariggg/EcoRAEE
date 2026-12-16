// Gráficas sencillas en HTML y SVG (sin librerías): barras, anillo, columnas, mosaico y medidor.
// Reglas: una sola escala por gráfica, marcas finas con el extremo redondeado, 2 px de separación entre rellenos, leyenda con valores,
// tooltip al pasar el puntero o enfocar, una tabla oculta para lectores de pantalla y animación de entrada al verse en pantalla.
import { esc, fmt } from "./ui.js?v=20261216b";

const tabla = (titulo, filas) => `<table class="sr-only"><caption>${esc(titulo)}</caption><tbody>${filas.map(([a, b]) => `<tr><th scope="row">${esc(a)}</th><td>${esc(b)}</td></tr>`).join("")}</tbody></table>`;
const tip = (t) => esc(t);

/** Barras horizontales: items [{ etiqueta, valor, texto?, nota?, href?, color? }]. Una sola escala (0 al máximo). */
export function barrasH(items, { titulo = "Barras", unidad = "" } = {}) {
  const u = (v) => (Array.isArray(unidad) ? (Number(v) === 1 ? unidad[0] : unidad[1]) : unidad);     // unidad: "kg" o ["equipo", "equipos"]
  const max = Math.max(1, ...items.map((i) => i.valor));
  const filas = items.map((it, i) => {
    const dentro = `<span class="gr-et">${esc(it.etiqueta)}</span><span class="gr-pista"><i></i></span><span class="gr-val"><b data-contar="${it.valor}" data-dec="${it.dec || 0}">${fmt.num(it.valor, it.dec || 0)}</b>${u(it.valor) ? ` <small>${u(it.valor)}</small>` : ""}</span>`;
    const atr = `class="gr-fila" data-tip="${tip(`${it.etiqueta}: ${fmt.num(it.valor, it.dec || 0)}${u(it.valor) ? " " + u(it.valor) : ""}${it.nota ? " · " + it.nota : ""}`)}"`;
    return `<li style="--v:${(it.valor / max).toFixed(4)};--i:${i};${it.color ? `--c:${it.color}` : ""}">${it.href ? `<a ${atr} href="${it.href}">${dentro}</a>` : `<div ${atr} tabindex="0">${dentro}</div>`}</li>`;
  }).join("");
  return `<ul class="gr-barras">${filas}</ul>${tabla(titulo, items.map((i) => [i.etiqueta, `${fmt.num(i.valor, i.dec || 0)} ${u(i.valor)}`]))}`;
}

/** Anillo: items [{ etiqueta, valor }], centro { valor, texto }. Los colores siguen el orden fijo de la paleta. */
export function anillo(items, { centro, titulo = "Anillo", unidad = "" } = {}) {
  const total = items.reduce((a, i) => a + i.valor, 0) || 1;
  const R = 46, C = 2 * Math.PI * R, GAP = items.length > 1 ? 2.2 : 0;
  let acum = 0;
  const arcos = items.map((it, i) => {
    const len = Math.max(0, (it.valor / total) * C - GAP), ini = acum; acum += (it.valor / total) * C;
    return `<circle class="gr-arco" data-i="${i}" cx="60" cy="60" r="${R}" style="--len:${len.toFixed(2)};--c:${C.toFixed(2)};--off:${(-ini).toFixed(2)};--k:${i};stroke:var(--gr-${(i % 8) + 1})" data-tip="${tip(`${it.etiqueta}: ${fmt.num(it.valor)}${unidad ? " " + unidad : ""} (${fmt.num((it.valor / total) * 100, 1)} %)`)}" role="img" aria-label="${tip(`${it.etiqueta}: ${fmt.num(it.valor)}${unidad ? " " + unidad : ""} (${fmt.num((it.valor / total) * 100, 1)} %)`)}" tabindex="0"/>`;
  }).join("");
  const leyenda = items.map((it, i) => `<li data-i="${i}"><i style="background:var(--gr-${(i % 8) + 1})"></i><span>${esc(it.etiqueta)}</span><b>${fmt.num(it.valor)}</b><small>${fmt.num((it.valor / total) * 100, 0)} %</small></li>`).join("");
  return `<div class="gr-anillo"><svg viewBox="0 0 120 120" role="img" aria-label="${esc(titulo)}"><circle class="gr-riel" cx="60" cy="60" r="${R}"/>${arcos}
    ${centro ? `<text x="60" y="58" class="gr-c-valor"><tspan data-contar="${centro.valor}" data-dec="${centro.dec || 0}">${fmt.num(centro.valor, centro.dec || 0)}</tspan></text><text x="60" y="74" class="gr-c-texto">${esc(centro.texto)}</text>` : ""}</svg>
    <ul class="gr-leyenda">${leyenda}</ul></div>${tabla(titulo, items.map((i) => [i.etiqueta, fmt.num(i.valor)]))}`;
}

/** Columnas: items [{ etiqueta, valor, texto? }]. Una sola escala; la etiqueta del eje se muestra solo cada cierto número. */
export function columnas(items, { titulo = "Columnas", unidad = "" } = {}) {
  const max = Math.max(1, ...items.map((i) => i.valor));
  const salto = Math.ceil(items.length / 8);
  const cols = items.map((it, i) => `<li style="--v:${(it.valor / max).toFixed(4)};--i:${i}" data-tip="${tip(`${it.etiqueta}: ${fmt.num(it.valor, it.dec || 0)}${unidad ? " " + unidad : ""}`)}" role="img" aria-label="${tip(`${it.etiqueta}: ${fmt.num(it.valor, it.dec || 0)}${unidad ? " " + unidad : ""}`)}" tabindex="0"><span class="gr-col"><i></i></span><small>${i % salto === 0 ? esc(it.etiqueta) : ""}</small></li>`).join("");
  return `<ul class="gr-columnas" style="--n:${items.length}">${cols}</ul>${tabla(titulo, items.map((i) => [i.etiqueta, `${fmt.num(i.valor, i.dec || 0)} ${unidad}`]))}`;
}

/** Mosaico de calor: una celda por elemento, color por rango de 0 a 100 % (una sola tonalidad, de claro a oscuro). */
export function mosaico(items, { titulo = "Mosaico" } = {}) {
  const rango = (p) => (p >= 90 ? 6 : p >= 70 ? 5 : p >= 50 ? 4 : p >= 30 ? 3 : p >= 10 ? 2 : 1);
  const celdas = items.map((it, i) => `<a class="gr-celda r${rango(it.pct)}${it.pct >= 85 ? " alta" : ""}" href="${it.href || "#/centros"}" style="--i:${i}" data-tip="${tip(`${it.etiqueta}: ${fmt.num(it.pct, 1)} % de ocupación${it.nota ? " · " + it.nota : ""}`)}" aria-label="${esc(it.etiqueta)} ${fmt.num(it.pct, 0)} %"></a>`).join("");
  const escala = [["0–10", 1], ["10–30", 2], ["30–50", 3], ["50–70", 4], ["70–90", 5], ["90+", 6]].map(([t, r]) => `<span><i class="gr-celda r${r}"></i>${t} %</span>`).join("");
  return `<div class="gr-mosaico">${celdas}</div><div class="gr-escala" aria-hidden="true">${escala}<span><i class="gr-celda alta r1"></i>Casi lleno (85 % o más)</span></div>${tabla(titulo, items.map((i) => [i.etiqueta, `${fmt.num(i.pct, 1)} %`]))}`;
}

/** Medidor de porcentaje (0 a 100) con el valor al centro. */
export function medidor(pct, { texto, titulo = "Medidor" } = {}) {
  const R = 44, C = 2 * Math.PI * R, p = Math.max(0, Math.min(100, Number(pct) || 0));
  return `<div class="gr-medidor"><svg viewBox="0 0 120 120" role="img" aria-label="${esc(titulo)}: ${fmt.num(p, 1)} %"><circle class="gr-riel" cx="60" cy="60" r="${R}"/>
    <circle class="gr-arco gr-prog" cx="60" cy="60" r="${R}" style="--len:${((p / 100) * C).toFixed(2)};--c:${C.toFixed(2)};--off:0;--k:0;stroke:var(--gr-1)" data-tip="${tip(`${titulo}: ${fmt.num(p, 1)} %`)}" role="img" aria-label="${tip(`${titulo}: ${fmt.num(p, 1)} %`)}" tabindex="0"/>
    <text x="60" y="64" class="gr-c-valor"><tspan data-contar="${p}" data-dec="${p % 1 ? 1 : 0}">${fmt.num(p, 1)}</tspan><tspan class="gr-pct">%</tspan></text></svg><p>${esc(texto || "")}</p></div>`;
}

// ---- Animación al verse y conteo de números --------------------------------------------------------------------------------
export function correrConteo(el, retraso = 0, vivo = () => true) {
  const dur = 1400, t0 = performance.now() + retraso, dec = Number(el.dataset.dec), fin = Number(el.dataset.contar);
  const paso = (t) => {
    const k = Math.max(0, Math.min(1, (t - t0) / dur)), e = 1 - (1 - k) ** 4;
    el.textContent = fmt.num(fin * e, dec);
    if (k < 1 && vivo()) requestAnimationFrame(paso); else el.textContent = fmt.num(fin, dec);
  };
  requestAnimationFrame(paso);
}

/** Cada .cifra, .ph y .gr entra al verse en pantalla: se marca .vista (arranca su animación CSS) y sus números suben desde 0. */
export function revelar(raiz, selector = ".cifra, .ph, .gr") {
  const finales = () => raiz.querySelectorAll("[data-contar]").forEach((el) => { el.textContent = fmt.num(Number(el.dataset.contar), Number(el.dataset.dec)); });
  if (matchMedia("(prefers-reduced-motion: reduce)").matches || !("IntersectionObserver" in window)) {
    finales(); raiz.querySelectorAll(selector).forEach((c) => c.classList.add("vista")); return null;
  }
  const io = new IntersectionObserver((entradas) => entradas.forEach((en) => {
    if (!en.isIntersecting) return;
    io.unobserve(en.target); animar(en.target);
  }), { threshold: 0.25 });
  const animar = (el) => {
    el.classList.add("vista");
    el.querySelectorAll("[data-contar]").forEach((n) => correrConteo(n, Number(el.style.getPropertyValue("--i") || 0) * 120, () => raiz.isConnected));
  };
  raiz.querySelectorAll(selector).forEach((el) => io.observe(el));
  return { repetir(el) { el.classList.remove("vista"); void el.offsetWidth; animar(el); } };
}

// ---- Tooltip único: sigue al puntero y también aparece al enfocar con el teclado ---------------------------------------------------
let globo;
export function activarTooltips() {
  if (globo) return;
  globo = document.createElement("div"); globo.className = "gr-tip"; globo.setAttribute("aria-hidden", "true"); document.body.append(globo);
  // El globo es solo visual: cada elemento de la gráfica lleva su propio aria-label con el mismo texto.
  const poner = (el, x, y) => {
    globo.textContent = el.dataset.tip; globo.classList.add("on");
    const w = globo.offsetWidth, h = globo.offsetHeight;
    globo.style.transform = `translate3d(${Math.max(8, Math.min(innerWidth - w - 8, x - w / 2))}px, ${y - h - 14 < 8 ? y + 18 : y - h - 14}px, 0)`;
  };
  document.addEventListener("pointermove", (e) => { const el = e.target.closest?.("[data-tip]"); if (el) poner(el, e.clientX, e.clientY); else globo.classList.remove("on"); });
  document.addEventListener("focusin", (e) => { const el = e.target.closest?.("[data-tip]"); if (el) { const r = el.getBoundingClientRect(); poner(el, r.left + r.width / 2, r.top); } });
  document.addEventListener("focusout", () => globo.classList.remove("on"));
  document.addEventListener("scroll", () => globo.classList.remove("on"), { passive: true });
  // El anillo resalta el trozo que se señala en la leyenda y al revés.
  const resaltar = (e, on) => {
    const it = e.target.closest?.(".gr-leyenda li, .gr-arco[data-i]"); if (!it) return;
    const caja = it.closest(".gr-anillo"); if (!caja) return;
    caja.classList.toggle("sel", on); caja.querySelectorAll("[data-i]").forEach((n) => n.classList.toggle("on", on && n.dataset.i === it.dataset.i));
  };
  document.addEventListener("pointerover", (e) => resaltar(e, true)); document.addEventListener("pointerout", (e) => resaltar(e, false));
}
