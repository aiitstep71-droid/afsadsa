New-Item -ItemType Directory -Force -Path ".git/hooks" | Out-Null
Copy-Item -Force "scripts/pre-commit" ".git/hooks/pre-commit"
Write-Host "Installed .git/hooks/pre-commit successfully."
