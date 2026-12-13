// Qué hacer con cada tipo de evento. Cada manejador recibe los datos del evento y devuelve el aviso (asunto y mensaje).
// Para atender un evento nuevo basta agregar una entrada aquí; los servicios que publican no se enteran.
const MANEJADORES = {
  "dispositivo.cerrado": ({ id_dispositivo, categoria, estado, cerrado_por }) => ({
    asunto: `EcoRAEE: trazabilidad cerrada de ${id_dispositivo}`,
    mensaje:
      "Se cerró la trazabilidad de un dispositivo en EcoRAEE Cloud.\n\n" +
      `Dispositivo: ${id_dispositivo}\nCategoría: ${categoria ?? "-"}\nEstado: ${estado ?? "-"}\nCerrado por: ${cerrado_por ?? "-"}\n`,
  }),
};

/** El cuerpo de SQS puede ser el sobre de SNS ({Type:"Notification", Message:"<json>"}) o el evento directo. */
function leerEvento(cuerpo) {
  const bruto = JSON.parse(cuerpo);
  const evento = bruto.Type === "Notification" ? JSON.parse(bruto.Message) : bruto;
  if (!evento || typeof evento.tipo !== "string" || typeof evento.datos !== "object") {
    throw new Error("El mensaje no tiene la forma {tipo, version, ocurrio, datos}");
  }
  return evento;
}

/** Devuelve el aviso a enviar, o null si el tipo de evento no se conoce (se ignora sin error). */
function aviso(evento) {
  const manejador = MANEJADORES[evento.tipo];
  return manejador ? manejador(evento.datos) : null;
}

module.exports = { leerEvento, aviso, MANEJADORES };
