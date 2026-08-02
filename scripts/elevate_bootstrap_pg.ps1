$ErrorActionPreference = "Stop"
$pgData = "C:\Program Files\PostgreSQL\18\data"
$pgBin = "C:\Program Files\PostgreSQL\18\bin"
$hba = Join-Path $pgData "pg_hba.conf"
$backup = Join-Path $pgData "pg_hba.conf.cloudpilot.bak"
$trust = "C:\Users\nihal\OneDrive\Desktop\cloud-cost optimizer\scripts\pg_hba_trust.conf"
Copy-Item $hba $backup -Force
Copy-Item $trust $hba -Force
& "$pgBin\pg_ctl.exe" reload -D $pgData
Start-Sleep -Seconds 2
$env:PGPASSWORD = ""
& "$pgBin\psql.exe" -U postgres -h 127.0.0.1 -d postgres -v ON_ERROR_STOP=1 -c "DO `$`$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'cloudpilot') THEN CREATE ROLE cloudpilot LOGIN PASSWORD 'cloudpilot'; END IF; END `$`$;"
$dbExists = & "$pgBin\psql.exe" -U postgres -h 127.0.0.1 -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='cloudpilot'"
if (-not ($dbExists -match "1")) {
  & "$pgBin\psql.exe" -U postgres -h 127.0.0.1 -d postgres -c "CREATE DATABASE cloudpilot OWNER cloudpilot;"
}
& "$pgBin\psql.exe" -U postgres -h 127.0.0.1 -d cloudpilot -c "GRANT ALL ON SCHEMA public TO cloudpilot; ALTER SCHEMA public OWNER TO cloudpilot;"
Copy-Item $backup $hba -Force
& "$pgBin\pg_ctl.exe" reload -D $pgData
$env:PGPASSWORD = "cloudpilot"
& "$pgBin\psql.exe" -U cloudpilot -h 127.0.0.1 -d cloudpilot -c "SELECT current_user, current_database();"
Write-Output "BOOTSTRAP_OK"
