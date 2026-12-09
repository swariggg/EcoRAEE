// Filas desplegables nativas (<details>/<summary>) con apertura animada, para listas como centros, destinos y usuarios.
// Sin JavaScript siguen funcionando como <details> normales.
// Cada fila guarda intent, from, to, value y su avance; un solo requestAnimationFrame mientras hay movimiento.
import { esc } from "./ui.js?v=20261207c";

/**
 * filas: datos; conf: { icono(f), titulo(f), sub(f), meta(f) (HTML sin controles), detalle(f) (HTML), acciones(f) (HTML con botones) }
 */
export function listaDesplegable(filas, conf, vacioHtml = "") {
  if (!filas.length) return vacioHtml;
  return `<div class="desp-lista escalon">${filas.map((f, i) => `<details class="desp-fila" data-i="${i}" style="--i:${i}">
      <summary>
        ${conf.icono ? `<span class="desp-av" aria-hidden="true">${conf.icono(f)}</span>` : ""}
        <span class="desp-t"><b>${esc(conf.titulo(f))}</b>${conf.sub ? `<span>${esc(conf.sub(f))}</span>` : ""}</span>
        ${conf.meta ? `<span class="desp-meta">${conf.meta(f)}</span>` : ""}
        <span class="desp-ic" aria-hidden="true">+</span>
      </summary>
      <div class="desp-cuerpo"><div class="desp-contenido">
        ${conf.detalle(f)}
        ${conf.acciones ? `<div class="desp-acciones">${conf.acciones(f)}</div>` : ""}
      </div></div>
    </details>`).join("")}</div>`;
}

// cubic-bezier(0.32, 0.72, 0, 1) evaluada por su coordenada x (se resuelve t para x y se devuelve y).
const X1 = 0.32, Y1 = 0.72, X2 = 0, Y2 = 1;
const bez = (t, a, b) => 3 * a * t * (1 - t) ** 2 + 3 * b * t * t * (1 - t) + t ** 3;
const dBez = (t, a, b) => 3 * a * (1 - t) ** 2 + 6 * (b - a) * t * (1 - t) + 3 * (1 - b) * t * t;
function ease(x) {
  if (x <= 0) return 0;
  if (x >= 1) return 1;
  let t = x;
  for (let i = 0; i < 8; i++) {
    const d = dBez(t, X1, X2);
    if (Math.abs(d) < 1e-6) break;
    t -= (bez(t, X1, X2) - x) / d;
  }
  if (t < 0 || t > 1 || Math.abs(bez(t, X1, X2) - x) > 1e-4) { // respaldo por bisección
    let lo = 0, hi = 1;
    for (let i = 0; i < 30; i++) { t = (lo + hi) / 2; if (bez(t, X1, X2) < x) lo = t; else hi = t; }
  }
  return bez(t, Y1, Y2);
}
const DUR = 450;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const activas = new Set(); // instancias vivas; las de vistas que ya no están en pantalla se limpian solas

export function activarDesplegables(raiz) {
  activas.forEach((inst) => { if (!inst.raiz.isConnected) inst.limpiar(); });
  const filas = [...raiz.querySelectorAll(".desp-fila")].map((d) => ({
    d, s: d.querySelector("summary"), cuerpo: d.querySelector(".desp-cuerpo"), p: d.querySelector(".desp-contenido"), ic: d.querySelector(".desp-ic"),
    intent: d.open, from: d.open ? 1 : 0, to: d.open ? 1 : 0, value: d.open ? 1 : 0, avance: 1, alto: 0,
  }));
  if (!filas.length) return () => {};
  const rm = matchMedia("(prefers-reduced-motion: reduce)");
  let raf = 0, previo = 0;

  const medir = () => filas.forEach((f) => { f.alto = f.p.offsetHeight; });
  const pintar = (f) => {
    f.cuerpo.style.height = `${f.alto * f.value}px`;
    f.cuerpo.style.opacity = String(clamp(f.value * 2, 0, 1));
  };
  const asentar = (f) => {
    f.value = f.to; f.avance = 1;
    if (f.to === 0) f.d.open = false;
    pintar(f);
    if (f.to === 1) f.cuerpo.style.height = "auto"; // altura natural mientras queda abierta
  };
  const cuadro = (ahora) => {
    const dt = Math.min(50, ahora - previo); // al volver de una pestaña oculta sigue desde donde iba
    previo = ahora;
    let mueve = false;
    filas.forEach((f) => {
      if (f.avance >= 1) return;
      f.avance = clamp(f.avance + dt / DUR, 0, 1);
      f.value = f.from + (f.to - f.from) * ease(f.avance);
      if (f.avance >= 1) asentar(f); else { pintar(f); mueve = true; }
    });
    raf = mueve ? requestAnimationFrame(cuadro) : 0;
  };
  const arrancar = () => { if (!raf) { previo = performance.now(); raf = requestAnimationFrame(cuadro); } };

  const alternar = (f, e) => {
    e.preventDefault(); // la apertura la controla la animación; Enter y Espacio siguen llegando como clic
    f.intent = !f.intent;
    f.ic.textContent = f.intent ? "−" : "+";
    f.s.setAttribute("aria-expanded", String(f.intent));
    f.from = f.value; f.to = f.intent ? 1 : 0; f.avance = 0;
    f.d.open = true; // abierto antes de medir, en ambos sentidos
    f.alto = f.p.offsetHeight;
    if (rm.matches) { asentar(f); return; }
    pintar(f);
    arrancar();
  };
  const manejadores = filas.map((f) => {
    const h = (e) => alternar(f, e);
    f.s.addEventListener("click", h);
    f.s.setAttribute("aria-expanded", String(f.intent));
    f.cuerpo.style.overflow = "hidden";
    if (!f.d.open) { f.cuerpo.style.height = "0px"; f.cuerpo.style.opacity = "0"; }
    return h;
  });

  const alCambiarTamano = () => { medir(); filas.forEach((f) => { if (f.avance < 1) pintar(f); }); };
  const alCambiarMovimiento = () => { if (rm.matches) filas.forEach((f) => { if (f.avance < 1) asentar(f); }); };
  const ro = new ResizeObserver(alCambiarTamano);
  filas.forEach((f) => ro.observe(f.p));
  rm.addEventListener("change", alCambiarMovimiento);
  document.fonts?.ready.then(() => { if (raiz.isConnected) alCambiarTamano(); });
  medir();

  const inst = { raiz, limpiar: () => {
    cancelAnimationFrame(raf); raf = 0;
    ro.disconnect();
    rm.removeEventListener("change", alCambiarMovimiento);
    filas.forEach((f, i) => f.s.removeEventListener("click", manejadores[i]));
    activas.delete(inst);
  } };
  activas.add(inst);
  return inst.limpiar;
}
