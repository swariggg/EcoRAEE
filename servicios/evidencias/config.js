// Configuración por variables de entorno: las mismas que usa la API de Python (DB_*, JWT_SECRET, EVIDENCE_BUCKET...).
const path = require("node:path");

const si = (v, def) => (v === undefined || v === "" ? def : ["yes", "true", "1", "si", "sí"].includes(v.toLowerCase()));

module.exports = {
  DB_SERVER: process.env.DB_SERVER || "localhost",
  DB_NAME: process.env.DB_NAME || "EcoRaEE_CLOUD",
  DB_TRUSTED: si(process.env.DB_TRUSTED, true),
  DB_USER: process.env.DB_USER || "",
  DB_PASSWORD: process.env.DB_PASSWORD || "",
  DB_PORT: Number(process.env.DB_PORT || 1433),
  JWT_SECRET: process.env.JWT_SECRET || "",
  EVIDENCE_BUCKET: (process.env.EVIDENCE_BUCKET || "").trim(),
  AWS_REGION: (process.env.AWS_REGION || "").trim() || undefined,
  UPLOAD_DIR: path.resolve(process.env.UPLOAD_DIR || path.join(process.cwd(), "uploads")),
  MAX_MB: 5,
  TIPOS: { "image/jpeg": ".jpg", "image/png": ".png", "application/pdf": ".pdf" },
  PUERTO: Number(process.env.PORT || 8000),
};
