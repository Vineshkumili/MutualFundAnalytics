# Power BI Setup Script (PowerShell)
# ------------------------------------------------------------
# This script automates the creation of the Mutual Fund Analytics Power BI report.
# Prerequisites:
#   - Power BI Desktop installed (https://powerbi.microsoft.com/desktop/)
#   - PowerShell 5.1+ (comes with macOS via PowerShell Core if installed)
#   - MicrosoftPowerBIMgmt PowerShell module (install with: Install-Module -Name MicrosoftPowerBIMgmt -Scope CurrentUser)
#   - Optional: SQLite ODBC driver if you prefer ODBC connection.
#   - The "Bluestock" theme JSON placed at ./bluestock_theme.json
#   - Cleaned CSV files located in ./data/processed/ (or SQLite DB at ./data/processed/mutual_fund.db)
# ------------------------------------------------------------

$projectRoot = (Split-Path -Parent $MyInvocation.MyCommand.Path) # assumes script is in <project>/powerbi/
$csvFolder = Join-Path $projectRoot "..\data\processed"
$themeFile = Join-Path $projectRoot "bluestock_theme.json"
$outputFolder = Join-Path $projectRoot "output"
$pbixFile = Join-Path $outputFolder "bluestock_mf_dashboard.pbix"
$pdfFile  = Join-Path $outputFolder "Dashboard.pdf"
$pngFolder = Join-Path $outputFolder "pngs"

# Ensure output folders exist
New-Item -ItemType Directory -Force -Path $outputFolder | Out-Null
New-Item -ItemType Directory -Force -Path $pngFolder | Out-Null

# Define the list of CSV tables to import
$tables = @(
    "dim_fund",
    "dim_date",
    "fact_nav",
    "fact_transactions",
    "fact_aum",
    "fact_performance",
    "investor_transactions",
    "nav_history"
)

# Helper function to import a CSV as a Power BI table using PowerShell via the Power BI REST API
function Import-CsvToPowerBI {
    param(
        [string]$TableName,
        [string]$CsvPath
    )
    # Power BI Desktop does not expose a direct CLI to import CSVs, so this is a placeholder.
    Write-Host "[INFO] Please open Power BI Desktop, click 'Get Data → Text/CSV', select $CsvPath, and name the query $TableName."
}

# Prompt user to choose data source
Write-Host "Select data source for Power BI:"
Write-Host "1) Import cleaned CSV files"
Write-Host "2) Connect via SQLite ODBC (requires SQLite ODBC driver)"
$choice = Read-Host "Enter 1 or 2"

if ($choice -eq "1") {
    foreach ($tbl in $tables) {
        $csvPath = Join-Path $csvFolder ("$tbl.csv")
        if (Test-Path $csvPath) {
            Import-CsvToPowerBI -TableName $tbl -CsvPath $csvPath
        } else {
            Write-Warning "CSV file not found: $csvPath"
        }
    }
} elseif ($choice -eq "2") {
    $dbPath = Join-Path $csvFolder "mutual_fund.db"
    if (-Not (Test-Path $dbPath)) {
        Write-Error "SQLite DB not found at $dbPath. Please create it using the existing SQLite scripts."
        exit 1
    }
    Write-Host "[INFO] In Power BI Desktop, choose 'Get Data → ODBC', configure a DSN for the SQLite file, and import the required tables."
} else {
    Write-Error "Invalid selection. Exiting."
    exit 1
}

# After data is loaded, manually define relationships in Power BI:
Write-Host "[MANUAL STEP] In Power BI Desktop, define relationships on 'amfi_code' and 'date' between the tables as needed."

# Apply the Bluestock theme
if (Test-Path $themeFile) {
    Write-Host "Applying Bluestock theme..."
    # Power BI Desktop supports theme import via UI; automated import requires the Power BI Service API which is not available locally.
    Write-Host "[MANUAL STEP] In Power BI Desktop, go to 'View → Themes → Browse for themes' and select $themeFile."
} else {
    Write-Warning "Theme file not found at $themeFile"
}

# Save the PBIX file
Write-Host "[MANUAL STEP] Save the report as $pbixFile"

# Export to PDF and PNG using Power BI Desktop CLI (requires Power BI Service registration). Placeholder commands:
Write-Host "[MANUAL STEP] To export to PDF: File → Export → PDF."
Write-Host "[MANUAL STEP] To export each page as PNG: File → Export → PowerPoint, then save slides as PNG, or use Power BI Service API."

Write-Host "Setup script completed. Follow the manual steps indicated above to finalise the dashboard."
