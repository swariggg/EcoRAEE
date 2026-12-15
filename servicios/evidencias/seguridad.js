// Sesión y roles: misma regla que ecoraee_comun.seguridad (JWT HS256 con el secreto compartido, usuario activo en la base).
const jwt = require("jsonwebtoken");
const config = require("./config");
const db = require("./db");

const EXTERNOS = ["REA", "BEN"];
const OPERAN = ["OPE", "TEC", "COO", "REA", "BEN"];
const SUBEN = ["OPE", "TEC", "COO", "REA", "BEN"];       // el administrador no opera, por eso no sube evidencias

class ErrorHttp extends Error {
  constructor(estado, detalle, extra = {}) { super(detalle); this.estado = estado; this.detalle = detalle; this.extra = extra; }
}

const SQL_SESION = `SELECT u.id_usuario, u.id_rol, r.nombre_rol, u.nombres, u.apellidos, u.correo_institucional, u.id_organizacion, u.activo
FROM usuario u JOIN rol r ON r.id_rol = u.id_rol WHERE u.id_usuario = ?`;

async function usuarioActual(req) {
  const m = /^Bearer (.+)$/i.exec(req.headers.authorization || "");
  if (!m) throw new ErrorHttp(401, "Debe iniciar sesión.");
  let datos;
  try { datos = jwt.verify(m[1], config.JWT_SECRET, { algorithms: ["HS256"] }); }
  catch (e) { throw new ErrorHttp(401, e.name === "TokenExpiredError" ? "La sesión expiró. Inicie sesión de nuevo." : "Token inválido."); }
  const u = await db.uno(SQL_SESION, datos.sub);
  if (!u || !u.activo) throw new ErrorHttp(401, "El usuario no existe o está inactivo.");
  return u;
}

async function requiere(req, roles) {
  const u = await usuarioActual(req);
  if (!roles.includes(u.id_rol)) throw new ErrorHttp(403, "Su rol no tiene permiso para esta acción.");
  return u;
}

// RN-07 y RNF-10: igual que puede_ver_evidencia de Python.
function puedeVerEvidencia(ev, u) {
  if (ev.id_usuario_carga === u.id_usuario) return true;
  if (EXTERNOS.includes(u.id_rol)) return ev.org_destino === u.id_organizacion && ev.nivel_acceso === "Interno";
  return ev.nivel_acceso === "Interno" || u.id_rol === "COO";
}

// Igual que es_foto_publica de Python: la foto del equipo (JPG o PNG, nivel Interno) la ve todo el que ve el equipo
// (recomendación del docente). Actas, certificados y lo Restringido siguen con RN-07.
function esFotoPublica(ev) {
  return /\.(jpe?g|png)$/i.test(ev.url_s3 || "") && ev.nivel_acceso === "Interno";
}

module.exports = { EXTERNOS, OPERAN, SUBEN, ErrorHttp, requiere, usuarioActual, puedeVerEvidencia, esFotoPublica };
