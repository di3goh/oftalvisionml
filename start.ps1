[CmdletBinding()]
param(
    [switch]$NoBuild
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest
Set-Location $PSScriptRoot

function Stop-WithError {
    param([string]$Message)
    Write-Error $Message
    exit 1
}

function New-HexSecret {
    param([int]$ByteCount = 32)

    $bytes = New-Object byte[] $ByteCount
    $generator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $generator.GetBytes($bytes)
    }
    finally {
        $generator.Dispose()
    }

    return ($bytes | ForEach-Object { $_.ToString("x2") }) -join ""
}

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Stop-WithError "Docker no esta instalado o no esta disponible en PATH."
}

& docker compose version *> $null
if ($LASTEXITCODE -ne 0) {
    Stop-WithError "Docker Compose no esta disponible."
}

& docker info *> $null
if ($LASTEXITCODE -ne 0) {
    Stop-WithError "Docker Desktop no esta iniciado o no se puede acceder al daemon."
}

if (-not (Test-Path -LiteralPath ".env" -PathType Leaf)) {
    if (-not (Test-Path -LiteralPath ".env.example" -PathType Leaf)) {
        Stop-WithError "No se encontro .env.example."
    }

    $postgresPassword = New-HexSecret
    $evolutionDbPassword = New-HexSecret
    $djangoSecret = (New-HexSecret) + (New-HexSecret)
    $evolutionApiKey = New-HexSecret
    $webhookToken = New-HexSecret

    $environment = [System.IO.File]::ReadAllText((Join-Path $PSScriptRoot ".env.example"))
    $environment = $environment -replace '(?m)^DJANGO_SECRET_KEY=.*$', "DJANGO_SECRET_KEY=$djangoSecret"
    $environment = $environment -replace '(?m)^DATABASE_URL=.*$', "DATABASE_URL=postgresql://oftalvista:$postgresPassword@db:5432/oftalvista"
    $environment = $environment -replace '(?m)^POSTGRES_PASSWORD=.*$', "POSTGRES_PASSWORD=$postgresPassword"
    $environment = $environment -replace '(?m)^EVOLUTION_DB_PASSWORD=.*$', "EVOLUTION_DB_PASSWORD=$evolutionDbPassword"
    $environment = $environment -replace '(?m)^EVOLUTION_API_KEY=.*$', "EVOLUTION_API_KEY=$evolutionApiKey"
    $environment = $environment -replace '(?m)^WHATSAPP_WEBHOOK_TOKEN=.*$', "WHATSAPP_WEBHOOK_TOKEN=$webhookToken"

    $utf8WithoutBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText((Join-Path $PSScriptRoot ".env"), $environment, $utf8WithoutBom)
    Write-Host "Se creo .env con credenciales aleatorias privadas."
}

& docker compose config --quiet
if ($LASTEXITCODE -ne 0) {
    Stop-WithError "La configuracion de Docker Compose no es valida."
}

$composeArguments = @("compose", "up", "-d", "--remove-orphans")
if (-not $NoBuild) {
    $composeArguments += "--build"
}

Write-Host "Iniciando Oftalvista Sistema..."
& docker @composeArguments
if ($LASTEXITCODE -ne 0) {
    Stop-WithError "Docker Compose no pudo iniciar los servicios."
}

Write-Host "Esperando a que Django este disponible..."
$ready = $false
for ($attempt = 1; $attempt -le 60; $attempt++) {
    & docker compose exec -T web python manage.py check *> $null
    if ($LASTEXITCODE -eq 0) {
        $ready = $true
        break
    }
    Start-Sleep -Seconds 2
}

if (-not $ready) {
    & docker compose ps
    & docker compose logs --tail=80 web
    Stop-WithError "Django no estuvo disponible dentro del tiempo esperado."
}

& docker compose exec -T web python manage.py check
if ($LASTEXITCODE -ne 0) {
    Stop-WithError "La comprobacion de Django fallo."
}

try {
    $response = Invoke-WebRequest -Uri "http://127.0.0.1:8000/ingresar/" -UseBasicParsing -TimeoutSec 10
    if ($response.StatusCode -ne 200) {
        Stop-WithError "El acceso web respondio con HTTP $($response.StatusCode)."
    }
}
catch {
    Stop-WithError "No se pudo comprobar http://localhost:8000/ingresar/: $($_.Exception.Message)"
}

& docker compose ps
Write-Host ""
Write-Host "Oftalvista Sistema esta disponible en http://localhost:8000/ingresar/"
Write-Host "Evolution API esta disponible en http://localhost:8080/"
