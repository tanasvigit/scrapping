param(
  [Parameter(Mandatory = $true)]
  [string]$DockerHubUser,
  [string]$Tag = "latest"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$backendImage = "$DockerHubUser/education-leads-backend:$Tag"
$frontendImage = "$DockerHubUser/education-leads-frontend:$Tag"

Write-Host "Building backend image: $backendImage"
docker build -t $backendImage ./backend

Write-Host "Building frontend image: $frontendImage"
docker build -t $frontendImage ./frontend

Write-Host "Pushing backend image"
docker push $backendImage

Write-Host "Pushing frontend image"
docker push $frontendImage

Write-Host "Done."
Write-Host "Set these on target machine:"
Write-Host "  DOCKERHUB_USERNAME=$DockerHubUser"
Write-Host "  IMAGE_TAG=$Tag"
