// Acceso a SQL Server (paquete mssql). Una conexión del pool por petición; las transacciones usan una propia.
const sql = require("mssql");
const config = require("./config");

let pool;
function conexion() {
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

async function todos(consulta, ...params) {
  const r = (await conexion()).request();
  return (await r.query(preparar(r, consulta, params))).recordset;
}
async function uno(consulta, ...params) { return (await todos(consulta, ...params))[0] || null; }

// Todo o nada: ejecuta fn(tx) dentro de una transacción; fn recibe { uno, ejecutar } ligados a ella.
async function transaccion(fn) {
  const tx = new sql.Transaction(await conexion());
  await tx.begin();
  const q = async (consulta, params) => { const r = new sql.Request(tx); return (await r.query(preparar(r, consulta, params))).recordset; };
  try {
    const resultado = await fn({ uno: async (c, ...p) => (await q(c, p))[0] || null, ejecutar: (c, ...p) => q(c, p) });
    await tx.commit();
    return resultado;
  } catch (e) { try { await tx.rollback(); } catch { /* ya revertida */ } throw e; }
}

// Mismo cálculo que siguiente_id de Python: mayor número existente + 1, con bloqueo para no repetir.
async function siguienteId(t, tabla, columna, prefijo, ancho = 3) {
  const f = await t.uno(`SELECT MAX(TRY_CAST(SUBSTRING(${columna}, ?, 20) AS INT)) AS n FROM ${tabla} WITH (UPDLOCK, HOLDLOCK) WHERE ${columna} LIKE ?`,
    prefijo.length + 1, `${prefijo}%`);
  return prefijo + String((f.n || 0) + 1).padStart(ancho, "0");
}

module.exports = { todos, uno, transaccion, siguienteId, conexion, sql };
