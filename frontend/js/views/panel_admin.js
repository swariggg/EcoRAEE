// Dashboards del administrador: varios tableros (operación, centros, destinos y materiales, usuarios y seguridad, actividad)
// en pestañas. Cada gráfica se anima al abrirse la pestaña y todas las barras y celdas llevan a la pantalla de detalle.
import { api } from "../api.js?v=20261214a";
import { esc, fmt } from "../ui.js?v=20261214a";
import { anillo, barrasH, columnas, medidor, mosaico, revelar } from "../graficas.js?v=20261214a";

const TABS = [["op", "Operación"], ["ce", "Centros"], ["de", "Destinos y materiales"], ["us", "Usuarios y seguridad"], ["ac", "Actividad"]];
const NOMBRE_ESTADO = { Disposicion: "Disposición", Pendiente_Evidencia: "Pendiente de evidencia" };
const nombreEstado = (e) => NOMBRE_ESTADO[e] || e;

const tarjeta = (titulo, cuerpo, { sub = "", ancho = "", i = 0 } = {}) =>
  `<article class="gr ${ancho}" style="--i:${i}"><header><h3>${esc(titulo)}</h3>${sub ? `<p>${esc(sub)}</p>` : ""}</header>${cuerpo}</article>`;
const contador = (valor, texto, href, i) => `<a class="gr gr-mini" href="${href}" style="--i:${i}"><b data-contar="${valor}" data-dec="0">${fmt.num(valor)}</b><span>${esc(texto)}</span></a>`;

export async function cargarAdmin() {
  const [tablero, alertas, auditoria, usuarios] = await Promise.all([
    api.get("/api/indicadores/tablero"), api.get("/api/alertas"), api.get("/api/auditoria"), api.get("/api/usuarios")]);
  return { tablero, alertas, auditoria, usuarios };
}

function operacion(p, d) {
  const estados = p.por_estado.map((e) => ({ etiqueta: nombreEstado(e.estado_actual), valor: e.n, nota: fmt.kg(e.kg), href: `#/dispositivos?estado=${encodeURIComponent(e.estado_actual)}` }));
  const cuellos = p.cuellos_botella.map((c) => ({ etiqueta: `${c.nombre_origen} → ${c.nombre_destino}`, valor: Math.round((c.flujo_kg / (c.capacidad_kg || 1)) * 100), nota: `${fmt.num(c.flujo_kg, 1)} de ${fmt.num(c.capacidad_kg, 1)} kg`, href: "#/red" }));
  return `<div class="dash-rejilla">
    ${contador(p.solicitudes_pendientes, "solicitudes por recibir", "#/solicitudes?estado=Pendiente", 0)}${contador(p.transferencias_abiertas, "transferencias abiertas", "#/transferencias", 1)}
    ${contador(p.movimientos_abiertos, "movimientos en curso", "#/movimientos", 2)}${contador(p.alertas_abiertas, "alertas abiertas", "#/alertas", 3)}
    ${tarjeta("Equipos por estado", barrasH(estados, { titulo: "Equipos por estado", unidad: ["equipo", "equipos"] }), { sub: "Toque una barra para ver los equipos", ancho: "ancho2", i: 4 })}
    ${tarjeta("Clasificación al evaluar", anillo(p.por_clasificacion.map((c) => ({ etiqueta: c.nombre_clasificacion, valor: c.n })), { centro: { valor: p.por_clasificacion.reduce((a, c) => a + c.n, 0), texto: "evaluados" }, titulo: "Clasificación" }), { i: 5 })}
    ${tarjeta("Trazabilidad completa", medidor(d.tablero.trazabilidad_pct, { texto: `${d.tablero.cerrados} de ${d.tablero.total} equipos cerrados`, titulo: "Trazabilidad" }), { i: 6 })}
    ${tarjeta("Cuellos de botella de la red", cuellos.length ? barrasH(cuellos, { titulo: "Uso de la capacidad", unidad: "%" }) : '<p class="muted">Sin tramos saturados.</p>', { sub: "Porcentaje de la capacidad que usa el flujo máximo", ancho: "ancho4", i: 7 })}
  </div>`;
}

function centros(p, d) {
  const lista = p.centros;
  const top = [...lista].sort((a, b) => b.ocupacion_pct - a.ocupacion_pct).slice(0, 8).map((c) => ({ etiqueta: c.nombre_centro, valor: c.ocupacion_pct, dec: 1, nota: `${c.ocupacion_actual_unidades} de ${c.capacidad_unidades} lugares`, href: "#/centros" }));
  const abiertas = d.alertas.filter((a) => a.estado_alerta === "Abierta").slice(0, 6);
  const lleno = lista.filter((c) => c.ocupacion_pct >= 85).length;
  return `<div class="dash-rejilla">
    ${tarjeta(`Ocupación de los ${lista.length} centros`, mosaico(lista.map((c) => ({ etiqueta: c.nombre_centro, pct: c.ocupacion_pct, nota: `${c.ocupacion_actual_unidades} de ${c.capacidad_unidades} lugares` })), { titulo: "Ocupación por centro" }), { sub: "Cada cuadro es un centro; toque uno para abrir Centros", ancho: "ancho3", i: 0 })}
    ${tarjeta("Capacidad usada en total", medidor(p.capacidad_usada_pct, { texto: `${p.en_inventario} equipos dentro de un centro · ${lleno} centro${lleno === 1 ? "" : "s"} casi lleno${lleno === 1 ? "" : "s"}`, titulo: "Capacidad usada" }), { i: 1 })}
    ${tarjeta("Los más ocupados", barrasH(top, { titulo: "Centros más ocupados", unidad: "%" }), { ancho: "ancho2", i: 2 })}
    ${tarjeta("Alertas abiertas", abiertas.length ? `<ul class="gr-lista">${abiertas.map((a) => `<li><a href="#/alertas"><b>${esc(a.nombre_centro)}</b><span>${esc(a.mensaje)}</span><small>${fmt.fecha(a.fecha)}</small></a></li>`).join("")}</ul>` : '<p class="muted">No hay alertas abiertas.</p>', { ancho: "ancho2", i: 3 })}
  </div>`;
}

function destinos(p, d) {
  const t = d.tablero;
  const meses = t.por_periodo.map((m) => ({ etiqueta: m.periodo, valor: m.kg_gestionados, dec: 1 }));
  return `<div class="dash-rejilla">
    ${tarjeta("Destino final de los equipos", anillo(t.por_destino.map((x) => ({ etiqueta: x.nombre_tipo, valor: x.n })), { centro: { valor: t.con_destino, texto: "con destino" }, titulo: "Destino final", unidad: ["equipo", "equipos"] }), { sub: `${t.con_destino} de ${t.total} equipos tienen destino asignado`, ancho: "ancho2", i: 0 })}
    ${tarjeta("Flujo máximo de la red", medidor(Math.min(100, (t.red?.flujo_maximo_kg / (t.kg || 1)) * 100), { texto: `${fmt.num(t.red?.flujo_maximo_kg || 0, 1)} kg pueden salir de ${fmt.num(t.kg, 1)} kg registrados`, titulo: "Flujo máximo frente al peso registrado" }), { i: 1 })}
    ${tarjeta("Por categoría de equipo", barrasH(t.por_categoria.map((c) => ({ etiqueta: c.nombre, valor: c.n, nota: fmt.kg(c.kg), href: "#/dispositivos" })), { titulo: "Equipos por categoría", unidad: ["equipo", "equipos"] }), { ancho: "ancho4", i: 2 })}
    ${tarjeta("Kilogramos gestionados por mes", meses.length ? columnas(meses, { titulo: "Kilogramos gestionados", unidad: "kg" }) : '<p class="muted">Aún no hay meses con equipos gestionados.</p>', { sub: "Equipos que ya terminaron su ciclo", i: 3 })}
  </div>`;
}

function usuarios(p, d) {
  const u = d.usuarios, cuenta = (clave, etiqueta) => { const m = new Map(); u.forEach((x) => m.set(x[clave], (m.get(x[clave]) || 0) + 1)); return [...m].map(([k, n]) => ({ etiqueta: etiqueta(k), valor: n })).sort((a, b) => b.valor - a.valor); };
  const porRol = cuenta("nombre_rol", (k) => k), porOrg = cuenta("organizacion", (k) => k).slice(0, 7);
  const activos = u.filter((x) => x.activo).length;
  return `<div class="dash-rejilla">
    ${tarjeta("Usuarios por rol", barrasH(porRol.map((r) => ({ ...r, href: "#/usuarios" })), { titulo: "Usuarios por rol", unidad: ["usuario", "usuarios"] }), { ancho: "ancho2", i: 0 })}
    ${tarjeta("Cuentas activas", anillo([{ etiqueta: "Activas", valor: activos }, { etiqueta: "Inactivas", valor: u.length - activos }], { centro: { valor: u.length, texto: "usuarios" }, titulo: "Cuentas activas e inactivas" }), { ancho: "ancho2", i: 1 })}
    ${tarjeta("Usuarios por organización", barrasH(porOrg.map((r) => ({ ...r, href: "#/usuarios" })), { titulo: "Usuarios por organización", unidad: ["usuario", "usuarios"] }), { ancho: "ancho4", i: 2 })}
  </div>`;
}

function actividad(p, d) {
  const a = d.auditoria;
  const cuenta = (f) => { const m = new Map(); a.forEach((x) => m.set(f(x), (m.get(f(x)) || 0) + 1)); return m; };
  const dias = [...cuenta((x) => (x.fecha || "").slice(0, 10))].filter(([k]) => k).sort((x, y) => x[0].localeCompare(y[0])).slice(-14)
    .map(([k, n]) => ({ etiqueta: new Date(k + "T12:00:00").toLocaleDateString("es-EC", { day: "2-digit", month: "short" }), valor: n }));
  const tablas = [...cuenta((x) => x.tabla_afectada)].map(([k, n]) => ({ etiqueta: k, valor: n, href: "#/auditoria" })).sort((x, y) => y.valor - x.valor).slice(0, 8);
  const ops = [...cuenta((x) => x.operacion)].map(([k, n]) => ({ etiqueta: k, valor: n })).sort((x, y) => y.valor - x.valor);
  return `<div class="dash-rejilla">
    ${tarjeta("Cambios por día", columnas(dias, { titulo: "Cambios por día", unidad: "cambios" }), { sub: `Últimos ${a.length} registros de auditoría`, ancho: "ancho2", i: 0 })}
    ${tarjeta("Tipo de operación", anillo(ops, { centro: { valor: a.length, texto: "registros" }, titulo: "Tipo de operación" }), { ancho: "ancho2", i: 1 })}
    ${tarjeta("Tablas que más cambian", barrasH(tablas, { titulo: "Cambios por tabla", unidad: ["cambio", "cambios"] }), { ancho: "ancho2", i: 2 })}
    ${tarjeta("Último movimiento", `<ul class="gr-lista">${a.slice(0, 5).map((x) => `<li><a href="#/auditoria"><b>${esc(x.tabla_afectada)} · ${esc(x.operacion)}</b><span>${esc(x.detalle)}</span><small>${esc(x.usuario || "")} · ${fmt.fechaHora(x.fecha)}</small></a></li>`).join("")}</ul>`, { ancho: "ancho2", i: 3 })}
  </div>`;
}

const VISTAS = { op: operacion, ce: centros, de: destinos, us: usuarios, ac: actividad };

export function dashboardsHtml(p, datos) {
  const inicial = sessionStorage.getItem("ecoraee.dash") || "op";
  const activa = TABS.some(([k]) => k === inicial) ? inicial : "op";
  const d = datos;
  return `<section class="dash" aria-labelledby="t-dash">
    <div class="seccion-t"><h2 id="t-dash">Tableros</h2></div>
    <div class="dash-tabs" role="tablist" aria-label="Tableros del administrador">${TABS.map(([k, t]) => `<button type="button" role="tab" id="tab-${k}" aria-controls="dp-${k}" aria-selected="${k === activa}" tabindex="${k === activa ? 0 : -1}">${t}</button>`).join("")}<span class="dash-marca" aria-hidden="true"></span></div>
    ${TABS.map(([k]) => `<div class="dash-panel" role="tabpanel" id="dp-${k}" aria-labelledby="tab-${k}"${k === activa ? "" : " hidden"}>${VISTAS[k](p, d)}</div>`).join("")}
  </section>`;
}

export function activarDashboards(raiz) {
  const sec = raiz.querySelector(".dash"); if (!sec) return;
  const tabs = [...sec.querySelectorAll('[role="tab"]')], paneles = [...sec.querySelectorAll('[role="tabpanel"]')], marca = sec.querySelector(".dash-marca");
  const rev = revelar(sec, ".gr");
  const colocar = () => { const t = tabs.find((x) => x.getAttribute("aria-selected") === "true"); if (t) { marca.style.width = `${t.offsetWidth}px`; marca.style.transform = `translateX(${t.offsetLeft}px)`; } };
  const abrir = (t, enfocar) => {
    tabs.forEach((x) => { const on = x === t; x.setAttribute("aria-selected", on); x.tabIndex = on ? 0 : -1; });
    paneles.forEach((pn) => { pn.hidden = pn.id !== t.getAttribute("aria-controls"); });
    sessionStorage.setItem("ecoraee.dash", t.id.replace("tab-", ""));
    colocar(); if (enfocar) t.focus();
    // Al abrir un tablero sus gráficas se animan otra vez.
    const pn = sec.querySelector(`#${t.getAttribute("aria-controls")}`);
    pn.classList.remove("entra"); void pn.offsetWidth; pn.classList.add("entra");
    pn.querySelectorAll(".gr").forEach((g) => (rev ? rev.repetir(g) : g.classList.add("vista")));
  };
  tabs.forEach((t, i) => {
    t.addEventListener("click", () => abrir(t));
    t.addEventListener("keydown", (e) => {
      const paso = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (paso) { e.preventDefault(); abrir(tabs[(i + paso + tabs.length) % tabs.length], true); }
      if (e.key === "Home") { e.preventDefault(); abrir(tabs[0], true); } if (e.key === "End") { e.preventDefault(); abrir(tabs.at(-1), true); }
    });
  });
  requestAnimationFrame(colocar); addEventListener("resize", colocar);
}
