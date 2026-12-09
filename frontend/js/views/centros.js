import { api, catalogo } from "../api.js?v=20261208a";
import { esc, estado, fmt, opciones, tabla } from "../ui.js?v=20261208a";
import { icono } from "../ilustraciones.js?v=20261208a";
import { crud } from "./crud.js?v=20261208a";

export async function render(v, ctx) {
  if (ctx.id) {
    const c = await api.get(`/api/centros/${encodeURIComponent(ctx.id)}`);
    v.innerHTML = `<div class="migas"><a href="#/centros">Centros</a> / ${esc(c.id_centro)}</div>
      <div class="cabecera"><div><h1>${esc(c.nombre_centro)}</h1><p>${esc(c.nombre_tipo)} · ${c.ocupacion_actual_unidades} de ${c.capacidad_unidades} unidades (${fmt.num(c.ocupacion_pct, 1)} %) · ${fmt.kg(c.kg_en_centro)}</p></div></div>
      <div class="tarjeta"><div class="tarjeta-cab"><div><h3>Inventario actual</h3><div class="sub">Vista vw_inventario</div></div></div>
      ${tabla(c.inventario, [{ t: "Equipo", v: (d) => `<a href="#/dispositivos/${esc(d.id_dispositivo)}">${esc(d.id_dispositivo)}</a>` },
        { t: "Categoría", v: (d) => esc(d.nombre_categoria) }, { t: "Peso", v: (d) => fmt.kg(d.peso_kg) }, { t: "Ubicación", v: (d) => esc(d.ubicacion_centro || "—") },
        { t: "Ingreso", v: (d) => fmt.fecha(d.fecha_ingreso_centro) }, { t: "Estado", v: (d) => estado(d.estado_actual) }], { vacioTexto: "El centro está vacío." })}</div>`;
    return;
  }
  return crud(v, {
    titulo: "Centros", sub: "Puntos de acopio, laboratorios y bodegas. La ocupación la actualizan los procedimientos (RN-06).",
    ruta: "/api/centros", pk: "id_centro", cache: "/api/centros", puedeEditar: ctx.rol === "ADM", nombre: (f) => f.nombre_centro,
    // Cada centro es una fila: con + se abre toda su información y el acceso a su inventario.
    desplegable: {
      icono: () => icono("centro"),
      titulo: (f) => f.nombre_centro, sub: (f) => `${f.nombre_tipo} · ${f.id_centro}`,
      meta: (f) => { const pc = Number(f.ocupacion_pct) || 0;
        return `<span class="ocu${pc >= 90 ? " alta" : pc >= 70 ? " media" : ""}"><span class="ocu-barra"><i style="width:${Math.min(100, pc)}%"></i></span>
          <span>${f.ocupacion_actual_unidades}/${f.capacidad_unidades} u · ${fmt.num(pc, 0)} %</span></span>`; },
      detalle: (f) => `<dl class="datos desp-datos">
          <div><dt>Código</dt><dd class="mono">${esc(f.id_centro)}</dd></div>
          <div><dt>Tipo</dt><dd>${esc(f.nombre_tipo)}</dd></div>
          <div><dt>Ocupación</dt><dd>${f.ocupacion_actual_unidades} de ${f.capacidad_unidades} unidades (${fmt.num(f.ocupacion_pct, 1)} %)</dd></div>
          <div><dt>Espacio libre</dt><dd>${f.libres} unidades<div class="small muted">descontando solicitudes pendientes</div></dd></div>
          <div><dt>Volumen</dt><dd>${fmt.num(f.capacidad_volumetrica_m3, 2)} m³</dd></div>
          <div><dt>Peso guardado</dt><dd>${fmt.kg(f.kg_en_centro)}</dd></div>
          <div><dt>Alerta</dt><dd>${Number(f.ocupacion_pct) >= 90 ? estado("Casi lleno", "crema") : estado("Con espacio", "verde")}</dd></div>
        </dl>`,
      enlaces: (f) => `<a class="btn chico" href="#/centros/${esc(f.id_centro)}">${icono("dispositivo")}Ver inventario</a>`,
    },
    campos: async () => [
      { n: "nombre_centro", l: "Nombre", req: true, minlength: 3, maxlength: 100, completo: true },
      { n: "id_tipo_centro", l: "Tipo", tipo: "select", req: true, opciones: opciones(await catalogo("/api/catalogos/tipos-centro"), "id_tipo_centro", "nombre_tipo") },
      { n: "capacidad_unidades", l: "Capacidad (unidades)", tipo: "number", req: true, min: 1, max: 100000, step: 1, ayuda: "No puede ser menor que la ocupación actual." },
      { n: "capacidad_volumetrica_m3", l: "Capacidad (m³)", tipo: "number", req: true, min: 0.01, max: 100000, step: 0.01 },
    ],
  });
}
