// Utilidades de interfaz: escapar texto, formatos, insignias, tablas, modales con
// formularios validados, confirmaciones y notificaciones.
import { ErrorApi } from "./api.js?v=20261215a";
import { icono, VACIO } from "./ilustraciones.js?v=20261215a";

// Icono (i) con el texto explicativo en un globo flotante (se crea en el body, así ninguna banda lo recorta).
export const ayuda = (texto, clase = "") => `<span class="info ${clase}" tabindex="0" role="button" aria-label="Información" data-info="${String(texto ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]))}">${icono("info")}</span>`;
let globo = null;
function mostrarGlobo(el) {
  const t = el.dataset.info || el.querySelector(".tip")?.textContent;
  if (!t) return;
  globo ||= Object.assign(document.createElement("div"), { className: "globo-info", role: "tooltip" });
  globo.textContent = t; document.body.append(globo); globo.style.cssText = "left:0;top:0;opacity:0";
  const r = el.getBoundingClientRect(), w = globo.offsetWidth, h = globo.offsetHeight;
  const x = Math.max(8, Math.min(r.left + r.width / 2 - w / 2, innerWidth - w - 8));
  const y = r.bottom + 8 + h > innerHeight ? r.top - h - 8 : r.bottom + 8;
  globo.style.cssText = `left:${x}px;top:${Math.max(8, y)}px;opacity:1`;
}
const ocultarGlobo = () => globo?.remove();
document.addEventListener("mouseover", (e) => { const i = e.target.closest?.(".info"); if (i) mostrarGlobo(i); });
document.addEventListener("mouseout", (e) => { if (e.target.closest?.(".info")) ocultarGlobo(); });
document.addEventListener("focusin", (e) => { const i = e.target.closest?.(".info"); if (i) mostrarGlobo(i); });
document.addEventListener("focusout", ocultarGlobo);
document.addEventListener("click", (e) => { const i = e.target.closest?.(".info"); if (i) { e.preventDefault(); e.stopPropagation(); mostrarGlobo(i); } else ocultarGlobo(); }, true);
window.addEventListener("scroll", ocultarGlobo, true);

export const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

export const fmt = {
  fecha: (v) => (v ? new Date(v).toLocaleDateString("es-EC", { day: "2-digit", month: "short", year: "numeric" }) : "—"),
  fechaHora: (v) => (v ? new Date(v).toLocaleString("es-EC", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }) : "—"),
  kg: (v) => (v === null || v === undefined ? "—" : `${Number(v).toLocaleString("es-EC", { maximumFractionDigits: 2 })} kg`),
  num: (v, d = 0) => Number(v ?? 0).toLocaleString("es-EC", { maximumFractionDigits: d }),
};

// Estado -> tono de la insignia (el texto siempre acompaña al color)
const TONO = {
  Registrado: "gris", Recolectado: "azul", Evaluado: "oliva", Reacondicionamiento: "crema", Asignado: "verde",
  Reciclaje: "crema", Valorizado: "verde", Disposicion: "gris", Cerrado: "oscuro",
  Pendiente: "crema", Recibida: "verde", Cancelada: "rojo", Abierto: "crema", Cerrado_mov: "verde",
  Pendiente_Evidencia: "crema", Abierta: "rojo", Atendida: "verde", Interno: "gris", Restringido: "rojo",
  Reutilizable: "verde", Reparable: "oliva", Reciclable: "azul", "No recuperable": "gris",
};
const TEXTO = { Disposicion: "Disposición", Pendiente_Evidencia: "Pendiente de evidencia", Disposicion_controlada: "Disposición controlada" };
export function estado(valor, tono) {
  if (!valor) return '<span class="muted">—</span>';
  return `<span class="est ${tono || TONO[valor] || "gris"}">${esc(TEXTO[valor] || valor)}</span>`;
}

export function cargando(texto = "Cargando…") {
  return `<div class="cargando"><div class="spinner"></div>${esc(texto)}</div>`;
}
// Esqueleto mientras carga una pantalla: repite la forma de lo que va a aparecer (banda azul + contenido),
// así no salta de "tres cuadros" a otra cosa. tipo: tabla | tarjetas | lista | ficha | tablero | red | inicio.
const ESQ = (c) => `<div class="esq ${c}"></div>`;
const esqFilas = (n, c) => Array.from({ length: n }, () => ESQ(c)).join("");
const ESQ_BANDA = `<div class="esq-banda"><div class="esq titulo"></div><div class="esq linea"></div></div>`;
const ESQ_PILDORAS = (n) => `<div class="esq-fila">${esqFilas(n, "pildora")}</div>`;
const ESQ_CUERPO = {
  tabla: () => `${ESQ_PILDORAS(4)}<div class="esq-tabla">${esqFilas(7, "fila")}</div>`,
  tarjetas: () => `${ESQ_PILDORAS(5)}<div class="esq-rejilla">${esqFilas(10, "tarjeta")}</div>`,
  lista: () => `<div class="esq-lista">${esqFilas(6, "fila-grande")}</div>`,
  ficha: () => `${ESQ_PILDORAS(6)}<div class="esq-ficha">${ESQ("foto")}<div class="esq-col">${esqFilas(6, "linea")}</div><div class="esq-col">${esqFilas(5, "fila")}</div></div>`,
  tablero: () => `<div class="esq-kpis">${esqFilas(4, "kpi")}</div>${ESQ("barra")}<div class="esq-kpis">${esqFilas(4, "kpi")}</div>`,
  red: () => `${ESQ_PILDORAS(5)}${ESQ("lienzo")}`,
};
export function esqueleto(tipo = "tabla") {
  if (tipo === "inicio") return `<div class="esqueleto" role="status" aria-label="Cargando"><div class="esq-portada"><div class="esq titulo"></div><div class="esq linea"></div><div class="esq pildora"></div></div><div class="esq-kpis">${esqFilas(4, "kpi")}</div></div>`;
  return `<div class="esqueleto" role="status" aria-label="Cargando">${ESQ_BANDA}${(ESQ_CUERPO[tipo] || ESQ_CUERPO.tabla)()}</div>`;
}
export function vacio(texto = "No hay registros todavía.") {
  return `<div class="vacio">${VACIO}<div>${esc(texto)}</div></div>`;
}

/**
 * Tabla: columnas = [{ t: "Título", v: (fila) => html, clase }]
 * opciones: { alClic(fila), acciones(fila) => html }
 */
export function tabla(filas, columnas, { alClic, acciones, vacioTexto } = {}) {
  if (!filas.length) return `<div class="tabla-caja">${vacio(vacioTexto)}</div>`;
  const cab = columnas.map((c) => `<th>${esc(c.t)}</th>`).join("") + (acciones ? "<th></th>" : "");
  const cuerpo = filas.map((f, i) => `<tr data-i="${i}" class="${alClic ? "clic" : ""}">${columnas
    .map((c) => `<td class="${c.clase || ""}">${c.v(f)}</td>`).join("")}${acciones ? `<td class="acc">${acciones(f)}</td>` : ""}</tr>`).join("");
  return `<div class="tabla-caja"><table class="tabla"><thead><tr>${cab}</tr></thead><tbody>${cuerpo}</tbody></table></div>`;
}
export function enlazarTabla(contenedor, filas, alClic) {
  contenedor.querySelectorAll("tbody tr").forEach((tr) => {
    tr.addEventListener("click", (e) => {
      if (e.target.closest("button, a")) return;
      alClic?.(filas[Number(tr.dataset.i)]);
    });
  });
}

// ------------------------------------------------------------------ notificaciones
export function toast(mensaje, tipo = "ok") {
  let caja = document.querySelector(".toasts");
  if (!caja) { caja = document.createElement("div"); caja.className = "toasts"; caja.setAttribute("role", "status"); document.body.append(caja); }
  const t = document.createElement("div");
  t.className = `toast ${tipo}`;
  t.innerHTML = `${icono(tipo === "error" ? "alerta" : "check")}<span>${esc(mensaje)}</span>`;
  caja.append(t);
  setTimeout(() => t.remove(), tipo === "error" ? 7000 : 3500);
}
export function mostrarError(e) {
  toast(e instanceof ErrorApi ? e.message : "Ocurrió un error inesperado.", "error");
  if (!(e instanceof ErrorApi)) console.error(e);
}

// ------------------------------------------------------------------ modal
export function modal({ titulo, subtitulo = "", cuerpo = "", ancho = false, pie = "" }) {
  const fondo = document.createElement("div");
  fondo.className = "modal-fondo";
  fondo.innerHTML = `<div class="modal ${ancho ? "ancho" : ""}" role="dialog" aria-modal="true" aria-labelledby="modal-t">
    <header><div><h3 id="modal-t">${esc(titulo)}${subtitulo && !/\d/.test(subtitulo) ? ayuda(subtitulo) : ""}</h3>${subtitulo && /\d/.test(subtitulo) ? `<p>${esc(subtitulo)}</p>` : ""}</div>
      <button class="btn-icono" data-cerrar aria-label="Cerrar">${icono("cerrar")}</button></header>
    <div class="cuerpo">${cuerpo}</div>${pie ? `<footer>${pie}</footer>` : ""}</div>`;
  // Al cambiar de pantalla (Volver, menú o atrás del navegador) el cuadro se cierra solo.
  const cerrar = () => { fondo.remove(); document.removeEventListener("keydown", tecla); removeEventListener("hashchange", cerrar); };
  const tecla = (e) => { if (e.key === "Escape") cerrar(); };
  fondo.addEventListener("mousedown", (e) => { if (e.target === fondo) cerrar(); });
  fondo.querySelector("[data-cerrar]").addEventListener("click", cerrar);
  document.addEventListener("keydown", tecla);
  addEventListener("hashchange", cerrar);
  document.body.append(fondo);
  return { raiz: fondo, cerrar };
}

export function confirmar(titulo, texto, { boton = "Confirmar", peligro = false } = {}) {
  return new Promise((ok) => {
    const m = modal({ titulo, cuerpo: `<p style="margin:0;color:var(--ink-2)">${esc(texto)}</p>`,
      pie: `<button class="btn secundario" data-no>Cancelar</button><button class="btn ${peligro ? "peligro" : ""}" data-si>${esc(boton)}</button>` });
    m.raiz.querySelector("[data-no]").onclick = () => { m.cerrar(); ok(false); };
    m.raiz.querySelector("[data-si]").onclick = () => { m.cerrar(); ok(true); };
  });
}

// ------------------------------------------------------------------ formularios
/**
 * campos: [{ n: "nombre", l: "Etiqueta", tipo: "text|number|select|textarea|datetime-local|file|checkbox|password|email",
 *            req, min, max, step, maxlength, minlength, patron, msgPatron, opciones: [{v, t}], ayuda, sugerencias, completo, valor }]
 * enviar(valores) => Promise. Si lanza ErrorApi con campos (422), se marcan en el formulario.
 */
export function formulario({ titulo, subtitulo, campos, valores = {}, boton = "Guardar", enviar, ancho = false, extra = "" }) {
  const html = `<form class="form" novalidate>${campos.map((c) => campoHtml(c, valores[c.n] ?? c.valor)).join("")}${extra}
    <div class="aviso error completo" data-error hidden style="grid-column:1/-1"></div></form>`;
  const m = modal({ titulo, subtitulo, cuerpo: html, ancho,
    pie: `<button type="button" class="btn secundario" data-cancelar>Cancelar</button><button type="button" class="btn" data-enviar>${icono("check")}${esc(boton)}</button>` });
  const form = m.raiz.querySelector("form");
  const botonEnviar = m.raiz.querySelector("[data-enviar]");
  m.raiz.querySelector("[data-cancelar]").onclick = m.cerrar;
  form.addEventListener("submit", (e) => { e.preventDefault(); botonEnviar.click(); });
  form.querySelectorAll("input, select, textarea").forEach((el) => el.addEventListener("input", () => limpiarError(el)));
  // La primera letra siempre en mayúscula, aunque la persona escriba en minúsculas.
  form.querySelectorAll("[data-mayuscula]").forEach((el) => el.addEventListener("input", () => {
    const v = el.value, i = el.selectionStart;
    if (v && v[0] !== v[0].toUpperCase()) { el.value = v[0].toUpperCase() + v.slice(1); el.setSelectionRange(i, i); }
  }));
  form.querySelectorAll('input[type="file"]').forEach(vistaPreviaArchivo);
  setTimeout(() => form.querySelector("input, select, textarea")?.focus(), 30);

  botonEnviar.onclick = async () => {
    const aviso = form.querySelector("[data-error]");
    aviso.hidden = true;
    if (!validar(form)) return;
    const datos = leer(form, campos);
    botonEnviar.disabled = true;
    try {
      await enviar(datos, form);
      m.cerrar();
    } catch (e) {
      if (e instanceof ErrorApi && e.campos?.length) {
        e.campos.forEach((c) => marcar(form.querySelector(`[name="${c.campo.split(".").pop()}"]`), c.mensaje));
      }
      aviso.textContent = e instanceof ErrorApi ? e.message : "Ocurrió un error inesperado.";
      aviso.hidden = false;
      if (!(e instanceof ErrorApi)) console.error(e);
    } finally {
      botonEnviar.disabled = false;
    }
  };
  return m;
}

/** Muestra el nombre y una vista previa del archivo elegido: miniatura si es imagen, visor si es PDF. */
function vistaPreviaArchivo(input) {
  const campo = input.closest(".campo");
  const nombre = campo.querySelector(".nombre-archivo"), caja = campo.querySelector(".vista-previa");
  let url = null;
  input.addEventListener("change", () => {
    if (url) { URL.revokeObjectURL(url); url = null; }
    const f = input.files[0];
    caja.hidden = !f;
    caja.replaceChildren();
    nombre.textContent = f ? `${f.name} · ${f.size < 1048576 ? Math.max(1, Math.round(f.size / 1024)) + " KB" : (f.size / 1048576).toFixed(1) + " MB"}` : "Ningún archivo seleccionado";
    if (!f) return;
    url = URL.createObjectURL(f);
    if (f.type.startsWith("image/")) {
      const img = new Image(); img.src = url; img.alt = `Vista previa de ${f.name}`; caja.append(img);
    } else if (f.type === "application/pdf") {
      const pdf = document.createElement("embed"); pdf.src = url; pdf.type = "application/pdf"; caja.append(pdf);
    } else {
      caja.textContent = "No hay vista previa para este tipo de archivo.";
    }
  });
}

function campoHtml(c, valor) {
  const req = c.req ? "required" : "";
  const attrs = [
    c.min !== undefined ? `min="${c.min}"` : "", c.max !== undefined ? `max="${c.max}"` : "",
    c.step ? `step="${c.step}"` : "", c.maxlength ? `maxlength="${c.maxlength}"` : "",
    c.minlength ? `minlength="${c.minlength}"` : "", c.patron ? `pattern="${c.patron}"` : "",
    c.placeholder ? `placeholder="${esc(c.placeholder)}"` : "", c.accept ? `accept="${c.accept}"` : "",
    c.msgPatron ? `data-msg-patron="${esc(c.msgPatron)}"` : "",
  ].join(" ");
  const id = `f-${c.n}`;
  const info = c.info ? `<span class="info" tabindex="0" role="img" aria-label="Información">${icono("info")}<span class="tip" role="tooltip">${esc(c.info)}</span></span>` : "";
  const etiqueta = `<label for="${id}">${esc(c.l)}${c.req ? '<span class="req">*</span>' : ""}${info}</label>`;
  let control;
  if (c.tipo === "select") {
    control = `<select id="${id}" name="${c.n}" ${req}><option value="">${c.req ? "Seleccione…" : "(ninguno)"}</option>${(c.opciones || [])
      .map((o) => `<option value="${esc(o.v)}" ${String(o.v) === String(valor ?? "") ? "selected" : ""}>${esc(o.t)}</option>`).join("")}</select>`;
  } else if (c.tipo === "textarea") {
    control = `<textarea id="${id}" name="${c.n}" ${req} ${attrs}>${esc(valor ?? "")}</textarea>`;
  } else if (c.tipo === "checkbox") {
    return `<div class="campo check ${c.completo ? "completo" : ""}"><input type="checkbox" id="${id}" name="${c.n}" ${valor ?? true ? "checked" : ""}>${etiqueta}</div>`;
  } else if (c.tipo === "file") {
    // El selector nativo queda oculto: un botón propio, el nombre del archivo y su vista previa (imagen o PDF).
    control = `<div class="subida"><input id="${id}" name="${c.n}" type="file" class="sr-only" ${req} ${attrs}>
      <label for="${id}" class="btn suave chico">${icono("mas")}Elegir archivo</label><span class="nombre-archivo">Ningún archivo seleccionado</span></div>
      <div class="vista-previa" hidden></div>`;
  } else {
    // sugerencias: lista de valores frecuentes (datalist); se puede escribir otro.
    const lista = c.sugerencias?.length ? `<datalist id="${id}-sug">${c.sugerencias.map((t) => `<option value="${esc(t)}"></option>`).join("")}</datalist>` : "";
    control = `<input id="${id}" name="${c.n}" type="${c.tipo || "text"}" ${req} ${attrs} ${lista ? `list="${id}-sug"` : ""} ${c.mayuscula ? "data-mayuscula" : ""} value="${esc(valor ?? "")}">${lista}`;
  }
  return `<div class="campo ${c.completo ? "completo" : ""}">${etiqueta}${control}${c.ayuda ? `<span class="ayuda">${esc(c.ayuda)}</span>` : ""}<span class="msg" aria-live="polite"></span></div>`;
}

function mensajeValidez(el) {
  const v = el.validity;
  if (v.valueMissing) return "Este campo es obligatorio.";
  if (v.typeMismatch) return el.type === "email" ? "Escriba un correo válido." : "Formato no válido.";
  if (v.patternMismatch) return el.dataset.msgPatron || "Formato no válido.";
  if (v.tooShort) return `Escriba al menos ${el.minLength} caracteres.`;
  if (v.tooLong) return `Máximo ${el.maxLength} caracteres.`;
  if (v.rangeUnderflow) return `El valor mínimo es ${el.min}.`;
  if (v.rangeOverflow) return `El valor máximo es ${el.max}.`;
  if (v.stepMismatch) return "Use como máximo 2 decimales.";
  if (v.badInput) return "Escriba un número válido.";
  return "";
}
function marcar(el, msg) {
  if (!el) return;
  const campo = el.closest(".campo");
  campo?.classList.add("error");
  const m = campo?.querySelector(".msg");
  if (m) m.textContent = msg;
  el.setAttribute("aria-invalid", "true");
}
function limpiarError(el) {
  const campo = el.closest(".campo");
  campo?.classList.remove("error");
  const m = campo?.querySelector(".msg");
  if (m) m.textContent = "";
  el.removeAttribute("aria-invalid");
}
export function validar(form) {
  let ok = true, primero = null;
  const els = form.querySelectorAll("input, select, textarea");
  els.forEach(limpiarError); // primero se limpia todo: un campo con dos controles (peso + unidad) no debe borrar el error del otro
  els.forEach((el) => {
    if (el.type !== "checkbox" && typeof el.value === "string" && el.value && el.value.trim() === "" && el.required) el.value = "";
    if (!el.checkValidity()) { ok = false; marcar(el, mensajeValidez(el)); primero ??= el; }
  });
  primero?.focus();
  return ok;
}
function leer(form, campos) {
  const datos = {};
  for (const c of campos) {
    const el = form.querySelector(`[name="${c.n}"]`);
    if (!el) continue;
    if (c.tipo === "checkbox") datos[c.n] = el.checked;
    else if (c.tipo === "file") datos[c.n] = el.files[0] || null;
    else if (c.tipo === "number") datos[c.n] = el.value === "" ? null : Number(el.value);
    else if (c.mayuscula && el.value.trim()) datos[c.n] = el.value.trim()[0].toUpperCase() + el.value.trim().slice(1);
    else datos[c.n] = el.value.trim() === "" ? null : el.value.trim();
  }
  return datos;
}

export const opciones = (lista, v, t) => lista.map((x) => ({ v: x[v], t: typeof t === "function" ? t(x) : x[t] }));
