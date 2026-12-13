#!/bin/sh
# Construye las imágenes de los servicios de la API (ecoraee-identidad, -operacion, -evidencias y -analitica).
# Uso desde la raíz del repositorio:  sh docker/construir_imagenes.sh [prefijo]
# Con un prefijo (por ejemplo el URI de ECR) las imágenes quedan listas para subirse: <prefijo>/ecoraee-operacion:latest
# Un servicio con su propio Dockerfile (servicios/<nombre>/Dockerfile, como evidencias en Node.js) se construye desde su carpeta;
# los demás salen del Dockerfile de la raíz con --build-arg SERVICIO. El servicio de eventos: docker build -t ecoraee-eventos servicios/eventos
set -e
PREFIJO="${1:+$1/}"
for servicio in identidad operacion evidencias analitica; do
  if [ -f "servicios/$servicio/Dockerfile" ]; then
    docker build -t "${PREFIJO}ecoraee-$servicio:latest" "servicios/$servicio"
  else
    docker build --build-arg SERVICIO="$servicio" -t "${PREFIJO}ecoraee-$servicio:latest" .
  fi
done
docker build -t "${PREFIJO}ecoraee-eventos:latest" servicios/eventos
docker images --format '{{.Repository}}:{{.Tag}}  {{.Size}}' | grep "ecoraee-"
