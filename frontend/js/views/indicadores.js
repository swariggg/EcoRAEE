// Indicadores del sistema (RF-INT-05, métricas mínimas del PDF 10.2).
// Solo muestra totales y porcentajes: ningún dato personal (RNF-10).
import { api } from "../api.js?v=20261210a";
import { icono } from "../ilustraciones.js?v=20261210a";
import { esc, estado, fmt, mostrarError, toast } from "../ui.js?v=20261210a";

// Orden del ciclo y nombre de cada ruta de tratamiento; el color siempre va con su texto.
const RUTAS = [
  { id: "TD-BEN", nombre: "Reutilización", nota: "entregado a un beneficiario", tono: "r1" },
  { id: "TD-REA", nombre: "Reacondicionamiento", nota: "en un taller", tono: "r2" },
  { id: "TD-GES", nombre: "Reciclaje", nota: "gestor de reciclaje", tono: "r3" },
  { id: "TD-DIS", nombre: "Disposición final", nota: "disposición controlada", tono: "r4" },
];

const pct = (v) => `${fmt.num(v, 1)} %`;
const barras = (filas, { valor, max, etiqueta, texto, tono = () => "", clase = "" }) => {
  const tope = max ?? Math.max(1, ...filas.map(valor));
  return `<div class="ind-barras ${clase}">${filas.map((f) => {
    const p = Math.max(0, Math.min(100, (100 * valor(f)) / tope));
    return `<div class="ind-fila" title="${esc(etiqueta(f))}: ${esc(texto(f))}">
      <span class="ind-nombre">${esc(etiqueta(f))}</span>
      <span class="ind-pista"><i class="${tono(f)}" style="width:${p.toFixed(1)}%"></i></span>
      <span class="ind-valor">${texto(f)}</span></div>`;
  }).join("")}</div>`;
};

export async function render(v, ctx) {
  const escenario = ctx.params.get("escenario") || "";
  const [t, escenarios] = await Promise.all([
    api.get(`/api/indicadores/tablero${escenario ? `?escenario=${encodeURIComponent(escenario)}` : ""}`),
    api.get("/api/red/escenarios").catch(() => []),
  ]);
  const coord = ctx.rol === "COO";
  const capacidad = t.por_centro.reduce((s, c) => s + c.capacidad_unidades, 0);
  const ocupado = t.por_centro.reduce((s, c) => s + c.ocupacion_actual_unidades, 0);
  const capPct = capacidad ? (100 * ocupado) / capacidad : 0;
  const rutas = RUTAS.map((r) => ({ ...r, ...(t.por_destino.find((x) => x.id_tipo_destino === r.id) || { n: 0, kg: 0, pct: 0, cerrados: 0 }) }));
  const red = t.red;
  const corte = red ? red.aristas.filter((a) => a.en_corte_minimo) : [];

  const periodos = [...new Set(t.historico.map((h) => h.periodo))];
  const nombresHist = [...new Set(t.historico.map((h) => h.nombre))].sort();

  v.innerHTML = `<div class="cabecera"><div><h1>Indicadores del sistema</h1>
      <p>Trazabilidad, destinos, inventario, capacidad y cuellos de botella con los datos actuales de la base (RF-INT-05).</p></div>
      ${coord ? `<div class="acciones"><button class="btn" id="guardar">${icono("check")}Guardar este mes</button></div>` : ""}</div>

    <section class="ind-kpis" aria-label="Resumen">
      <div class="ind-kpi"><span class="ind-k">Trazabilidad completa</span><b>${pct(t.trazabilidad_pct)}</b>
        <span class="ind-pie">${fmt.num(t.cerrados)} de ${fmt.num(t.total)} equipos cerrados con destino y evidencia</span></div>
      <div class="ind-kpi"><span class="ind-k">En inventario</span><b>${fmt.num(t.en_inventario)}</b>
        <span class="ind-pie">equipos dentro de un centro</span></div>
      <div class="ind-kpi"><span class="ind-k">Peso registrado</span><b>${fmt.kg(t.kg)}</b>
        <span class="ind-pie">en ${fmt.num(t.total)} equipos</span></div>
      <div class="ind-kpi"><span class="ind-k">Capacidad utilizada</span><b>${pct(capPct)}</b>
        <span class="ind-pie">${fmt.num(ocupado)} de ${fmt.num(capacidad)} lugares en ${t.por_centro.length} centros</span></div>
    </section>

    <section class="ind-bloque">
      <div class="seccion-t"><div><h2>Destino final de los equipos</h2>
        <p class="muted">Según la última transferencia de cada uno · ${fmt.num(t.con_destino)} equipos con destino asignado</p></div></div>
      ${t.con_destino ? `<div class="ind-apilada" role="img" aria-label="${esc(rutas.map((r) => `${r.nombre} ${fmt.num(r.pct, 1)} %`).join(", "))}">
          ${rutas.filter((r) => r.n).map((r) => `<i class="${r.tono}" style="flex:${r.n}" title="${esc(r.nombre)}: ${fmt.num(r.n)} equipos"></i>`).join("")}</div>` : ""}
      <div class="ind-rutas">${rutas.map((r) => `<div class="ind-ruta"><span class="ind-punto ${r.tono}" aria-hidden="true"></span>
          <div><b>${esc(r.nombre)}</b><span class="muted">${esc(r.nota)}</span></div>
          <div class="ind-ruta-v"><b>${pct(r.pct)}</b><span class="muted">${fmt.num(r.n)} eq. · ${fmt.kg(r.kg)}</span></div></div>`).join("")}</div>
    </section>

    <section class="ind-bloque"><div class="seccion-t"><div><h2>Kilogramos gestionados por mes</h2>
        <p class="muted">Registrados: kg que llegaron al sistema · Gestionados: kg con destino final confirmado (cierre de trazabilidad)</p></div></div>
      ${t.por_periodo.length ? `<div class="tabla-caja"><table class="tabla"><thead><tr><th>Mes</th><th>Equipos registrados</th><th>Kg registrados</th><th>Equipos gestionados</th><th>Kg gestionados</th></tr></thead>
        <tbody>${t.por_periodo.map((p) => `<tr><td><b>${esc(p.periodo)}</b></td><td>${fmt.num(p.n_registrados)}</td><td>${fmt.kg(p.kg_registrados)}</td><td>${fmt.num(p.n_gestionados)}</td><td><b>${fmt.kg(p.kg_gestionados)}</b></td></tr>`).join("")}</tbody></table></div>` : `<p class="muted">Todavía no hay equipos registrados.</p>`}
    </section>

    <div class="ind-dos">
      <section class="ind-bloque"><div class="seccion-t"><h2>Peso por categoría</h2></div>
        ${barras(t.por_categoria, { valor: (f) => f.kg, etiqueta: (f) => f.nombre, texto: (f) => `${fmt.kg(f.kg)} <small>${fmt.num(f.n)} eq.</small>` })}</section>
      <section class="ind-bloque"><div class="seccion-t"><h2>Equipos por estado</h2></div>
        ${barras(t.por_estado, { valor: (f) => f.n, etiqueta: (f) => f.nombre, texto: (f) => `${fmt.num(f.n)} <small>${fmt.kg(f.kg)}</small>` })}</section>
    </div>

    <section class="ind-bloque"><div class="seccion-t"><div><h2>Capacidad utilizada por centro</h2>
        <p class="muted">Ocupación en unidades; desde 70 % en amarillo y desde 90 % en rojo (alerta RN-06)</p></div></div>
      ${barras(t.por_centro, { valor: (f) => Number(f.ocupacion_pct), max: 100, etiqueta: (f) => f.nombre,
        texto: (f) => `${pct(f.ocupacion_pct)} <small>${fmt.num(f.ocupacion_actual_unidades)}/${fmt.num(f.capacidad_unidades)} u · ${fmt.kg(f.kg)}</small>`,
        tono: (f) => (f.ocupacion_pct >= 90 ? "alta" : f.ocupacion_pct >= 70 ? "media" : "") })}</section>

    <section class="ind-bloque"><div class="seccion-t"><div><h2>Red: capacidad usada por arista</h2>
        <p class="muted">${red && red.nro_ejecucion ? `${esc(red.nombre)} · ejecución ${red.nro_ejecucion} · flujo máximo ${fmt.kg(red.flujo_maximo_kg)}` : "Todavía no hay ejecuciones del algoritmo."}</p></div>
        <div class="ind-red-acc">${escenarios.length ? `<label class="sr-only" for="ind-esc">Escenario</label><select id="ind-esc">${escenarios.map((e) =>
          `<option value="${esc(e.id_escenario)}" ${red && red.id_escenario === e.id_escenario ? "selected" : ""}>${esc(e.id_escenario)} · ${esc(e.nombre_escenario)}</option>`).join("")}</select>` : ""}
          <a class="btn suave chico" href="#/red">${icono("red")}Ver la red</a></div></div>
      ${red && red.aristas.length ? `${corte.length ? `<p class="ind-corte"><b>Cuello de botella (corte mínimo):</b> ${corte.map((a) => `${esc(a.nombre_origen)} → ${esc(a.nombre_destino)} (${fmt.kg(a.capacidad_kg)})`).join(" · ")}. Ampliar una de estas aristas puede aumentar el flujo.</p>` : ""}
        <p class="ind-leyenda"><span><i class="alta"></i>Corte mínimo</span><span><i class="media"></i>Saturada, fuera del corte</span><span><i class="azul"></i>Con capacidad libre</span></p>
        ${barras(red.aristas, { valor: (a) => Number(a.uso_pct), max: 100, etiqueta: (a) => `${a.nombre_origen} → ${a.nombre_destino}`,
          texto: (a) => `${pct(a.uso_pct)} <small>${fmt.num(a.flujo_kg, 1)}/${fmt.num(a.capacidad_kg, 1)} kg</small>${a.en_corte_minimo ? ` ${estado("Corte mínimo", "rojo")}` : ""}`,
          tono: (a) => (a.en_corte_minimo ? "alta" : a.saturada ? "media" : "azul"), clase: "ancha" })}` : ""}
    </section>

    <section class="ind-bloque"><div class="seccion-t"><div><h2>Histórico guardado</h2>
        <p class="muted">Valores guardados por mes en la tabla indicador (sp_calcular_indicadores)</p></div></div>
      ${periodos.length ? `<div class="tabla-caja"><table class="tabla"><thead><tr><th>Indicador</th>${periodos.map((p) => `<th class="nowrap">${esc(p)}</th>`).join("")}</tr></thead>
        <tbody>${nombresHist.map((n) => `<tr><td>${esc(n)}</td>${periodos.map((p) => {
          const h = t.historico.find((x) => x.nombre === n && x.periodo === p);
          return `<td class="nowrap">${h ? fmt.num(h.valor, 2) : "—"}</td>`;
        }).join("")}</tr>`).join("")}</tbody></table></div>` : `<p class="muted">Aún no se ha guardado ningún mes.</p>`}
    </section>`;

  v.querySelector("#ind-esc")?.addEventListener("change", (e) => { location.hash = `#/indicadores?escenario=${encodeURIComponent(e.target.value)}`; });
  const guardar = v.querySelector("#guardar");
  guardar?.addEventListener("click", async () => {
    guardar.disabled = true;
    try { await api.post("/api/indicadores/calcular"); toast("Indicadores del mes guardados."); ctx.refrescar(); }
    catch (err) { mostrarError(err); guardar.disabled = false; }
  });
}
