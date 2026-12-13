// Pruebas de las reglas que no necesitan base de datos. El resto del contrato lo cubren las pruebas de Python contra este servicio
// (ECORAEE_URL=http://localhost:8000 pytest tests/test_integracion.py tests/test_matriz_acceso.py con ALTERNOS=evidencias).
const test = require("node:test");
const assert = require("node:assert/strict");

process.env.JWT_SECRET = "x";
const { puedeVerEvidencia, traducirSql } = require("./app");

const ev = (o) => ({ id_usuario_carga: "U-9", nivel_acceso: "Interno", org_destino: "ORG-REC", ...o });

test("RN-07: restringida solo para COO y quien la subió", () => {
  const r = ev({ nivel_acceso: "Restringido" });
  assert.equal(puedeVerEvidencia(r, { id_usuario: "U-1", id_rol: "OPE" }), false);
  assert.equal(puedeVerEvidencia(r, { id_usuario: "U-1", id_rol: "COO" }), true);
  assert.equal(puedeVerEvidencia(r, { id_usuario: "U-9", id_rol: "OPE" }), true);
});
test("RNF-10: una entidad externa solo ve lo de su organización y no lo restringido", () => {
  assert.equal(puedeVerEvidencia(ev({}), { id_usuario: "U-1", id_rol: "REA", id_organizacion: "ORG-REC" }), true);
  assert.equal(puedeVerEvidencia(ev({}), { id_usuario: "U-1", id_rol: "REA", id_organizacion: "ORG-TAL" }), false);
  assert.equal(puedeVerEvidencia(ev({ nivel_acceso: "Restringido" }), { id_usuario: "U-1", id_rol: "REA", id_organizacion: "ORG-REC" }), false);
});
test("errores de SQL Server se traducen igual que en Python", () => {
  assert.deepEqual(traducirSql({ number: 2627, message: "x" }), [409, "Ya existe un registro con ese valor (dato duplicado)."]);
  assert.equal(traducirSql({ number: 50005, message: "regla" })[0], 409);
  assert.equal(traducirSql({ number: 547, message: "FOREIGN KEY" })[0], 400);
  assert.equal(traducirSql({ number: 1, message: "otro" }), null);
});
