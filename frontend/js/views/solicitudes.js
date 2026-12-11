import { api, catalogo } from "../api.js?v=20261210a";
import { icono } from "../ilustraciones.js?v=20261210a";
import { confirmar, enlazarTabla, esc, estado, fmt, formulario, mostrarError, opciones, tabla, toast, validar } from "../ui.js?v=20261210a";

// Unidades de peso: se piden a la API (GET /api/dispositivos/unidades-peso). La conversión que vale
// es la del backend; aquí el factor solo sirve para mostrar el equivalente en kg mientras se escribe.
const unidadesPeso = () => catalogo("/api/dispositivos/unidades-peso");
const enKg = (peso, unidad, unidades) => Math.round(Number(peso) * (unidades.find((u) => u.unidad === unidad)?.factor_kg ?? 1) * 100) / 100;
const textoKg = (peso, unidad, unidades) => {
  if (!peso || Number(peso) <= 0) return "Se guarda en kilogramos.";
  const kg = enKg(peso, unidad, unidades);
  if (kg < 0.01 || kg > 500) return `Equivale a ${fmt.kg(kg)}: debe estar entre 0,01 y 500 kg.`;
  return unidad === "kg" ? "Se guarda en kilogramos." : `Se guardará como ${fmt.kg(kg)}.`;
};
/** Muestra el equivalente en kg debajo del campo de peso de un formulario o de una fila. */
function enlazarPeso(raiz, unidades) {
  const peso = raiz.querySelector("[name=peso]"), unidad = raiz.querySelector("[name=unidad]");
  const nota = raiz.querySelector("[data-equivale]") || peso?.closest(".campo")?.querySelector(".ayuda");
  if (!peso || !unidad || !nota) return;
  const pintar = () => { nota.textContent = textoKg(peso.value, unidad.value, unidades); };
  peso.addEventListener("input", pintar); unidad.addEventListener("change", pintar); pintar();
}

// Marcas por categoría (tabla categoria_marca): al elegir la categoría solo quedan sus marcas.
const MODALIDADES = [{ v: "Entrega", t: "Llevaré los equipos al centro de acopio" }, { v: "Recoleccion", t: "Necesito que los recojan" }];
const textoModalidad = (m) => (m === "Recoleccion" ? "Recolección" : "Entrega en el centro");
function opcionesMarca(marcas, categoria, elegida = "") {
  if (!categoria) return '<option value="">Elija primero la categoría</option>';
  const lista = marcas.filter((m) => (m.categorias || []).includes(categoria));
  return `<option value="">Marca…</option>${lista.map((m) => `<option value="${esc(m.id_marca)}" ${m.id_marca === elegida ? "selected" : ""}>${esc(m.nombre_marca)}</option>`).join("")}`;
}
function enlazarMarcas(raiz, marcas) {
  const cat = raiz.querySelector("[name=id_categoria]"), marca = raiz.querySelector("[name=id_marca]");
  if (!cat || !marca) return;
  const pintar = () => { marca.innerHTML = opcionesMarca(marcas, cat.value, marca.value); marca.disabled = !cat.value; };
  cat.addEventListener("change", pintar); pintar();
}

const OTRO = "__otro";
const modeloDe = (f) => {
  const sel = f.querySelector("[name=modelo_sel]").value;
  return (sel === OTRO ? f.querySelector("[name=modelo]").value : sel).trim() || null;
};
/** Lista de modelos ya registrados de la marca elegida, con "Otro…" para escribir uno nuevo. */
function enlazarModelo(f) {
  const marca = f.querySelector("[name=id_marca]"), cat = f.querySelector("[name=id_categoria]");
  const sel = f.querySelector("[name=modelo_sel]"), otro = f.querySelector("[name=modelo]");
  const cambio = () => { otro.hidden = sel.value !== OTRO; if (otro.hidden) otro.value = ""; else otro.focus(); };
  sel.addEventListener("change", cambio);
  const cargar = async () => {
    if (!marca.value) { sel.disabled = true; sel.innerHTML = '<option value="">Modelo…</option>'; otro.hidden = true; return; }
    let lista = [];
    try { lista = await api.get(`/api/dispositivos/modelos?id_marca=${encodeURIComponent(marca.value)}&id_categoria=${encodeURIComponent(cat.value)}`); } catch { /* se puede escribir uno */ }
    sel.innerHTML = `<option value="">Modelo…</option>${lista.map((x) => `<option value="${esc(x)}">${esc(x)}</option>`).join("")}<option value="${OTRO}">Otro…</option>`;
    sel.disabled = false; if (!lista.length) sel.value = OTRO; cambio();
  };
  marca.addEventListener("change", cargar);
}
/** Avisa al escribir si el número de serie ya existe en la base o en otra fila del mismo formulario. */
function enlazarSerie(f, raiz) {
  const campo = f.querySelector("[name=numero_serie]"), msg = campo.closest(".campo").querySelector(".msg");
  let t;
  const revisar = async () => {
    const v = campo.value.trim(); campo.removeAttribute("data-serie-repetida"); msg.textContent = "";
    if (!v) return;
    const repetida = [...raiz.querySelectorAll("[name=numero_serie]")].some((o) => o !== campo && o.value.trim().toLowerCase() === v.toLowerCase());
    let donde = repetida ? "en otra fila de esta solicitud" : "";
    if (!repetida) { try { const r = await api.get(`/api/dispositivos/serie-existe?serie=${encodeURIComponent(v)}`); if (r.existe) donde = `en ${r.id_dispositivo}`; } catch { return; } }
    if (campo.value.trim() !== v) return;
    if (donde) { campo.setAttribute("data-serie-repetida", ""); msg.textContent = `Este número de serie ya está registrado ${donde}.`; }
  };
  campo.addEventListener("input", () => { clearTimeout(t); t = setTimeout(revisar, 350); });
}
/** Reparte el peso total en partes iguales; el último equipo absorbe el redondeo para que la suma sea exacta. */
function repartirTotal(dispositivos, total, unidad, unidades) {
  if (!(total > 0)) throw new Error("Escriba el peso total del lote.");
  const kg = enKg(total, unidad, unidades), n = dispositivos.length;
  const parte = Math.floor((kg / n) * 100) / 100;
  if (parte < 0.01) throw new Error("El peso total es muy pequeño para repartirlo entre tantos equipos.");
  dispositivos.forEach((d, i) => { d.peso = i === n - 1 ? Math.round((kg - parte * (n - 1)) * 100) / 100 : parte; d.unidad = "kg"; });
}

const CAMPOS_DISP = (cats, marcas, unidades) => [
  { n: "id_categoria", l: "Categoría", tipo: "select", req: true, opciones: opciones(cats, "id_categoria", "nombre_categoria") },
  { n: "id_marca", l: "Marca", tipo: "select", req: true, opciones: opciones(marcas, "id_marca", "nombre_marca") },
  { n: "numero_serie", l: "Número de serie", maxlength: 100, patron: "[A-Za-z0-9\\-_/\\.]*", msgPatron: "Solo letras, números, - _ / .", ayuda: "Opcional. No se puede repetir." },
  { n: "modelo", l: "Modelo", maxlength: 100 },
  { n: "peso", l: "Peso", tipo: "number", req: true, min: 0.01, step: "any", ayuda: "Se guarda en kilogramos." },
  { n: "unidad", l: "Unidad de peso", tipo: "select", req: true, valor: "kg", opciones: opciones(unidades, "unidad", "nombre") },
];

export async function render(v, ctx) {
  if (ctx.id) return detalle(v, ctx);
  const filtro = ctx.params.get("estado") || "";
  const filas = await api.get(`/api/solicitudes${filtro ? `?estado=${filtro}` : ""}`);
  const puedeCrear = ["GEN", "OPE"].includes(ctx.rol);
  v.innerHTML = `<div class="cabecera"><div><h1>Solicitudes</h1>
      <p>${ctx.rol === "GEN" ? "Sus equipos en desuso: los lleva al centro o pide que los recojan." : "Equipos que llegan a los centros de acopio, por entrega o recolección."}</p></div>
      <div class="acciones">${puedeCrear ? `<button class="btn" id="nueva">${icono("mas")}Nueva solicitud</button>` : ""}</div></div>
    <div class="chips">${["", "Pendiente", "Recibida", "Cancelada"].map((e) =>
      `<a class="chip ${e === filtro ? "activo" : ""}" href="#/solicitudes${e ? `?estado=${e}` : ""}">${e || "Todas"}</a>`).join("")}</div>
    <div id="lista">${tabla(filas, [
      { t: "Solicitud", v: (f) => `<b>${esc(f.id_solicitud)}</b>` },
      { t: "Generador", v: (f) => `${esc(f.generador)}<div class="small muted">${esc(f.organizacion)}</div>` },
      { t: "Centro", v: (f) => esc(f.nombre_centro) },
      { t: "Equipos", v: (f) => `${f.n_dispositivos} <span class="muted small">· ${fmt.kg(f.peso_total_kg)}</span>`, clase: "nowrap" },
      { t: "Modalidad", v: (f) => (f.modalidad !== "Recoleccion" ? "Entrega en el centro" : f.fecha_realizada ? `Realizada ${fmt.fecha(f.fecha_realizada)}` : f.fecha_programada ? `Recolección ${fmt.fecha(f.fecha_programada)}` : '<span class="muted">Recolección sin programar</span>') },
      { t: "Fecha", v: (f) => fmt.fecha(f.fecha_solicitud), clase: "nowrap" },
      { t: "Estado", v: (f) => estado(f.estado_solicitud) },
    ], { alClic: true, vacioTexto: "No hay solicitudes con este filtro." })}</div>`;
  enlazarTabla(v.querySelector("#lista"), filas, (f) => (location.hash = `#/solicitudes/${f.id_solicitud}`));
  v.querySelector("#nueva")?.addEventListener("click", () => nueva(ctx));
  // Acceso directo (#/solicitudes?nueva=1): abre el formulario sin pasar por la lista.
  if (puedeCrear && ctx.params.get("nueva")) {
    history.replaceState(null, "", "#/solicitudes");
    nueva(ctx);
  }
}

async function nueva(ctx) {
  const [centros, cats, marcas, gens, unidades] = await Promise.all([
    api.get("/api/centros"), catalogo("/api/catalogos/categorias"), catalogo("/api/catalogos/marcas"),
    ctx.rol === "GEN" ? [] : api.get("/api/usuarios?rol=GEN"), unidadesPeso(),
  ]);
  // Solo se ofrecen centros con lugares libres (la API vuelve a validarlo al guardar).
  const disponibles = centros.filter((c) => c.libres > 0);
  if (!disponibles.length) {
    toast("Ningún centro de acopio tiene espacio libre en este momento. No se puede registrar la solicitud.", "error");
    return;
  }
  const filaHtml = () => `<div class="fila-disp">
      <div class="campo"><select name="id_categoria" required aria-label="Categoría"><option value="">Categoría…</option>${cats.map((c) => `<option value="${esc(c.id_categoria)}">${esc(c.nombre_categoria)}</option>`).join("")}</select><span class="msg"></span></div>
      <div class="campo"><select name="id_marca" required aria-label="Marca" disabled>${opcionesMarca(marcas, "")}</select><span class="msg"></span></div>
      <div class="campo"><input name="numero_serie" maxlength="100" pattern="[A-Za-z0-9\\-_/\\.]*" data-msg-patron="Solo letras, números, - _ / ." placeholder="N.º de serie" aria-label="Número de serie"><span class="msg"></span></div>
      <div class="campo"><select name="modelo_sel" aria-label="Modelo" disabled><option value="">Modelo…</option></select>
        <input name="modelo" maxlength="100" placeholder="Escriba el modelo" aria-label="Otro modelo" hidden><span class="msg"></span></div>
      <div class="campo peso-unidad"><div class="par"><input name="peso" type="number" min="0.01" step="any" required placeholder="Peso" aria-label="Peso">
        <select name="unidad" aria-label="Unidad de peso">${unidades.map((u) => `<option value="${esc(u.unidad)}">${esc(u.unidad)}</option>`).join("")}</select></div>
        <span class="ayuda" data-equivale></span><span class="msg"></span></div>
      <button type="button" class="btn-icono" data-quitar aria-label="Quitar equipo">${icono("borrar")}</button></div>`;
  const campos = [
    { n: "id_centro_destino", l: "Centro de acopio", tipo: "select", req: true, opciones: opciones(disponibles, "id_centro", (c) => `${c.nombre_centro} (${c.libres} libres)`) },
  ];
  // El generador elige cómo llegan sus equipos. El operador registra a nombre de quien los trae al centro (registro asistido, RNF-07).
  if (ctx.rol === "GEN") campos.push({ n: "modalidad", l: "¿Cómo llegan los equipos?", tipo: "select", req: true, valor: "Entrega", opciones: MODALIDADES });
  else campos.push({ n: "id_usuario_generador", l: "Generador que entrega los equipos", tipo: "select", req: true, opciones: opciones(gens, "id_usuario", (u) => `${u.nombres} ${u.apellidos}`) });
  const m = formulario({
    titulo: "Nueva solicitud",
    subtitulo: ctx.rol === "GEN" ? "" : "Para un generador que trae sus equipos al centro y no puede registrarlos él mismo",
    ancho: true, campos, boton: "Registrar solicitud",
    extra: `<div class="campo completo"><label>Equipos a entregar</label>
      <label class="check-total"><input type="checkbox" id="solo-total"> Solo conozco el peso total del lote (se reparte en partes iguales entre los equipos)</label>
      <div class="par-total" id="par-total" hidden><input id="total-peso" type="number" min="0.01" step="any" placeholder="Peso total" aria-label="Peso total del lote">
        <select id="total-unidad" aria-label="Unidad del peso total">${unidades.map((u) => `<option value="${esc(u.unidad)}">${esc(u.unidad)}</option>`).join("")}</select>
        <span class="ayuda">El peso por equipo será una estimación; el técnico puede corregirlo al evaluar.</span></div><div class="filas-disp" id="filas">${filaHtml()}</div>
      <button type="button" class="btn suave chico" id="otra" style="justify-self:start;margin-top:4px">${icono("mas")}Agregar otro equipo</button></div>`,
    enviar: async (datos, form) => {
      const filas = [...form.querySelectorAll(".fila-disp")];
      if (!filas.length) throw new Error("Agregue al menos un equipo.");
      if (form.querySelector(".fila-disp [data-serie-repetida]")) throw new Error("Hay un número de serie repetido. Corríjalo o déjelo vacío.");
      const dispositivos = filas.map((f) => ({
        id_categoria: f.querySelector("[name=id_categoria]").value, id_marca: f.querySelector("[name=id_marca]").value,
        numero_serie: f.querySelector("[name=numero_serie]").value.trim() || null, modelo: modeloDe(f),
        peso: Number(f.querySelector("[name=peso]").value), unidad: f.querySelector("[name=unidad]").value,
      }));
      if (form.querySelector("#solo-total").checked) repartirTotal(dispositivos, Number(form.querySelector("#total-peso").value), form.querySelector("#total-unidad").value, unidades);
      const r = await api.post("/api/solicitudes", { ...datos, dispositivos });
      toast(`Solicitud ${r.id_solicitud} registrada con ${r.n_dispositivos} equipos.`);
      location.hash = `#/solicitudes/${r.id_solicitud}`;
      ctx.refrescarContadores();
    },
  });
  const filas = m.raiz.querySelector("#filas");
  const enlazarFila = (f) => { enlazarPeso(f, unidades); enlazarMarcas(f, marcas); enlazarModelo(f); enlazarSerie(f, m.raiz); aplicarModoTotal(); };
  const aplicarModoTotal = () => {
    const on = m.raiz.querySelector("#solo-total").checked;
    m.raiz.querySelector("#par-total").hidden = !on;
    m.raiz.querySelector("#total-peso").required = on;
    m.raiz.querySelectorAll(".fila-disp .peso-unidad").forEach((c) => { c.hidden = on; c.querySelector("[name=peso]").required = !on; });
  };
  m.raiz.querySelector("#solo-total").addEventListener("change", aplicarModoTotal);
  enlazarFila(filas.lastElementChild);
  m.raiz.querySelector("#otra").onclick = () => { filas.insertAdjacentHTML("beforeend", filaHtml()); enlazarFila(filas.lastElementChild); };
  filas.addEventListener("click", (e) => {
    if (e.target.closest("[data-quitar]") && filas.children.length > 1) e.target.closest(".fila-disp").remove();
  });
}

async function detalle(v, ctx) {
  const s = await api.get(`/api/solicitudes/${encodeURIComponent(ctx.id)}`);
  const pendiente = s.estado_solicitud === "Pendiente";
  const dueno = ctx.rol === "OPE" || s.id_usuario_generador === ctx.usuario.id_usuario;
  const b = [];
  if (pendiente && dueno) {
    b.push(`<button class="btn secundario" data-a="agregar">${icono("mas")}Agregar equipo</button>`);
    b.push(`<button class="btn secundario" data-a="editar">${icono("editar")}Cambiar centro o modalidad</button>`);
  }
  if (pendiente && s.modalidad === "Recoleccion" && ["OPE", "COO"].includes(ctx.rol)) b.push(`<button class="btn secundario" data-a="recoleccion">${icono("movimiento")}${s.fecha_programada ? "Reprogramar" : "Programar"} recolección</button>`);
  if (pendiente && ctx.rol === "OPE") b.push(`<button class="btn" data-a="recibir">${icono("check")}Recibir en el centro</button>`);
  if (pendiente && dueno) b.push(`<button class="btn peligro" data-a="cancelar">${icono("borrar")}Cancelar solicitud</button>`);

  v.innerHTML = `<div class="migas"><a href="#/solicitudes">Solicitudes</a> / ${esc(s.id_solicitud)}</div>
    <div class="cabecera"><div><h1>Solicitud ${esc(s.id_solicitud)} ${estado(s.estado_solicitud)}</h1>
      <p>${esc(s.generador)} · ${esc(s.organizacion)} · ${fmt.fecha(s.fecha_solicitud)}</p></div><div class="acciones">${b.join("")}</div></div>
    <div class="grid g-4">
      <div class="kpi t1"><span class="et">Centro de acopio</span><span class="val" style="font-size:20px">${esc(s.nombre_centro)}</span></div>
      <div class="kpi t2"><span class="et">Equipos</span><span class="val">${s.n_dispositivos}</span></div>
      <div class="kpi t3"><span class="et">Peso total</span><span class="val">${fmt.num(s.peso_total_kg, 2)}<small>kg</small></span></div>
      <div class="kpi t4"><span class="et">${textoModalidad(s.modalidad)}</span><span class="val" style="font-size:18px">${s.modalidad !== "Recoleccion" ? "La trae el generador" : s.fecha_realizada ? `Realizada ${fmt.fecha(s.fecha_realizada)}` : s.fecha_programada ? `Programada ${fmt.fechaHora(s.fecha_programada)}` : "Sin programar"}</span></div>
    </div>
    ${s.recepcion ? `<div class="aviso info">${icono("check")}<span>Recibida el ${fmt.fechaHora(s.recepcion.fecha_recepcion)} por ${esc(s.recepcion.operador)}: ${s.recepcion.cantidad_recibida} equipos.</span></div>` : ""}
    <div class="tarjeta"><div class="tarjeta-cab"><div><h3>Lotes</h3><div class="sub">Una entrega puede llegar en uno o varios lotes</div></div>
      ${pendiente && dueno ? `<button class="btn suave chico" data-a="lote">${icono("mas")}Nuevo lote</button>` : ""}</div>
      ${tabla(s.lotes, [{ t: "Lote", v: (l) => `<b>${esc(l.codigo_lote)}</b> <span class="muted small">${esc(l.id_lote)}</span>` },
        { t: "Creado", v: (l) => fmt.fechaHora(l.fecha_creacion) }, { t: "Equipos", v: (l) => l.n_dispositivos }],
        { acciones: (l) => (pendiente && dueno && !l.n_dispositivos ? `<button class="btn peligro chico" data-borrar-lote="${esc(l.id_lote)}">Eliminar</button>` : "") })}</div>
    <div class="tarjeta"><div class="tarjeta-cab"><div><h3>Equipos de la solicitud</h3><div class="sub">Toque un equipo para ver su trazabilidad</div></div></div>
      <div id="equipos">${tabla(s.dispositivos, [
        { t: "Equipo", v: (d) => `<b>${esc(d.id_dispositivo)}</b><div class="small muted mono">${esc(d.codigo_qr)}</div>` },
        { t: "Categoría", v: (d) => esc(d.nombre_categoria) }, { t: "Marca y modelo", v: (d) => `${esc(d.nombre_marca)} ${esc(d.modelo || "")}` },
        { t: "Serie", v: (d) => `<span class="mono">${esc(d.numero_serie || "—")}</span>` }, { t: "Lote", v: (d) => esc(d.id_lote) },
        { t: "Peso", v: (d) => fmt.kg(d.peso_kg), clase: "nowrap" }, { t: "Estado", v: (d) => estado(d.estado_actual) }],
        { alClic: true, vacioTexto: "Todavía no hay equipos en esta solicitud." })}</div></div>`;
  enlazarTabla(v.querySelector("#equipos"), s.dispositivos, (d) => (location.hash = `#/dispositivos/${d.id_dispositivo}`));

  const id = encodeURIComponent(s.id_solicitud);
  const acciones = {
    agregar: async () => {
      const [cats, marcas, unidades] = await Promise.all([catalogo("/api/catalogos/categorias"), catalogo("/api/catalogos/marcas"), unidadesPeso()]);
      const campos = [...CAMPOS_DISP(cats, marcas, unidades), { n: "id_lote", l: "Lote", tipo: "select", opciones: opciones(s.lotes, "id_lote", "codigo_lote"), ayuda: "Vacío = último lote" }];
      const m = formulario({ titulo: "Agregar equipo", subtitulo: `A la solicitud ${s.id_solicitud}`, campos, boton: "Agregar",
        enviar: async (d) => {
          const lote = d.id_lote; delete d.id_lote;
          const r = await api.post(`/api/solicitudes/${id}/dispositivos${lote ? `?id_lote=${encodeURIComponent(lote)}` : ""}`, d);
          toast(`Equipo ${r.id_dispositivo} registrado.`); ctx.refrescar();
        } });
      enlazarPeso(m.raiz, unidades); enlazarMarcas(m.raiz, marcas);
    },
    editar: async () => {
      const centros = (await api.get("/api/centros")).filter((c) => c.id_centro === s.id_centro_destino || c.libres >= s.n_dispositivos);
      formulario({ titulo: "Cambiar centro o modalidad", campos: [{ n: "id_centro_destino", l: "Centro", tipo: "select", req: true, opciones: opciones(centros, "id_centro", (c) => (c.id_centro === s.id_centro_destino ? `${c.nombre_centro} (actual)` : `${c.nombre_centro} (${c.libres} libres)`)) },
        { n: "modalidad", l: "¿Cómo llegan los equipos?", tipo: "select", req: true, opciones: MODALIDADES }],
        valores: s, enviar: async (d) => { await api.put(`/api/solicitudes/${id}`, d); toast("Solicitud actualizada."); ctx.refrescar(); } });
    },
    recoleccion: async () => {
      const ops = await api.get("/api/usuarios?rol=OPE");
      const manana = new Date(Date.now() + 864e5); manana.setHours(9, 0, 0, 0);
      const local = (dt) => new Date(dt.getTime() - dt.getTimezoneOffset() * 6e4).toISOString().slice(0, 16);
      formulario({ titulo: "Programar recolección", subtitulo: "El operador pasará a recoger los equipos", boton: "Programar",
        campos: [{ n: "id_usuario_operador", l: "Operador responsable", tipo: "select", req: true, opciones: opciones(ops, "id_usuario", (u) => `${u.nombres} ${u.apellidos}`) },
          { n: "fecha_programada", l: "Fecha y hora", tipo: "datetime-local", req: true, min: local(new Date()) }],
        valores: { id_usuario_operador: s.operador_recoleccion, fecha_programada: s.fecha_programada ? s.fecha_programada.slice(0, 16) : local(manana) },
        enviar: async (d) => { await api.put(`/api/solicitudes/${id}/recoleccion`, d); toast("Recolección programada."); ctx.refrescar(); } });
    },
    recibir: () => formulario({ titulo: "Recibir solicitud en el centro", subtitulo: `Todos los equipos pasan a Recolectado y ocupan espacio en ${s.nombre_centro}. Si no hay espacio, no se guarda nada (RN-06).`,
      boton: "Recibir", campos: [{ n: "ubicacion", l: "Ubicación dentro del centro", req: true, maxlength: 30, placeholder: "Estante A" }],
      enviar: async (d) => { await api.post(`/api/solicitudes/${id}/recibir`, d); toast("Solicitud recibida."); ctx.refrescar(); ctx.refrescarContadores(); } }),
    cancelar: async () => {
      if (!(await confirmar("Cancelar solicitud", "La solicitud quedará como Cancelada. Sus equipos se conservan en el historial.", { boton: "Cancelar solicitud", peligro: true }))) return;
      try { await api.del(`/api/solicitudes/${id}`); toast("Solicitud cancelada."); ctx.refrescar(); ctx.refrescarContadores(); } catch (e) { mostrarError(e); }
    },
    lote: async () => {
      try { const l = await api.post(`/api/solicitudes/${id}/lotes`); toast(`Lote ${l.codigo_lote} creado.`); ctx.refrescar(); } catch (e) { mostrarError(e); }
    },
  };
  v.querySelectorAll("[data-a]").forEach((btn) => btn.addEventListener("click", () => acciones[btn.dataset.a]()));
  v.querySelectorAll("[data-borrar-lote]").forEach((btn) => btn.addEventListener("click", async () => {
    if (!(await confirmar("Eliminar lote", `¿Eliminar el lote ${btn.dataset.borrarLote}? Solo se puede si no tiene equipos.`, { boton: "Eliminar", peligro: true }))) return;
    try { await api.del(`/api/solicitudes/${id}/lotes/${encodeURIComponent(btn.dataset.borrarLote)}`); toast("Lote eliminado."); ctx.refrescar(); } catch (e) { mostrarError(e); }
  }));
}

export { CAMPOS_DISP, enlazarMarcas, enlazarPeso, unidadesPeso };
