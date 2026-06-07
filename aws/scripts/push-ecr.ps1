# Push backend image to Amazon ECR
# Usage: .\aws\scripts\push-ecr.ps1 -Region ap-south-1

param(
    [string]$Region = "ap-south-1",
    [string]$RepoName = "subtitle-localization-api"
)

$ErrorActionPreference = "Stop"
$Account = aws sts get-caller-identity --query Account --output text
$Registry = "$Account.dkr.ecr.$Region.amazonaws.com"
$ImageUri = "$Registry/${RepoName}:latest"

Write-Host "Account: $Account  Region: $Region"
Write-Host "Image:   $ImageUri"

aws ecr describe-repositories --repository-names $RepoName --region $Region 2>$null
if ($LASTEXITCODE -ne 0) {
    aws ecr create-repository --repository-name $RepoName --region $Region
}

aws ecr get-login-password --region $Region | docker login --username AWS --password-stdin $Registry

Push-Location "$PSScriptRoot\..\..\backend"
docker build -t $RepoName .
docker tag "${RepoName}:latest" $ImageUri
docker push $ImageUri
Pop-Location

Write-Host "Pushed: $ImageUri"
Write-Host "Next: register aws/ecs-task-definition.json and create ECS service (see DEPLOYMENT-AWS.md)"
