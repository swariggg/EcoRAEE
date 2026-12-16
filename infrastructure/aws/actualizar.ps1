<#
 Despliegue MANUAL de EcoRAEE en AWS (plan B). Lo normal es el CI/CD: cada push a main despliega solo (ver docs/CI_CD.md).
 Este script sirve si GitHub Actions falla o para publicar sin hacer push.
 Uso, desde la raíz del repositorio y con sesión de AWS iniciada (aws sts get-caller-identity):
   .\infrastructure\aws\actualizar.ps1 -Servicio operacion          # reconstruye, sube a ECR y reinicia ese servicio
   .\infrastructure\aws\actualizar.ps1 -Servicio identidad,analitica
   .\infrastructure\aws\actualizar.ps1 -Frontend                     # sube frontend/ a S3 y refresca CloudFront
   .\infrastructure\aws\actualizar.ps1 -Servicio todos -Frontend
 Servicios: identidad, operacion, evidencias, analitica, eventos. Región us-east-1, pila "ecoraee".
#>
param(
  [string[]]$Servicio = @(),
  [switch]$Frontend,
  [string]$Region = "us-east-1",
  [string]$Pila = "ecoraee"
)
$ErrorActionPreference = "Stop"
$todos = @("identidad", "operacion", "evidencias", "analitica", "eventos")
if ($Servicio -contains "todos") { $Servicio = $todos }
if (-not $Servicio.Count -and -not $Frontend) { Write-Host "Indique -Servicio <nombre> y/o -Frontend (vea el encabezado del archivo)."; exit 1 }
$cuenta = (aws sts get-caller-identity --query Account --output text)
if (-not $cuenta) { throw "Sin sesión de AWS: corra aws sts get-caller-identity" }
$registro = "$cuenta.dkr.ecr.$Region.amazonaws.com"

if ($Servicio.Count) {
  # Windows PowerShell 5.1 altera el texto al pasarlo por tubería a docker (ECR responde 400): la clave temporal va como argumento.
  docker login --username AWS --password (aws ecr get-login-password --region $Region) $registro
  if ($LASTEXITCODE) { throw "No se pudo iniciar sesión en ECR" }
  foreach ($s in $Servicio) {
    if ($todos -notcontains $s) { throw "Servicio desconocido: $s" }
    $imagen = "$registro/ecoraee-${s}:latest"
    # analitica y eventos corren en Fargate y sus servicios se llaman ecoraee-<nombre>-fg; los demás van en EC2.
    $nombreServicio = if (@("analitica", "eventos") -contains $s) { "ecoraee-$s-fg" } else { "ecoraee-$s" }
    if (Test-Path "servicios/$s/package.json") { docker build -t $imagen "servicios/$s" }
    else { docker build -f "servicios/$s/Dockerfile" -t $imagen . }
    if ($LASTEXITCODE) { throw "Falló la construcción de $s" }
    docker push $imagen
    if ($LASTEXITCODE) { throw "Falló la subida de $s" }
    # Nueva tarea con la imagen nueva; ECS reemplaza la anterior sin cortar el servicio (circuit breaker con rollback).
    aws ecs update-service --region $Region --cluster ecoraee --service $nombreServicio --force-new-deployment --query "service.serviceName" --output text
  }
  Write-Host "Listo. Siga el despliegue con: aws ecs describe-services --cluster ecoraee --services <nombre-del-servicio> --query services[0].deployments"
}

if ($Frontend) {
  $bucket = "ecoraee-frontend-$cuenta"
  aws s3 sync frontend "s3://$bucket" --delete --region $Region
  $dist = aws cloudformation describe-stacks --stack-name $Pila --region $Region --query "Stacks[0].Outputs[?OutputKey=='DistributionId'].OutputValue" --output text
  aws cloudfront create-invalidation --distribution-id $dist --paths "/*" --query "Invalidation.Status" --output text
  Write-Host "Frontend publicado. La caché de CloudFront tarda un par de minutos en refrescarse."
}
