// Arranque del servicio de evidencias (puerto PORT, 8000 por defecto).
const config = require("./config");
const { construir } = require("./app");

if (!config.JWT_SECRET) { console.error("Falta JWT_SECRET: debe ser el mismo secreto que usan los demás servicios."); process.exit(1); }
construir().listen({ port: config.PUERTO, host: "0.0.0.0" }).then((d) => console.log(`evidencias escuchando en ${d}`));
