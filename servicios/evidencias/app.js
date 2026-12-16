// Servicio de evidencias: mismas rutas, reglas y mensajes que backend/app/routers/evidencias.py.
const crypto = require("node:crypto");
const Fastify = require("fastify");
const config = require("./config");
const db = require("./db");
const almacen = require("./almacen");
const { EXTERNOS, OPERAN, SUBEN, ErrorHttp, requiere, usuarioActual, puedeVerEvidencia, esFotoPublica } = require("./seguridad");

const FIRMAS = [[Buffer.from([0xff, 0xd8, 0xff]), "image/jpeg"], [Buffer.from([0x89, 0x50, 0x4e, 0x47]), "image/png"], [Buffer.from("%PDF"), "application/pdf"]];
const MAX = config.MAX_MB * 1024 * 1024;

const SQL_EVI = `SELECT ev.id_evidencia, ev.id_transferencia, ev.id_evaluacion, ev.id_movimiento, ev.tipo_documento,
       ev.nivel_acceso, ev.fecha_carga, ev.hash_sha256, ev.url_s3, ev.id_usuario_carga,
       CONCAT(u.nombres, ' ', u.apellidos) AS cargado_por,
       COALESCE(t.id_dispositivo, e.id_dispositivo, m.id_dispositivo) AS id_dispositivo,
       de.id_organizacion AS org_destino
FROM evidencia ev JOIN usuario u ON u.id_usuario = ev.id_usuario_carga
LEFT JOIN transferencia t ON t.id_transferencia = ev.id_transferencia
LEFT JOIN evaluacion e ON e.id_evaluacion = ev.id_evaluacion
LEFT JOIN movimiento m ON m.id_movimiento = ev.id_movimiento
LEFT JOIN destino de ON de.id_destino = t.id_destino`;

// Misma regla que la ficha del equipo: GEN solo los que entregó, REA/BEN solo los asignados a su organización.
async function veElEquipo(idDispositivo, u) {
  if (u.id_rol === "GEN") {
    return !!(await db.uno(`SELECT 1 AS x FROM dispositivo d JOIN lote l ON l.id_lote = d.id_lote
      JOIN solicitud s ON s.id_solicitud = l.id_solicitud WHERE d.id_dispositivo = ? AND s.id_usuario_generador = ?`, idDispositivo, u.id_usuario));
  }
  if (EXTERNOS.includes(u.id_rol)) {
    return !!(await db.uno(`SELECT 1 AS x FROM transferencia tx JOIN destino dx ON dx.id_destino = tx.id_destino
      WHERE tx.id_dispositivo = ? AND dx.id_organizacion = ?`, idDispositivo, u.id_organizacion));
  }
  return true;
}

// Igual que traducir_error_sql de Python (solo los casos que esta tabla puede producir).
function traducirPg(e) {
  if (e.code === "P0001") { e.number = Number(e.detail) || undefined; return [409, e.message]; }   // regla(codigo, mensaje) en PostgreSQL
  if (e.code === "23505") { e.number = 2627; return [409, "Ya existe un registro con ese valor (dato duplicado)."]; }
  if (e.code === "23514" && e.constraint === "chk_evidencia_origen") { e.number = 547; return [409, "La evidencia debe respaldar exactamente una operación."]; }
  if (e.code === "23503") { e.number = 547; return [400, "Uno de los datos hace referencia a un registro que no existe."]; }
  if (["ECONNREFUSED", "ENOTFOUND", "ETIMEDOUT", "ECONNRESET", "57P01", "08006", "08001"].includes(e.code) || /timeout exceeded when trying to connect/.test(e.message || ""))
    return [503, "No se pudo conectar con la base de datos. Revise que el servicio esté encendido."];
  return null;
}

function traducirSql(e) {
  if (config.DB_ENGINE === "postgres") return traducirPg(e);
  const n = e.number ?? e.originalError?.info?.number;
  if (n && n >= 50000 && n < 51000) return [409, e.message];
  if (n === 2627 || n === 2601) return [409, "Ya existe un registro con ese valor (dato duplicado)."];
  if (n === 547 && /chk_evidencia_origen/.test(e.message)) return [409, "La evidencia debe respaldar exactamente una operación."];
  if (n === 547 && /FOREIGN KEY/.test(e.message)) return [400, "Uno de los datos hace referencia a un registro que no existe."];
  if (["ESOCKET", "ELOGIN", "ETIMEOUT", "ECONNCLOSED"].includes(e.code)) return [503, "No se pudo conectar con SQL Server. Revise que el servicio esté encendido."];
  return null;
}

// Las fechas salen como las de Python: ISO sin zona.
const sinZona = (f) => (f instanceof Date ? f.toISOString().replace("Z", "").replace(/\.000$/, "") : f);
const fila = (f) => ({ ...f, fecha_carga: sinZona(f.fecha_carga) });

function construir() {
  const app = Fastify({ bodyLimit: MAX + 1024 * 1024, logger: false });
  app.register(require("@fastify/multipart"), { limits: { fileSize: MAX + 1, files: 1, fields: 10 } });

  app.addHook("onRequest", async (req, rep) => { req.t0 = process.hrtime.bigint(); });
  app.addHook("onSend", async (req, rep) => {
    rep.header("Server-Timing", `app;dur=${Number(process.hrtime.bigint() - req.t0) / 1e6 | 0}`);
  });
  // Rechaza por Content-Length las subidas muy grandes sin recibirlas completas.
  app.addHook("onRequest", async (req, rep) => {
    const largo = req.headers["content-length"];
    if (req.method === "POST" && req.url === "/api/evidencias" && largo && Number(largo) > MAX + 1024 * 1024) {
      throw new ErrorHttp(413, `El archivo supera ${config.MAX_MB} MB.`);
    }
  });

  app.setErrorHandler((e, req, rep) => {
    if (e instanceof ErrorHttp) {
      const cab = e.estado === 401 ? { "WWW-Authenticate": "Bearer" } : {};
      return rep.code(e.estado).headers(cab).send({ detalle: e.detalle, ...e.extra });
    }
    const t = traducirSql(e);
    if (t) return rep.code(t[0]).send({ detalle: t[1], codigo: e.number ?? null });
    if (e.code === "FST_REQ_FILE_TOO_LARGE" || e.code === "FST_ERR_CTP_BODY_TOO_LARGE") return rep.code(413).send({ detalle: `El archivo supera ${config.MAX_MB} MB.` });
    console.error("Error no controlado", e);
    return rep.code(500).send({ detalle: "Error interno del servidor." });
  });
  app.setNotFoundHandler((req, rep) => rep.code(404).send({ detalle: "Not Found" }));

  app.get("/api/health", async () => { await db.uno("SELECT 1 AS x"); return { estado: "ok" }; });
  app.get("/api/health/detalle", async (req) => {
    await requiere(req, ["ADM"]);
    const f = await db.uno("SELECT DB_NAME() AS base, @@VERSION AS version");
    return { estado: "ok", base: f.base, driver: "tedious (Node.js)", sql_server: f.version.split("\n")[0] };
  });

  app.get("/api/evidencias", async (req) => {
    const u = await requiere(req, OPERAN);
    const filas = await db.todos(`${SQL_EVI} ORDER BY ev.fecha_carga DESC`);
    return filas.filter((f) => puedeVerEvidencia(f, u))
      .map((f) => ({ ...fila(f), archivo_local: almacen.tieneArchivo(f.url_s3), url_s3: null, org_destino: null }));
  });

  app.post("/api/evidencias", async (req, rep) => {
    const u = await requiere(req, SUBEN);
    const campos = {};
    let archivo = null;
    for await (const parte of req.isMultipart() ? req.parts() : []) {
      if (parte.type === "file") archivo = { datos: await parte.toBuffer(), truncado: parte.file.truncated };
      else campos[parte.fieldname] = parte.value;
    }
    // Validación del formulario (422 con la misma forma que la API de Python).
    const errores = [];
    if (!archivo) errores.push({ campo: "archivo", mensaje: "Field required" });
    const tipoDoc = campos.tipo_documento;
    if (tipoDoc === undefined) errores.push({ campo: "tipo_documento", mensaje: "Field required" });
    else if (tipoDoc.length < 3 || tipoDoc.length > 50) errores.push({ campo: "tipo_documento", mensaje: "String should have between 3 and 50 characters" });
    const nivel = campos.nivel_acceso || "Interno";
    if (!["Interno", "Restringido"].includes(nivel)) errores.push({ campo: "nivel_acceso", mensaje: "Input should be 'Interno' or 'Restringido'" });
    if (errores.length) throw new ErrorHttp(422, "Datos inválidos.", { campos: errores });

    const { id_transferencia = null, id_evaluacion = null, id_movimiento = null } = campos;
    const origen = [id_transferencia, id_evaluacion, id_movimiento].filter(Boolean);
    if (origen.length !== 1) throw new ErrorHttp(422, "La evidencia debe respaldar exactamente una operación (transferencia, evaluación o movimiento).");
    if (EXTERNOS.includes(u.id_rol)) {
      const t = id_transferencia && await db.uno(`SELECT de.id_organizacion FROM transferencia t JOIN destino de ON de.id_destino = t.id_destino WHERE t.id_transferencia = ?`, id_transferencia);
      if (!t || t.id_organizacion !== u.id_organizacion) throw new ErrorHttp(403, "Solo puede subir evidencias de las entregas a su organización.");
    }
    if (archivo.truncado || archivo.datos.length > MAX) throw new ErrorHttp(413, `El archivo supera ${config.MAX_MB} MB.`);
    if (!archivo.datos.length) throw new ErrorHttp(422, "El archivo está vacío.");
    const tipo = (FIRMAS.find(([firma]) => archivo.datos.subarray(0, firma.length).equals(firma)) || [])[1];
    if (!tipo) throw new ErrorHttp(415, "Solo se aceptan imágenes JPG, PNG o documentos PDF.");
    const sha = crypto.createHash("sha256").update(archivo.datos).digest("hex");
    if (await db.uno("SELECT 1 AS x FROM evidencia WHERE hash_sha256 = ?", sha)) throw new ErrorHttp(409, "Ese archivo ya fue cargado como evidencia.");

    const nombre = `${crypto.randomUUID().replaceAll("-", "")}${config.TIPOS[tipo]}`;
    // Todo o nada: si la base o el almacenamiento fallan, no queda ni la fila ni el archivo.
    const nuevo = await db.transaccion(async (t) => {
      const id = await db.siguienteId(t, "evidencia", "id_evidencia", "EVI-", 4);
      await t.ejecutar(`INSERT INTO evidencia (id_evidencia, id_transferencia, id_evaluacion, id_movimiento, id_usuario_carga, url_s3, hash_sha256, tipo_documento, nivel_acceso)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`, id, id_transferencia, id_evaluacion, id_movimiento, u.id_usuario, almacen.rutaPara(nombre), sha, tipoDoc.trim(), nivel);
      await almacen.guardar(nombre, archivo.datos, tipo);
      return id;
    });
    return rep.code(201).send(fila(await db.uno(`${SQL_EVI} WHERE ev.id_evidencia = ?`, nuevo)));
  });

  app.get("/api/evidencias/:id/archivo", async (req, rep) => {
    const u = await usuarioActual(req);
    const ev = await db.uno(`${SQL_EVI} WHERE ev.id_evidencia = ?`, req.params.id);
    if (!ev) throw new ErrorHttp(404, "Evidencia no encontrada.");
    // La foto del equipo (Interno) la ve todo el que ve el equipo; el resto sigue RN-07 (igual que el router de Python).
    const foto = esFotoPublica(ev) && await veElEquipo(ev.id_dispositivo, u);
    if (!foto) {
      if (!OPERAN.includes(u.id_rol)) throw new ErrorHttp(403, "Su rol no tiene permiso para esta acción.");
      if (!puedeVerEvidencia(ev, u)) throw new ErrorHttp(403, "RN-07: evidencia restringida.");
    }
    if (!almacen.tieneArchivo(ev.url_s3)) throw new ErrorHttp(404, "Esta evidencia es un dato de ejemplo y no tiene archivo cargado.");
    const a = await almacen.leer(ev.url_s3);
    if (!a) throw new ErrorHttp(404, "No se encontró el archivo.");
    const tipo = Object.entries(config.TIPOS).find(([, e]) => e === a.ext)?.[0] || "application/octet-stream";
    return rep.header("Content-Type", tipo).header("Content-Disposition", `attachment; filename="${req.params.id}${a.ext}"`).send(a.datos);
  });

  return app;
}

module.exports = { construir, puedeVerEvidencia, traducirSql };
