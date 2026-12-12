// Inicio: portada con carrusel de fondo, cifras del rol que se animan al verse, accesos rápidos y actividad reciente.
import { api } from "../api.js?v=20261212a";
import { icono } from "../ilustraciones.js?v=20261212a";
import { esc, estado, fmt, tabla } from "../ui.js?v=20261212a";
import { activarPortada, portadaHtml } from "../historia.js?v=20261212a";

// Botones de la portada según lo que cada rol hace más seguido.
const PORTADA = {
  GEN: [["#/solicitudes?nueva=1", "Nueva solicitud"], ["#/dispositivos", "Mis equipos", "suave"]],
  OPE: [["#/solicitudes?estado=Pendiente", "Recibir solicitudes"], ["#/solicitudes?nueva=1", "Registrar para un generador", "suave"]],
  TEC: [["#/evaluaciones", "Evaluar equipos"], ["#/dispositivos", "Ver equipos", "suave"]],
  COO: [["#/transferencias", "Asignar destinos"], ["#/red", "Red y flujo máximo", "suave"]],
  REA: [["#/transferencias", "Confirmar o tratar equipos"], ["#/evidencias", "Subir evidencia", "suave"]],
  BEN: [["#/transferencias", "Confirmar equipos recibidos"], ["#/evidencias", "Subir evidencia", "suave"]],
  ADM: [["#/usuarios", "Gestionar usuarios"], ["#/centros", "Ver centros", "suave"]],
};

// Accesos rápidos: [ruta, ícono, título, subtítulo]. Solo rutas que el rol puede abrir.
const ATAJOS = {
  GEN: [["#/solicitudes?nueva=1", "mas", "Nueva solicitud", "Registrar equipos en desuso"], ["#/solicitudes", "solicitud", "Mis solicitudes", "Ver en qué va cada una"],
    ["#/dispositivos", "dispositivo", "Mis equipos", "Trazabilidad de lo entregado"], ["#/dispositivos?estado=Cerrado", "check", "Con destino final", "Equipos ya cerrados"]],
  OPE: [["#/solicitudes?estado=Pendiente", "solicitud", "Recibir solicitudes", "Equipos que llegan al centro"], ["#/solicitudes?nueva=1", "mas", "Registro asistido", "A nombre de un generador"],
    ["#/movimientos", "movimiento", "Movimientos", "Confirmar llegadas"], ["#/evidencias", "evidencia", "Evidencias", "Fotos y actas"]],
  TEC: [["#/evaluaciones", "evaluacion", "Evaluar equipos", "Diagnóstico y clasificación"], ["#/dispositivos?estado=Recolectado", "dispositivo", "Por evaluar", "Equipos recolectados"],
    ["#/evidencias", "evidencia", "Evidencias", "Subir fotos del diagnóstico"], ["#/catalogos", "catalogo", "Catálogos", "Categorías y clasificaciones"]],
  COO: [["#/transferencias", "transferencia", "Asignar destinos", "Salida a talleres y fundaciones"], ["#/movimientos", "movimiento", "Movimientos", "Entre centros de acopio"],
    ["#/red", "red", "Red y flujo máximo", "Escenarios y cuello de botella"], ["#/alertas", "alerta", "Alertas", "Centros casi llenos"]],
  REA: [["#/transferencias", "transferencia", "Destinos asignados", "Confirmar y registrar tratamiento"], ["#/evidencias", "evidencia", "Subir evidencia", "Actas y certificados"],
    ["#/dispositivos", "dispositivo", "Equipos asignados", "Lo que recibe su organización"]],
  BEN: [["#/transferencias", "transferencia", "Destinos asignados", "Confirmar lo que recibe"], ["#/evidencias", "evidencia", "Subir evidencia", "Actas de entrega"],
    ["#/dispositivos", "dispositivo", "Equipos asignados", "Lo que recibe su organización"]],
  ADM: [["#/usuarios", "usuarios", "Usuarios y roles", "Altas, bajas y permisos"], ["#/centros", "centro", "Centros", "Capacidad y ocupación"],
    ["#/catalogos", "catalogo", "Catálogos", "Listas de los formularios"], ["#/auditoria", "auditoria", "Auditoría", "Quién cambió qué"]],
};

// Cifra animada: el número sube desde 0, la barra se llena y el ícono de fondo flota (salvo con movimiento reducido).
// pct (0-100) dibuja una barra de avance; se omite cuando la cifra no es una proporción.
const cifra = ({ valor, dec = 0, unidad = "", texto, enlace = "", ic = "dispositivo", pct = null, barra = "" }) => {
  const tag = enlace ? "a" : "div";
  const p = pct == null || !isFinite(pct) ? null : Math.max(0, Math.min(100, pct));
  return `<${tag} class="cifra"${enlace ? ` href="${enlace}"` : ""}>
    <span class="cifra-ic">${icono(ic)}</span>
    <span class="cifra-fondo" aria-hidden="true">${icono(ic)}</span>
    <span class="val"><span data-contar="${Number(valor) || 0}" data-dec="${dec}">${fmt.num(Number(valor) || 0, dec)}</span>${unidad ? `<small>${unidad}</small>` : ""}</span>
    <span class="pie">${texto}</span>
    ${p == null ? "" : `<span class="cifra-barra" aria-hidden="true"><i style="--p:${p.toFixed(1)}%"></i></span><span class="cifra-nota">${esc(barra)}</span>`}
  </${tag}>`;
};
const pctDe = (a, b) => (Number(b) > 0 ? (Number(a) / Number(b)) * 100 : 0);

export async function render(v, { rol }) {
  const p = await api.get("/api/panel");
  const gen = rol === "GEN";
  const adm = rol === "ADM";
  const resumen = (lista = []) => ({ n: lista.reduce((a, f) => a + f.n, 0), kg: lista.reduce((a, f) => a + Number(f.kg || 0), 0),
    cerrados: lista.find((f) => f.estado_actual === "Cerrado")?.n || 0 });

  let fotos, cifras;
  if (gen) {
    const e = resumen(p.por_estado);
    fotos = [{ palabra: "Entregar", valor: e.n, unidad: "equipos" }, { palabra: "Recuperar", valor: e.kg, dec: 1, unidad: "kg" }, { palabra: "Cerrar", valor: e.cerrados, unidad: "con destino" }];
    cifras = [cifra({ valor: p.solicitudes, texto: "solicitudes registradas", enlace: "#/solicitudes", ic: "solicitud" }),
      cifra({ valor: e.n, texto: "equipos entregados por usted", enlace: "#/dispositivos", ic: "dispositivo" }),
      cifra({ valor: e.kg, dec: 1, unidad: "kg", texto: "que no fueron a la basura", ic: "peso" }),
      cifra({ valor: e.cerrados, texto: "equipos con destino final", enlace: "#/dispositivos?estado=Cerrado", ic: "check", pct: pctDe(e.cerrados, e.n), barra: `${fmt.num(pctDe(e.cerrados, e.n), 0)} % de sus equipos` })];
  } else if (p.externo) {
    const e = resumen(p.por_estado);
    fotos = [{ palabra: "Recibir", valor: e.n, unidad: "equipos" }, { palabra: "Confirmar", valor: p.por_confirmar, unidad: "pendientes" }, { palabra: "Renovar", valor: e.kg, dec: 1, unidad: "kg" }];
    cifras = [cifra({ valor: p.por_confirmar, texto: "equipos esperan que confirme la recepción", enlace: "#/transferencias", ic: "transferencia" }),
      rol === "REA" ? cifra({ valor: p.por_tratar, texto: "equipos esperan su tratamiento", enlace: "#/transferencias", ic: "reciclar" })
        : cifra({ valor: e.cerrados, texto: "entregas ya cerradas", ic: "check", pct: pctDe(e.cerrados, e.n), barra: `${fmt.num(pctDe(e.cerrados, e.n), 0)} % de lo asignado` }),
      cifra({ valor: e.n, texto: "equipos asignados a su organización", enlace: "#/dispositivos", ic: "dispositivo" }),
      cifra({ valor: e.kg, dec: 1, unidad: "kg", texto: "recibidos por su organización", ic: "peso" })];
  } else {
    fotos = [{ palabra: "Registrar", valor: p.total_dispositivos, unidad: "equipos" }, { palabra: "Recuperar", valor: p.kg_recuperados, dec: 1, unidad: "kg" },
      { palabra: "Trazar", valor: p.trazabilidad_pct, unidad: "% cerrados" }];
    cifras = [cifra({ valor: p.total_dispositivos, texto: "equipos registrados", enlace: "#/dispositivos", ic: "dispositivo",
        pct: pctDe(p.en_inventario, p.total_dispositivos), barra: `${p.en_inventario} hoy en un centro de acopio` }),
      cifra({ valor: p.kg_recuperados, dec: 1, unidad: "kg", texto: "reutilizados o valorizados", ic: "reciclar",
        pct: pctDe(p.kg_recuperados, p.kg_totales), barra: `de ${fmt.kg(p.kg_totales)} registrados` }),
      cifra({ valor: p.capacidad_usada_pct, unidad: "%", texto: "de la capacidad de los centros", enlace: rol === "COO" || rol === "OPE" ? "#/alertas" : "#/centros", ic: "centro",
        pct: p.capacidad_usada_pct, barra: `${p.alertas_abiertas} alerta${p.alertas_abiertas === 1 ? "" : "s"} abierta${p.alertas_abiertas === 1 ? "" : "s"}` }),
      adm ? cifra({ valor: p.trazabilidad_pct, unidad: "%", texto: "de los equipos con ciclo cerrado", ic: "check", pct: p.trazabilidad_pct, barra: "trazabilidad completa" })
        : cifra({ valor: p.solicitudes_pendientes, texto: "solicitudes esperan ser recibidas", enlace: ["OPE", "COO"].includes(rol) ? "#/solicitudes?estado=Pendiente" : "", ic: "solicitud" })];
  }

  const atajos = (ATAJOS[rol] || []).map(([h, ic, t, s], i) =>
    `<a class="atajo" href="${h}" style="--i:${i}"><span class="ic">${icono(ic)}</span><span><b>${esc(t)}</b></span><span class="sub">${esc(s)}</span></a>`).join("");
  const actividad = p.ultimos_cambios ? `<section>
      <div class="seccion-t"><h2>Últimos cambios de estado</h2><a class="btn texto" href="#/dispositivos">Ver equipos</a></div>
      ${tabla(p.ultimos_cambios, [
        { t: "Equipo", v: (f) => `<a href="#/dispositivos/${esc(f.id_dispositivo)}"><b>${esc(f.id_dispositivo)}</b></a>` },
        { t: "Nuevo estado", v: (f) => estado(f.estado_nuevo) },
        { t: "Responsable", v: (f) => esc(f.responsable) }, { t: "Fecha", v: (f) => fmt.fechaHora(f.fecha_cambio), clase: "nowrap" }])}
    </section>` : `<section>
      <div class="seccion-t"><h2>Por qué importa</h2></div>
      <p class="muted" style="max-width:60ch">EcoRAEE registra, evalúa y asigna un destino a los equipos en desuso de la universidad, con evidencia en cada paso del camino.
        Cada equipo que entra aquí no termina en la basura.</p>
    </section>`;

  v.innerHTML = `${portadaHtml({ cifras: fotos, acciones: (PORTADA[rol] || PORTADA.ADM).map(([href, texto, clase]) => ({ href, texto, clase })) })}
    <div class="cinta" aria-hidden="true"><div>${Array(16).fill("<span>Cada equipo cuenta</span>").join("")}</div></div>
    <section class="bloque-cifras" aria-labelledby="t-cifras">
      <div class="seccion-t"><h2 id="t-cifras">${gen ? "Su aporte" : p.externo ? "Su organización" : "El sistema hoy"}</h2></div>
      <div class="cifras">${cifras.map((c, i) => c.replace('class="cifra"', `style="--i:${i}" class="cifra"`)).join("")}</div>
    </section>
    <div class="inicio-dos">
      <section><div class="seccion-t"><h2>Accesos rápidos</h2></div><div class="atajos escalon">${atajos}</div></section>
      ${actividad}
    </div>`;
  activarPortada(v);
  contar(v);
}

// Animación al verse: cada número sube desde 0 con desaceleración y cada tarjeta entra escalonada (las de la portada
// empiezan al cargar). Con "reducir movimiento" se muestran los valores finales sin animar.
function contar(raiz) {
  const final = (el) => fmt.num(Number(el.dataset.contar), Number(el.dataset.dec));
  const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches || !("IntersectionObserver" in window);
  if (quieto) { raiz.querySelectorAll("[data-contar]").forEach((el) => { el.textContent = final(el); }); raiz.querySelectorAll(".cifra").forEach((c) => c.classList.add("vista")); return; }
  const correr = (el, retraso) => {
    const dur = 1500, t0 = performance.now() + retraso;
    const paso = (t) => {
      const k = Math.max(0, Math.min(1, (t - t0) / dur)), e = 1 - (1 - k) ** 4;
      el.textContent = fmt.num(Number(el.dataset.contar) * e, Number(el.dataset.dec));
      if (k < 1 && raiz.isConnected) requestAnimationFrame(paso); else el.textContent = final(el);
    };
    requestAnimationFrame(paso);
  };
  const io = new IntersectionObserver((entradas) => entradas.forEach((en) => {
    if (!en.isIntersecting) return;
    io.unobserve(en.target);
    en.target.classList.add("vista");
    en.target.querySelectorAll("[data-contar]").forEach((el) => correr(el, Number(en.target.style.getPropertyValue("--i") || 0) * 120));
  }), { threshold: 0.35 });
  raiz.querySelectorAll(".cifra, .ph").forEach((el) => io.observe(el));
}
