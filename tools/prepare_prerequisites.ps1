$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$target = Join-Path $root 'prerequisites'
New-Item -ItemType Directory -Force -Path $target | Out-Null
$downloads = @(
    @{ Name = 'NDP48-x86-x64-AllOS-ENU.exe'; Url = 'https://download.microsoft.com/download/f/3/a/f3a6af84-da23-40a5-8d1c-49cc10c8e76f/NDP48-x86-x64-AllOS-ENU.exe' },
    @{ Name = 'MicrosoftEdgeWebView2RuntimeInstallerX64.exe'; Url = 'https://go.microsoft.com/fwlink/?linkid=2124701' }
)
foreach ($item in $downloads) {
    $path = Join-Path $target $item.Name
    if (!(Test-Path $path)) {
        Write-Host "Downloading $($item.Name) from Microsoft..."
        Invoke-WebRequest -Uri $item.Url -OutFile $path -UseBasicParsing
    }
    $sig = Get-AuthenticodeSignature -LiteralPath $path
    if ($sig.Status -ne 'Valid' -or !$sig.SignerCertificate.Subject.Contains('Microsoft')) {
        throw "Signature validation failed for $($item.Name). Remove the file and retry."
    }
    Write-Host "Verified Microsoft signature: $($item.Name)"
}
