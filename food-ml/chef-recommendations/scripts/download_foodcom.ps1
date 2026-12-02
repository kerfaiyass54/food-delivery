$ErrorActionPreference = "Stop"

$serviceRoot = Split-Path -Parent $PSScriptRoot
$dataDir = Join-Path $serviceRoot "data/raw/foodcom"
New-Item -ItemType Directory -Force -Path $dataDir | Out-Null

$kaggleConfig = Join-Path $env:USERPROFILE ".kaggle/kaggle.json"
if (-not (Test-Path $kaggleConfig)) {
    throw "Kaggle credentials not found at $kaggleConfig. Configure your Kaggle API token locally; never commit it."
}

python -m pip install --upgrade kaggle
kaggle datasets download -d shuyangli94/food-com-recipes-and-user-interactions --unzip -p $dataDir

$required = @("RAW_recipes.csv", "RAW_interactions.csv")
foreach ($file in $required) {
    if (-not (Test-Path (Join-Path $dataDir $file))) {
        throw "Dataset archive is missing required file: $file"
    }
}

Write-Host "Food.com raw files downloaded to $dataDir"
Write-Host "Review the dataset's current Kaggle licence and attribution terms before use or redistribution."
