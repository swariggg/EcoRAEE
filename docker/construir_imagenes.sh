#!/bin/sh
# Construye las cuatro imágenes de servicio (ecoraee-identidad, -operacion, -evidencias y -analitica).
# Uso desde la raíz del repositorio:  sh docker/construir_imagenes.sh [prefijo]
# Con un prefijo (por ejemplo el URI de ECR) las imágenes quedan listas para subirse: <prefijo>/ecoraee-operacion:latest
set -e
PREFIJO="${1:+$1/}"
for servicio in identidad operacion evidencias analitica; do
  docker build --build-arg SERVICIO="$servicio" -t "${PREFIJO}ecoraee-$servicio:latest" .
done
docker images --format '{{.Repository}}:{{.Tag}}  {{.Size}}' | grep "ecoraee-"
