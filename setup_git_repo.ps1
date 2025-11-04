# Git Repository Setup Script
# Run this script to initialize the repository and push to GitHub

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Yahoo Finance Coverage Study - Git Repository Setup" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Step 1: Initialize git repository
Write-Host "[Step 1] Initializing git repository..." -ForegroundColor Yellow
cd "d:\yahoo-finance-coverage-study"
git init
Write-Host "[OK] Git repository initialized" -ForegroundColor Green
Write-Host ""

# Step 2: Add all files
Write-Host "[Step 2] Adding files to git..." -ForegroundColor Yellow
git add .
Write-Host "[OK] Files staged for commit" -ForegroundColor Green
Write-Host ""

# Step 3: Create initial commit
Write-Host "[Step 3] Creating initial commit..." -ForegroundColor Yellow
git commit -m "Initial commit: Yahoo Finance vs FMP historical data coverage comparison study

- Complete comparison study of 2,000 tickers over 25+ years (2000-2025)
- 5 Python scripts for comparison, postprocessing, and diagnostics
- 4 data files with raw results and lifetime-normalized metrics
- Comprehensive 8,000+ word blog post documenting findings
- Key finding: Yahoo Finance shows higher coverage than expected
- Both sources show ~96-97% lifetime-normalized coverage for most tickers
- Study validates FMP database for 23-year backtests"
Write-Host "[OK] Initial commit created" -ForegroundColor Green
Write-Host ""

# Step 4: Instructions for GitHub
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "[Step 4] Ready to push to GitHub!" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Go to GitHub and create a new repository:" -ForegroundColor White
Write-Host "   - Name: yahoo-finance-coverage-study" -ForegroundColor White
Write-Host "   - Description: Comprehensive empirical comparison of FMP vs Yahoo Finance historical data coverage (2000-2025, 2,000 tickers)" -ForegroundColor White
Write-Host "   - Public or Private: Your choice" -ForegroundColor White
Write-Host "   - DO NOT initialize with README, .gitignore, or license (we already have them)" -ForegroundColor White
Write-Host ""
Write-Host "2. After creating the repository, run these commands:" -ForegroundColor Yellow
Write-Host ""
Write-Host "   cd `"d:\yahoo-finance-coverage-study`"" -ForegroundColor Cyan
Write-Host "   git remote add origin https://github.com/YourUsername/yahoo-finance-coverage-study.git" -ForegroundColor Cyan
Write-Host "   git branch -M main" -ForegroundColor Cyan
Write-Host "   git push -u origin main" -ForegroundColor Cyan
Write-Host ""
Write-Host "3. Replace 'YourUsername' with your actual GitHub username" -ForegroundColor Yellow
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Repository Contents:" -ForegroundColor Green
Write-Host "============================================================" -ForegroundColor Cyan
Get-ChildItem -Recurse | Select-Object FullName | ForEach-Object { 
    $relativePath = $_.FullName.Replace("d:\yahoo-finance-coverage-study\", "")
    Write-Host "  $relativePath" -ForegroundColor White
}
Write-Host ""
Write-Host "[DONE] Repository is ready to push to GitHub!" -ForegroundColor Green
