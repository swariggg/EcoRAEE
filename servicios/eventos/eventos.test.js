const test = require("node:test");
const assert = require("node:assert");
const { leerEvento, aviso } = require("./eventos");

const evento = { tipo: "dispositivo.cerrado", version: 1, ocurrio: "2026-12-11T00:00:00Z",
  datos: { id_dispositivo: "DSP-001", categoria: "Laptop", estado: "Cerrado", cerrado_por: "Coordinador Uno" } };

test("lee el sobre de SNS y el evento directo", () => {
  const sobre = JSON.stringify({ Type: "Notification", Message: JSON.stringify(evento) });
  assert.deepStrictEqual(leerEvento(sobre), evento);
  assert.deepStrictEqual(leerEvento(JSON.stringify(evento)), evento);
});

test("rechaza mensajes con otra forma", () => {
  assert.throws(() => leerEvento("no es json"));
  assert.throws(() => leerEvento(JSON.stringify({ hola: 1 })));
});

test("el cierre de un dispositivo arma el aviso", () => {
  const a = aviso(evento);
  assert.strictEqual(a.asunto, "EcoRAEE: trazabilidad cerrada de DSP-001");
  assert.match(a.mensaje, /Categoría: Laptop/);
  assert.match(a.mensaje, /Cerrado por: Coordinador Uno/);
});

test("un tipo desconocido se ignora", () => {
  assert.strictEqual(aviso({ tipo: "otra.cosa", datos: {} }), null);
});
