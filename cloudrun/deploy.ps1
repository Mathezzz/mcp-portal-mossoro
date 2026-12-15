<#
.SYNOPSIS
    Deploy do MCP Server Portal da Transparência de Mossoró/RN no Google Cloud Run.

.DESCRIPTION
    Prepara o repositório Docker no Artifact Registry, faz build/push da imagem
    e implanta o serviço público `mcp-portal-mossoro` no Cloud Run (stateless HTTP).

    Configurações padrão de proteção e custo:
      - --allow-unauthenticated (MCP público)
      - --max-instances 2
      - --concurrency 80
      - Logs estruturados em JSON direcionados automaticamente ao Cloud Logging.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File cloudrun/deploy.ps1 -ProjectId meu-projeto-gcp
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$ProjectId,

    [string]$Region = 'southamerica-east1',
    [string]$RepoName = 'mcp-portal-mossoro',
    [string]$ServiceName = 'mcp-portal-mossoro'
)

$ErrorActionPreference = 'Stop'

if (-not (Get-Command gcloud -ErrorAction SilentlyContinue)) {
    Write-Host "[ERRO] gcloud não encontrado no PATH." -ForegroundColor Red
    exit 1
}
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "[ERRO] docker não encontrado no PATH." -ForegroundColor Red
    exit 1
}

$repoFqdn = "$Region-docker.pkg.dev/$ProjectId/$RepoName"
$imageTag = "$repoFqdn/${ServiceName}:latest"

Write-Host "==> Verificando Artifact Registry: $repoFqdn" -ForegroundColor Cyan
$prevEap = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
gcloud artifacts repositories describe $RepoName --location $Region --project $ProjectId *> $null
$repoExists = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = $prevEap
if (-not $repoExists) {
    gcloud artifacts repositories create $RepoName --repository-format=docker --location=$Region --project $ProjectId
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

Write-Host "==> Autenticando Docker no Artifact Registry" -ForegroundColor Cyan
gcloud auth configure-docker "$Region-docker.pkg.dev" --quiet
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "==> Build e Push da imagem: $imageTag" -ForegroundColor Cyan
docker build --platform linux/amd64 -t $imageTag .
if ($LASTEXITCODE -ne 0) { exit 1 }

docker push $imageTag
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "==> Implantando serviço $ServiceName no Cloud Run ($Region)" -ForegroundColor Cyan
gcloud run deploy $ServiceName `
    --image $imageTag `
    --project $ProjectId `
    --region $Region `
    --platform managed `
    --allow-unauthenticated `
    --max-instances 2 `
    --concurrency 80 `
    --memory 512Mi `
    --set-env-vars "MCP_TRANSPORT=http,LOG_FORMAT=json,LOG_LEVEL=INFO,REQUEST_TIMEOUT_SECONDS=60,CACHE_TTL_SECONDS=300,RATE_LIMIT_PER_MINUTE=60"

if ($LASTEXITCODE -ne 0) { exit 1 }

$url = gcloud run services describe $ServiceName --project $ProjectId --region $Region --format "value(status.url)"
Write-Host "==> Deploy concluído! Endpoint MCP: $url/mcp" -ForegroundColor Green
