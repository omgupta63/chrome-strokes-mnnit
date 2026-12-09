param(
    [string]$ImagePath = "assets\input_pattern.png",
    [string]$Port = "",
    [double]$Scale = 0.1,
    [switch]$DryRun,
    [switch]$Reverse
)

$ErrorActionPreference = "Stop"

Write-Host "=== Chrome Strokes: ArUco Solver & Arduino Uploader ===" -ForegroundColor Cyan

if (-not (Test-Path $ImagePath)) {
    Write-Error "Input image not found at '$ImagePath'."
}

# Build arguments for aruco_path_solver.py
$pyArgs = @(
    "vision\aruco_path_solver.py",
    $ImagePath,
    "--scale", $Scale.ToString()
)

if ($Reverse) {
    $pyArgs += "--reverse"
}

if (-not $DryRun) {
    if ([string]::IsNullOrWhiteSpace($Port)) {
        # Auto-detect Arduino / USB-Serial COM port on Windows
        $serialDevice = Get-CimInstance Win32_SerialPort |
            Where-Object { $_.Description -match "Arduino|CH340|USB Serial|USB-SERIAL" } |
            Select-Object -First 1

        if ($serialDevice) {
            $Port = $serialDevice.DeviceID
            Write-Host "Auto-detected Arduino on $Port ($($serialDevice.Description))" -ForegroundColor Green
        } else {
            $Port = "COM7"
            Write-Host "No Arduino port auto-detected; falling back to $Port" -ForegroundColor Yellow
        }
    }

    $pyArgs += @("--serial", "--port", $Port)
} else {
    Write-Host "Running in DryRun mode (decode only, no Serial transmission)." -ForegroundColor Yellow
}

python @pyArgs
