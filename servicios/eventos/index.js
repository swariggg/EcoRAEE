// Servicio "eventos" de EcoRAEE Cloud (Node.js). Lee la cola SQS donde llegan los eventos del negocio
// (publicados en SNS por los servicios de Python) y manda el aviso por correo con otro tema SNS.
// No toca la base de datos ni conoce el código de los demás servicios: solo el contrato de servicios/eventos/README.md.
//
// Variables: EVENTOS_QUEUE_URL, AVISOS_TOPIC_ARN, AWS_REGION; AWS_ENDPOINT_URL (opcional, para pruebas locales);
//            PUERTO_SALUD (8080). Con --una-vez procesa lo que haya en la cola y termina (pruebas).
const http = require("node:http");
const { SQSClient, ReceiveMessageCommand, DeleteMessageCommand } = require("@aws-sdk/client-sqs");
const { SNSClient, PublishCommand } = require("@aws-sdk/client-sns");
const { leerEvento, aviso } = require("./eventos");

const { EVENTOS_QUEUE_URL: COLA, AVISOS_TOPIC_ARN: TEMA } = process.env;
if (!COLA || !TEMA) {
  console.error("Faltan EVENTOS_QUEUE_URL y AVISOS_TOPIC_ARN");
  process.exit(1);
}
const sqs = new SQSClient({});
const sns = new SNSClient({});
const UNA_VEZ = process.argv.includes("--una-vez");
let activo = true;
let ultimoCiclo = Date.now();

/** Atiende un mensaje. Si lanza error no se borra de la cola: SQS lo reintenta y, al pasar el máximo, va a la cola de errores. */
async function atender(mensaje) {
  const evento = leerEvento(mensaje.Body);
  const listo = aviso(evento);
  if (listo) {
    await sns.send(new PublishCommand({ TopicArn: TEMA, Subject: listo.asunto.slice(0, 100), Message: listo.mensaje }));
    console.log(`[eventos] ${evento.tipo} atendido`);
  } else {
    console.warn(`[eventos] tipo desconocido, se ignora: ${evento.tipo}`);
  }
  await sqs.send(new DeleteMessageCommand({ QueueUrl: COLA, ReceiptHandle: mensaje.ReceiptHandle }));
}

async function ciclo() {
  const { Messages = [] } = await sqs.send(new ReceiveMessageCommand({
    QueueUrl: COLA, MaxNumberOfMessages: 10, WaitTimeSeconds: UNA_VEZ ? 1 : 20,
  }));
  for (const m of Messages) {
    try { await atender(m); } catch (e) { console.error(`[eventos] falló ${m.MessageId}: ${e.message}`); }
  }
  ultimoCiclo = Date.now();
  return Messages.length;
}

async function main() {
  if (UNA_VEZ) { while (await ciclo()); return; }
  // Salud para ECS: responde 200 mientras el ciclo siga girando (si se traba más de 2 minutos, responde 503).
  const puerto = Number(process.env.PUERTO_SALUD || 8080);
  const servidor = http.createServer((req, res) => {
    const bien = Date.now() - ultimoCiclo < 120000;
    res.writeHead(bien ? 200 : 503, { "Content-Type": "application/json" }).end(JSON.stringify({ estado: bien ? "ok" : "trabado" }));
  }).listen(puerto);
  for (const senal of ["SIGTERM", "SIGINT"]) process.on(senal, () => { activo = false; servidor.close(); });
  while (activo) {
    try { await ciclo(); } catch (e) { console.error(`[eventos] error de cola: ${e.message}`); await new Promise((r) => setTimeout(r, 5000)); }
  }
}

main().catch((e) => { console.error(e); process.exit(1); });
