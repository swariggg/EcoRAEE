// Acceso a la base de datos con el mismo motor que la API de Python (variable DB_ENGINE):
//   sqlserver  paquete mssql (local)        postgres  paquete pg (AWS, Amazon RDS)
// Las consultas se escriben una sola vez, con "?" como marcador, igual que en Python.
const config = require("./config");

const POSTGRES = config.DB_ENGINE === "postgres";
let pool;

// ------------------------------------------------------------------ PostgreSQL
const BOOLEANOS = "(?:\\w+\\.)?(?:activo|en_corte_minimo|cierra_trazabilidad)";

// Mismas traducciones que ecoraee_comun.db._traducir.
function traducir(consulta) {
  let i = 0;
  return consulta
    .replace(/\?/g, () => `$${++i}`)
    .replace(/\bISNULL\(/gi, "COALESCE(")
    .replace(/\bLEN\(/gi, "LENGTH(")
    .replace(/\bLIKE\b/gi, "ILIKE")
    .replace(new RegExp(`(${BOOLEANOS})\\s*=\\s*1\\b`, "gi"), "$1 = TRUE")
    .replace(new RegExp(`(${BOOLEANOS})\\s*=\\s*0\\b`, "gi"), "$1 = FALSE")
    .replace(/\bDB_NAME\(\)/gi, "current_database()")
    .replace("@@VERSION", "version()");
}

function conexionPG() {
  if (!pool) {
    const { Pool, types } = require("pg");
    types.setTypeParser(1114, (v) => new Date(`${v.replace(" ", "T")}Z`));   // timestamp: misma hora que devuelve SQL Server
    types.setTypeParser(1700, (v) => Number(v));                              // numeric como número, no como texto
    types.setTypeParser(20, (v) => Number(v));                                // bigint (COUNT)
    pool = new Pool({
      host: config.DB_SERVER, port: config.DB_PORT, database: config.DB_NAME, user: config.DB_USER, password: config.DB_PASSWORD,
      ssl: ["require", "verify-full"].includes(config.DB_SSLMODE) ? { rejectUnauthorized: false } : false,
      max: 10, connectionTimeoutMillis: 10000, statement_timeout: 30000,
    });
  }
  return pool;
}

// ------------------------------------------------------------------ SQL Server
let sql;
function conexion() {
  if (POSTGRES) return conexionPG();
  sql ||= require("mssql");
  if (!config.DB_USER) throw new Error("Falta DB_USER: este servicio entra a SQL Server con usuario y contraseña, no con Windows.");
  pool ||= new sql.ConnectionPool({
    server: config.DB_SERVER, port: config.DB_PORT, database: config.DB_NAME, user: config.DB_USER, password: config.DB_PASSWORD,
    options: { encrypt: true, trustServerCertificate: true }, pool: { max: 10 }, connectionTimeout: 10000, requestTimeout: 30000,
  }).connect();
  return pool;
}

// Parámetros posicionales como en la API de Python: "WHERE x = ?" -> @p0
function preparar(request, consulta, params) {
  let i = 0;
  const texto = consulta.replace(/\?/g, () => `@p${i++}`);
  params.forEach((v, k) => request.input(`p${k}`, v === undefined ? null : v));
  return texto;
}

async function ejecutarPG(cliente, consulta, params) {
  const r = await cliente.query(traducir(consulta), params.map((v) => (v === undefined ? null : v)));
  return r.rows;
}

async function todos(consulta, ...params) {
  if (POSTGRES) return ejecutarPG(conexion(), consulta, params);
  const r = (await conexion()).request();
  return (await r.query(preparar(r, consulta, params))).recordset;
}
async function uno(consulta, ...params) { return (await todos(consulta, ...params))[0] || null; }

// Todo o nada: ejecuta fn(tx) dentro de una transacción; fn recibe { uno, ejecutar } ligados a ella.
async function transaccion(fn) {
  if (POSTGRES) {
    const cliente = await conexion().connect();
    const q = (consulta, params) => ejecutarPG(cliente, consulta, params);
    try {
      await cliente.query("BEGIN");
      const resultado = await fn({ uno: async (c, ...p) => (await q(c, p))[0] || null, ejecutar: (c, ...p) => q(c, p) });
      await cliente.query("COMMIT");
      return resultado;
    } catch (e) { try { await cliente.query("ROLLBACK"); } catch { /* ya revertida */ } throw e; }
    finally { cliente.release(); }
  }
  sql ||= require("mssql");
  const tx = new sql.Transaction(await conexion());
  await tx.begin();
  const q = async (consulta, params) => { const r = new sql.Request(tx); return (await r.query(preparar(r, consulta, params))).recordset; };
  try {
    const resultado = await fn({ uno: async (c, ...p) => (await q(c, p))[0] || null, ejecutar: (c, ...p) => q(c, p) });
    await tx.commit();
    return resultado;
  } catch (e) { try { await tx.rollback(); } catch { /* ya revertida */ } throw e; }
}

// Mismo cálculo que siguiente_id de Python: mayor número existente + 1.
async function siguienteId(t, tabla, columna, prefijo, ancho = 3) {
  const f = POSTGRES
    ? await t.uno(`SELECT MAX(CAST(SUBSTRING(${columna} FROM CAST(? AS INT)) AS INT)) AS n FROM ${tabla} WHERE ${columna} ~ ?`,
      prefijo.length + 1, `^${prefijo.replace(/[.*+?^${}()|[\]\\-]/g, "\\$&")}[0-9]+$`)
    : await t.uno(`SELECT MAX(TRY_CAST(SUBSTRING(${columna}, ?, 20) AS INT)) AS n FROM ${tabla} WITH (UPDLOCK, HOLDLOCK) WHERE ${columna} LIKE ?`,
      prefijo.length + 1, `${prefijo}%`);
  return prefijo + String((f.n || 0) + 1).padStart(ancho, "0");
}

module.exports = { todos, uno, transaccion, siguienteId, conexion, get sql() { return sql; } };
