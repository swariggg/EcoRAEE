#!/bin/sh
# Construye las imágenes de los servicios de la API (ecoraee-identidad, -operacion, -evidencias y -analitica).
# Uso desde la raíz del repositorio:  sh docker/construir_imagenes.sh [prefijo]
# Con un prefijo (por ejemplo el URI de ECR) las imágenes quedan listas para subirse: <prefijo>/ecoraee-operacion:latest
# Cada servicio tiene su Dockerfile en servicios/<nombre>/Dockerfile. Los de Node.js (evidencias, eventos) se construyen con el contexto en su carpeta;
# los de Python (identidad, operacion, analitica) con el contexto en la raíz del repositorio (necesitan backend/ y librerias/). El servicio de eventos: docker build -t ecoraee-eventos servicios/eventos
set -e
PREFIJO="${1:+$1/}"
for servicio in identidad operacion evidencias analitica; do
  if [ -f "servicios/$servicio/package.json" ]; then
    docker build -t "${PREFIJO}ecoraee-$servicio:latest" "servicios/$servicio"            # Node.js: contexto en su carpeta
  else
    docker build -f "servicios/$servicio/Dockerfile" -t "${PREFIJO}ecoraee-$servicio:latest" .   # Python: contexto en la raíz
  fi
done
docker build -t "${PREFIJO}ecoraee-eventos:latest" servicios/eventos
docker images --format '{{.Repository}}:{{.Tag}}  {{.Size}}' | grep "ecoraee-"
