$ErrorActionPreference = 'Stop'
$python = "$PSScriptRoot\.venv\Scripts\python.exe"
$folder = "$HOME\AppData\Local\JarvisVoiceConsole\Privacy22\tls"
& $python -I -B "$PSScriptRoot\JarvisPrivacy.py" --certificate
if ($LASTEXITCODE -ne 0) { throw 'Certificate setup failed.' }
$path = Join-Path $folder 'server.cer'
$cert = [System.Security.Cryptography.X509Certificates.X509Certificate2]::new($path)
$constraints = $cert.Extensions | Where-Object { $_.Oid.Value -eq '2.5.29.19' }
if ($cert.Subject -ne 'CN=127.0.0.1' -or !$constraints -or $constraints.CertificateAuthority -or $cert.NotAfter -lt (Get-Date)) {throw 'Invalid local certificate.'}
Write-Host "Jarvis loopback certificate" $cert.Thumbprint
if (!(Test-Path "Cert:\CurrentUser\Root\$($cert.Thumbprint)")) {
    Write-Host 'This trusts a server certificate for 127.0.0.1 for this Windows user for 89 days from issuance.'
    if ((Read-Host 'Type TRUST to continue') -ne 'TRUST') { exit 0 }
    Import-Certificate -FilePath $path -CertStoreLocation Cert:\CurrentUser\Root | Out-Null
}
if (!(Test-Path "Cert:\CurrentUser\Root\$($cert.Thumbprint)")) {throw 'Windows did not grant trust.'}
Set-Content -LiteralPath (Join-Path $folder 'enabled') -Value $cert.Thumbprint
Write-Host "Current-user trust verified. Expires" $cert.NotAfter
