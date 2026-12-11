# Servicio `eventos` (Node.js)

Único servicio que no está escrito en Python. Atiende los **eventos del negocio** sin conocer el código de los demás
servicios ni tocar la base de datos: es una caja negra que se comunica solo por mensajes.

```
servicio operacion (Python) ──publica──> SNS "eventos" ──> SQS (+ cola de errores) ──> servicio eventos (Node) ──> SNS "avisos" ──> correo
```

## Contrato del evento (versión 1)

```json
{ "tipo": "dispositivo.cerrado", "version": 1, "ocurrio": "2026-12-11T05:00:00+00:00",
  "datos": { "id_dispositivo": "DSP-001", "categoria": "Laptop", "estado": "Cerrado", "cerrado_por": "Coordinador Uno" } }
```

- Quien publica no sabe quién atiende el evento. Un tipo que este servicio no conoce se ignora (compatibilidad hacia adelante).
- Si el procesamiento falla, el mensaje no se borra: SQS lo reintenta y, al pasar `maxReceiveCount`, va a la cola de errores.
- Para atender otro tipo de evento se agrega una entrada en `eventos.js`; los servicios de Python no cambian.

## Variables

| Variable | Para qué |
|---|---|
| `EVENTOS_QUEUE_URL` | Cola SQS suscrita al tema de eventos |
| `AVISOS_TOPIC_ARN` | Tema SNS de avisos (correo) |
| `AWS_REGION` | Región. Las credenciales salen del rol de la tarea de ECS |
| `PUERTO_SALUD` | Puerto del chequeo de salud (8080) |

## Pruebas

```bash
cd servicios/eventos && npm install && npm test          # lógica del contrato
cd backend && python -m pytest tests/test_servicio_eventos.py   # el servicio completo contra SQS/SNS simulados (moto)
```
