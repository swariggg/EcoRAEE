import { api } from "../api.js?v=20261208a";
import { esc, tabla } from "../ui.js?v=20261208a";
import { crud } from "./crud.js?v=20261208a";

const CONF = {
  categorias: { t: "Categorías", pk: "id_categoria", campos: [{ n: "nombre_categoria", l: "Nombre", req: true, maxlength: 50, completo: true }], nombre: "nombre_categoria" },
  marcas: { t: "Marcas", pk: "id_marca", campos: [{ n: "nombre_marca", l: "Nombre", req: true, maxlength: 50, completo: true }], nombre: "nombre_marca", conCategorias: true },
  condiciones: { t: "Condiciones", pk: "id_condicion", campos: [{ n: "nombre_condicion", l: "Nombre", req: true, maxlength: 50 }, { n: "descripcion", l: "Descripción", maxlength: 200 }], nombre: "nombre_condicion", extra: "descripcion" },
  "tipos-centro": { t: "Tipos de centro", pk: "id_tipo_centro", campos: [{ n: "nombre_tipo", l: "Nombre", req: true, maxlength: 50, completo: true }], nombre: "nombre_tipo" },
  organizaciones: { t: "Organizaciones", pk: "id_organizacion", nombre: "nombre", extra: "ubicacion",
    campos: [{ n: "nombre", l: "Nombre", req: true, maxlength: 100, completo: true }, { n: "tipo_organizacion", l: "Tipo", tipo: "select", req: true, opciones: [{ v: "Interna", t: "Interna (universidad)" }, { v: "Externa", t: "Externa" }] },
      { n: "ubicacion", l: "Ubicación", maxlength: 150 }] },
};

export async function render(v, ctx) {
  const actual = ctx.params.get("c") || "categorias";
  const c = CONF[actual] || CONF.categorias;
  const pestanas = `<div class="chips">${[...Object.entries(CONF), ["compatibilidad", { t: "Clasificación → destinos" }]].map(([k, x]) =>
    `<a class="chip ${k === actual ? "activo" : ""}" href="#/catalogos?c=${k}">${x.t}</a>`).join("")}</div>`;
  // Catálogo fijo (solo lectura): a qué tipos de destino puede ir cada clasificación (lo usa el trigger de RN-04).
  if (actual === "compatibilidad") {
    const compat = await api.get("/api/catalogos/compatibilidad");
    v.innerHTML = `<div class="cabecera"><div><h1>Catálogos</h1></div></div>${pestanas}
      ${tabla(compat, [{ t: "Clasificación", v: (f) => `<b>${esc(f.nombre_clasificacion)}</b>` }, { t: "Puede ir a", v: (f) => esc(f.nombre_tipo) }])}`;
    return;
  }
  const cats = c.conCategorias ? await api.get("/api/catalogos/categorias") : [];
  // Marcas: se marca en qué categorías se ofrece cada una (tabla categoria_marca).
  const campos = c.conCategorias ? (fila) => [...c.campos, ...cats.map((x) => ({ n: `cat:${x.id_categoria}`, l: x.nombre_categoria, tipo: "checkbox",
    valor: (fila?.categorias || []).includes(x.id_categoria) }))] : c.campos;
  const preparar = c.conCategorias ? (d) => ({ nombre_marca: d.nombre_marca, categorias: cats.filter((x) => d[`cat:${x.id_categoria}`]).map((x) => x.id_categoria) }) : undefined;
  const nombreCat = (id) => cats.find((x) => x.id_categoria === id)?.nombre_categoria || id;
  await crud(v, {
    titulo: c.t, ruta: `/api/catalogos/${actual}`, pk: c.pk, cache: `/api/catalogos/${actual}`, puedeEditar: ctx.rol === "ADM", nombre: (f) => f[c.nombre],
    encabezado: `<div class="cabecera"><div><h1>Catálogos</h1></div>
      ${ctx.rol === "ADM" ? '<div class="acciones"><button class="btn" data-nuevo>Nuevo</button></div>' : ""}</div>${pestanas}`,
    columnas: [{ t: "Código", v: (f) => `<span class="mono">${esc(f[c.pk])}</span>` }, { t: "Nombre", v: (f) => `<b>${esc(f[c.nombre])}</b>` },
      ...(c.campos.some((x) => x.n === "tipo_organizacion") ? [{ t: "Tipo", v: (f) => esc(f.tipo_organizacion) }] : []),
      ...(c.conCategorias ? [{ t: "Categorías", v: (f) => esc((f.categorias || []).map(nombreCat).join(", ") || "—") }] : []),
      ...(c.extra ? [{ t: c.extra === "descripcion" ? "Descripción" : "Ubicación", v: (f) => esc(f[c.extra] || "—") }] : [])],
    campos, preparar,
    extraArriba: "",
  });
}
