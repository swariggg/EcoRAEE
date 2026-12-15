// Aplicación de una sola página: menú por rol, barra superior y rutas (#/ruta/id).
import { api, cerrarSesion, sesion } from "./api.js?v=20261215a";
import { icono, LOGO, NOMBRE } from "./ilustraciones.js?v=20261215a";
import { ayuda, esc, esqueleto, fmt, mostrarError } from "./ui.js?v=20261215a";

const s = sesion();
if (!s?.token) location.href = "login.html";
const usuario = s?.usuario || {};
const rol = usuario.id_rol;
const PERSONAL = ["ADM", "OPE", "TEC", "COO", "REA", "BEN"];
const INTERNOS = ["ADM", "OPE", "TEC", "COO"];

// [ruta, etiqueta, ícono, roles que la ven, grupo]
const MENU = [
  ["panel", "Inicio", "panel", null, "Operación"],
  ["solicitudes", "Solicitudes", "solicitud", ["GEN", "OPE", "COO"], "Operación"],
  ["dispositivos", rol === "GEN" ? "Mis equipos" : "Dispositivos", "dispositivo", null, "Operación"],
  ["evaluaciones", "Evaluaciones", "evaluacion", ["TEC", "COO", "OPE"], "Operación"],
  ["movimientos", "Movimientos", "movimiento", ["COO", "OPE"], "Operación"],
  ["transferencias", "Destinos asignados", "transferencia", ["COO", "REA", "BEN"], "Operación"],
  ["evidencias", "Evidencias", "evidencia", ["OPE", "TEC", "COO", "REA", "BEN"], "Operación"],
  ["indicadores", "Indicadores", "grafico", INTERNOS, "Análisis"],
  ["red", "Red y flujo máximo", "red", ["COO", "ADM", "OPE", "TEC"], "Análisis"],
  ["centros", "Centros", "centro", INTERNOS, "Administración"],
  ["destinos", "Destinos", "destino", ["ADM", "COO"], "Administración"],
  ["catalogos", "Catálogos", "catalogo", ["ADM", "COO", "TEC"], "Administración"],
  ["usuarios", "Usuarios", "usuarios", ["ADM"], "Administración"],
  ["auditoria", "Auditoría", "auditoria", ["ADM"], "Administración"],
];
const VISTAS = {
  panel: () => import("./views/panel.js?v=20261215a"),
  solicitudes: () => import("./views/solicitudes.js?v=20261215a"),
  dispositivos: () => import("./views/dispositivos.js?v=20261215a"),
  evaluaciones: () => import("./views/evaluaciones.js?v=20261215a"),
  movimientos: () => import("./views/movimientos.js?v=20261215a"),
  transferencias: () => import("./views/transferencias.js?v=20261215a"),
  evidencias: () => import("./views/evidencias.js?v=20261215a"),
  indicadores: () => import("./views/indicadores.js?v=20261215a"),
  red: () => import("./views/red.js?v=20261215a"),
  centros: () => import("./views/centros.js?v=20261215a"),
  destinos: () => import("./views/destinos.js?v=20261215a"),
  catalogos: () => import("./views/catalogos.js?v=20261215a"),
  usuarios: () => import("./views/usuarios.js?v=20261215a"),
  auditoria: () => import("./views/auditoria.js?v=20261215a"),
  alertas: () => import("./views/alertas.js?v=20261215a"),
};
const puede = (roles) => !roles || roles.includes(rol);

// ------------------------------------------------------------------ menú superior con grupos desplegables
const nav = document.getElementById("nav");
const grupos = ["Operación", "Análisis", "Administración"];
document.getElementById("marca").innerHTML = `${LOGO}${NOMBRE}`;
nav.innerHTML = `<a href="#/panel" data-ruta="panel">Inicio</a>${grupos.map((g) => {
  const items = MENU.filter((m) => m[4] === g && m[0] !== "panel" && puede(m[3]));
  return items.length ? `<div class="grupo" data-grupo="${g}">
    <button type="button" aria-haspopup="true" aria-expanded="false">${g}${icono("abajo")}</button>
    <div class="desplegable">${items.map(([r, t, i]) =>
      `<a href="#/${r}" data-ruta="${r}"><span class="ic">${icono(i)}</span><span>${t}</span><span class="cuenta" data-cuenta="${r}" hidden></span></a>`).join("")}</div></div>` : "";
}).join("")}`;
// Teclado y pantallas táctiles: el botón del grupo abre o cierra su lista.
nav.querySelectorAll(".grupo > button").forEach((b) => b.addEventListener("click", () => {
  const g = b.parentElement, abrir = !g.classList.contains("abierto");
  nav.querySelectorAll(".grupo").forEach((x) => { x.classList.remove("abierto"); x.firstElementChild.setAttribute("aria-expanded", "false"); });
  g.classList.toggle("abierto", abrir); b.setAttribute("aria-expanded", String(abrir));
}));
document.addEventListener("click", (e) => { if (!nav.contains(e.target)) nav.querySelectorAll(".grupo").forEach((x) => x.classList.remove("abierto")); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape") nav.querySelectorAll(".grupo").forEach((x) => x.classList.remove("abierto")); });

const botonMenu = document.getElementById("abrir-menu");
botonMenu.innerHTML = `${icono("menu")}<span class="txt">Menú</span>`;
botonMenu.onclick = () => botonMenu.setAttribute("aria-expanded", String(nav.classList.toggle("abierto")));
window.addEventListener("scroll", () => document.getElementById("barra").classList.toggle("sombra", scrollY > 8), { passive: true });

// ------------------------------------------------------------------ barra superior
const iniciales = `${(usuario.nombres || "?")[0]}${(usuario.apellidos || "")[0] || ""}`.toUpperCase();
document.getElementById("derecha").insertAdjacentHTML("beforeend", `
  ${INTERNOS.includes(rol) ? `<div class="campana" id="campana">
    <button type="button" class="btn-icono" aria-label="Alertas" title="Alertas de capacidad" aria-haspopup="true" aria-expanded="false">${icono("campana")}<span class="punto" id="n-alertas" hidden></span></button>
    <div class="pop-alertas" role="dialog" aria-label="Alertas de capacidad" hidden></div></div>` : ""}
  <div class="perfil" title="${esc(usuario.correo_institucional)}">
    <span class="avatar">${esc(iniciales)}</span>
    <span><div class="nombre">${esc(usuario.nombres)} ${esc(usuario.apellidos)}</div><div class="rol">${esc(usuario.nombre_rol)}</div></span>
  </div>
  <button class="btn-icono" id="tema" type="button"></button>
  <button class="btn-icono" id="salir" aria-label="Cerrar sesión" title="Cerrar sesión">${icono("salir")}</button>`);
document.getElementById("salir").onclick = cerrarSesion;

// Modo claro u oscuro: sigue al sistema hasta que la persona elige uno con el botón (se recuerda en este navegador).
const botonTema = document.getElementById("tema");
const pintarTema = (t) => {
  document.documentElement.dataset.tema = t;
  const oscuro = t === "oscuro";
  botonTema.innerHTML = icono(oscuro ? "sol" : "luna");
  botonTema.setAttribute("aria-label", oscuro ? "Usar modo claro" : "Usar modo oscuro");
  botonTema.title = oscuro ? "Modo claro" : "Modo oscuro";
};
const temaSistema = matchMedia("(prefers-color-scheme: dark)");
const temaGuardado = () => { try { return localStorage.getItem("ecoraee.tema"); } catch { return null; } };
pintarTema(temaGuardado() || (temaSistema.matches ? "oscuro" : "claro"));
temaSistema.addEventListener("change", (e) => { if (!temaGuardado()) pintarTema(e.matches ? "oscuro" : "claro"); });
botonTema.onclick = () => {
  const t = document.documentElement.dataset.tema === "oscuro" ? "claro" : "oscuro";
  try { localStorage.setItem("ecoraee.tema", t); } catch { /* sin almacenamiento: solo esta visita */ }
  pintarTema(t);
};

// Campana: muestra las alertas abiertas en un cuadro pequeño, sin cambiar de página.
const campana = document.getElementById("campana");
if (campana) {
  const btn = campana.querySelector("button"), pop = campana.querySelector(".pop-alertas");
  const cerrar = () => { pop.hidden = true; btn.setAttribute("aria-expanded", "false"); };
  btn.addEventListener("click", async () => {
    if (!pop.hidden) return cerrar();
    pop.hidden = false; btn.setAttribute("aria-expanded", "true");
    pop.innerHTML = `<h4>Alertas de capacidad</h4><div class="vacio">Cargando…</div>`;
    try {
      const abiertas = (await api.get("/api/alertas")).filter((a) => a.estado_alerta === "Abierta");
      pop.innerHTML = `<h4>Alertas de capacidad</h4>${abiertas.length
        ? `<ul>${abiertas.slice(0, 6).map((a) => `<li><b>${esc(a.nombre_centro)}</b>${esc(a.mensaje)}<div class="muted">${fmt.fechaHora(a.fecha)}</div></li>`).join("")}</ul>`
        : `<div class="vacio">No hay alertas abiertas.</div>`}
        <div class="pie"><a class="btn suave chico" href="#/alertas">Ver todas</a></div>`;
    } catch (e) { pop.innerHTML = `<div class="vacio">${esc(e.message || "No se pudieron cargar las alertas.")}</div>`; }
  });
  document.addEventListener("click", (e) => { if (!campana.contains(e.target)) cerrar(); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") cerrar(); });
  window.addEventListener("hashchange", cerrar);
}
const busc = document.getElementById("buscador");
busc.insertAdjacentHTML("afterbegin", icono("buscar"));
busc.addEventListener("submit", (e) => {
  e.preventDefault();
  const q = document.getElementById("q").value.trim();
  if (q) location.hash = `#/dispositivos?q=${encodeURIComponent(q)}`;
});
// En pantallas angostas el buscador pasa al inicio del menú, para que siga a mano en el celular.
const pantallaAngosta = matchMedia("(max-width: 960px)");
const ubicarBuscador = () => (pantallaAngosta.matches ? nav.prepend(busc) : document.getElementById("derecha").prepend(busc));
pantallaAngosta.addEventListener("change", ubicarBuscador);
ubicarBuscador();

export async function refrescarContadores() {
  if (!PERSONAL.includes(rol)) return;
  try {
    const p = await api.get("/api/panel");
    const poner = (ruta, n) => {
      const el = document.querySelector(`[data-cuenta="${ruta}"]`);
      if (el) { el.textContent = n; el.hidden = !n; }
    };
    if (p.externo) { poner("transferencias", p.por_confirmar); return; }
    poner("solicitudes", p.solicitudes_pendientes);
    poner("movimientos", p.movimientos_abiertos);
    poner("transferencias", p.transferencias_abiertas);
    const a = document.getElementById("n-alertas");
    if (a) {
      a.textContent = p.alertas_abiertas; a.hidden = !p.alertas_abiertas;
      // El nombre que lee el lector de pantalla incluye el número visible (WCAG 2.5.3)
      a.parentElement.setAttribute("aria-label", p.alertas_abiertas ? `${p.alertas_abiertas} alertas abiertas` : "Alertas");
    }
  } catch { /* el panel mostrará el error */ }
}

// ------------------------------------------------------------------ rutas
/** Dirección inexistente o sección sin permiso: mensaje claro y un botón para volver al inicio. */
function paginaPerdida(vista, codigo, motivo) {
  document.title = "Estás perdido · EcoRAEE Cloud";
  vista.classList.remove("entra");
  vista.innerHTML = `<section class="perdido"><span class="numero">${esc(codigo)}</span><h1>Estás perdido</h1>
    <p>${esc(motivo)} Puede volver al inicio y continuar desde ahí.</p>
    <a class="btn" href="#/panel">Redirigir al inicio</a></section>`;
  void vista.offsetWidth;
  vista.classList.add("entra");
}

// Forma del esqueleto de cada pantalla (ver esqueleto() en ui.js).
const ESQ_TIPO = { panel: "inicio", dispositivos: "ficha-si-id", centros: "lista", destinos: "lista", usuarios: "lista", indicadores: "tablero", red: "red" };

async function navegar() {
  const [ruta0, id] = location.hash.replace(/^#\/?/, "").split("?")[0].split("/");
  const ruta = ruta0 || "panel";
  const params = new URLSearchParams(location.hash.split("?")[1] || "");
  const nombre = VISTAS[ruta] ? ruta : "panel";
  const item = MENU.find((m) => m[0] === nombre);
  const vista = document.getElementById("vista");
  nav.classList.remove("abierto"); botonMenu.setAttribute("aria-expanded", "false");
  nav.querySelectorAll(".grupo").forEach((g) => g.classList.remove("abierto"));
  nav.querySelectorAll("a").forEach((a) => a.classList.toggle("activo", a.dataset.ruta === nombre));
  nav.querySelectorAll(".grupo").forEach((g) => g.classList.toggle("activo", !!g.querySelector("a.activo")));
  if (!VISTAS[ruta]) return paginaPerdida(vista, "404", "La dirección que abrió no existe en EcoRAEE Cloud.");
  if (item && !puede(item[3])) return paginaPerdida(vista, "403", `Su rol (${usuario.nombre_rol}) no puede ver esta sección.`);
  vista.classList.remove("entra");
  vista.innerHTML = esqueleto(ESQ_TIPO[nombre] === "ficha-si-id" ? (id ? "ficha" : "tarjetas") : ESQ_TIPO[nombre]);
  document.title = `${item ? item[1] : "Alertas"} · EcoRAEE Cloud`;
  try {
    const mod = await VISTAS[nombre]();
    await mod.render(vista, { usuario, rol, id: id ? decodeURIComponent(id) : null, params, refrescar: navegar, refrescarContadores });
    // Todas las secciones, menos el inicio, tienen un botón para volver a la pantalla anterior.
    void vista.offsetWidth; // reinicia la animación de entrada
    vista.classList.add("entra");
    if (nombre !== "panel" && !vista.querySelector(".volver")) {
      vista.insertAdjacentHTML("afterbegin", `<button type="button" class="volver">${icono("abajo")}Volver</button>`);
      vista.querySelector(".volver").onclick = () => (history.length > 1 ? history.back() : (location.hash = "#/panel"));
    }
    decorarCabecera(vista);
    condensarTextos(vista);
  } catch (e) {
    vista.innerHTML = `<div class="aviso error">${esc(e.message || "No se pudo cargar la vista.")}</div>`;
    mostrarError(e);
  }
  vista.focus({ preventScroll: true });
}
window.addEventListener("hashchange", navegar);
// Tocar el enlace de la sección en la que ya está vuelve a cargarla (si no, el hash no cambia y no pasaría nada).
document.addEventListener("click", (e) => {
  const a = e.target.closest('a[href^="#/"]');
  if (a && !e.ctrlKey && !e.metaKey && a.getAttribute("href") === location.hash) { e.preventDefault(); navegar(); }
});
navegar();
refrescarContadores();

// Encabezado de sección con la tipografía de la portada: la última palabra del título va en cursiva dorada,
// el botón Volver entra en la banda y una palabra gigante en contorno se desliza al fondo (decorativa).
function decorarCabecera(vista) {
  const cab = vista.querySelector(":scope > .cabecera");
  const h1 = cab?.querySelector("h1");
  if (!cab || !h1 || cab.querySelector(".cab-equipo")) return;
  cab.classList.add("cab-banda");
  const migas = vista.querySelector(":scope > .migas"), volver = vista.querySelector(":scope > .volver");
  if (migas) cab.prepend(migas);
  if (volver) cab.prepend(volver);
  // Diseño: la banda azul y el título bastan; sin palabra resaltada ni texto gigante de fondo.
  cab.insertAdjacentHTML("beforeend", `<img class="cab-equipo" src="assets/img/equipo-recorte.webp" alt="" aria-hidden="true" decoding="async">`);
}

// Pantalla más limpia: los textos que solo explican (subtítulo de la banda y notas de las tarjetas) pasan a un icono (i)
// con el texto en un globo. Se dejan a la vista los que traen datos (cifras o "·").
function condensarTextos(vista) {
  const datos = (t) => /\d/.test(t) && t.includes("·");
  const cab = vista.querySelector(":scope > .cabecera .cab-equipo") ? vista.querySelector(":scope > .cabecera") : null;
  const h1 = cab?.querySelector("h1"), p = cab?.querySelector(":scope > div > p");
  if (h1 && p && p.textContent.trim() && !datos(p.textContent) && !p.querySelector("a, button")) {
    h1.insertAdjacentHTML("beforeend", ayuda(p.textContent.trim(), "info-cab")); p.remove();
  }
  vista.querySelectorAll(".tarjeta-cab > div > .sub, .tarjeta > h3 + .sub, .tarjeta-cab > div > p.muted").forEach((n) => {
    const t = n.textContent.trim();
    if (!t || /\d/.test(t) || n.querySelector("a, button, b") || n.dataset.fijo !== undefined) return;
    n.parentElement.querySelector("h3")?.insertAdjacentHTML("beforeend", ayuda(t)); n.remove();
  });
}
