// Dónde se guardan los archivos: bucket S3 si EVIDENCE_BUCKET tiene valor; si no, la carpeta uploads (modo local).
const fs = require("node:fs/promises");
const path = require("node:path");
const config = require("./config");

let s3;
const cliente = () => {
  const { S3Client } = require("@aws-sdk/client-s3");      // solo hace falta en AWS
  return (s3 ||= new S3Client({ region: config.AWS_REGION, forcePathStyle: Boolean(process.env.AWS_ENDPOINT_URL) }));
};
const prefijoS3 = () => `s3://${config.EVIDENCE_BUCKET}/evidencias/`;

const rutaPara = (nombre) => (config.EVIDENCE_BUCKET ? prefijoS3() + nombre : `local://uploads/${nombre}`);
const tieneArchivo = (url) => url.startsWith("local://") || (Boolean(config.EVIDENCE_BUCKET) && url.startsWith(prefijoS3()));

async function guardar(nombre, datos, tipo) {
  if (config.EVIDENCE_BUCKET) {
    const { PutObjectCommand } = require("@aws-sdk/client-s3");
    await cliente().send(new PutObjectCommand({ Bucket: config.EVIDENCE_BUCKET, Key: `evidencias/${nombre}`, Body: datos, ContentType: tipo }));
    return;
  }
  await fs.mkdir(config.UPLOAD_DIR, { recursive: true });
  await fs.writeFile(path.join(config.UPLOAD_DIR, nombre), datos);
}

// Devuelve { datos, ext } o null si no existe.
async function leer(url) {
  const nombre = url.split("/").pop();
  const ext = path.extname(nombre);
  if (url.startsWith("local://")) {
    const ruta = path.resolve(config.UPLOAD_DIR, nombre);
    if (path.dirname(ruta) !== config.UPLOAD_DIR) return null;
    try { return { datos: await fs.readFile(ruta), ext }; } catch { return null; }
  }
  if (config.EVIDENCE_BUCKET && url.startsWith(prefijoS3())) {
    const { GetObjectCommand } = require("@aws-sdk/client-s3");
    try {
      const r = await cliente().send(new GetObjectCommand({ Bucket: config.EVIDENCE_BUCKET, Key: `evidencias/${nombre}` }));
      return { datos: Buffer.from(await r.Body.transformToByteArray()), ext };
    } catch (e) { if (e.name === "NoSuchKey") return null; throw e; }
  }
  return null;
}

module.exports = { rutaPara, tieneArchivo, guardar, leer };
