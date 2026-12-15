$ErrorActionPreference='Stop'
$folder="$HOME\AppData\Local\JarvisVoiceConsole\Privacy22\tls"
$path=Join-Path $folder 'server.cer'
if (!(Test-Path $path)) {Write-Host 'No local certificate found.'; exit 0}
$cert=[System.Security.Cryptography.X509Certificates.X509Certificate2]::new($path)
$constraints=$cert.Extensions | Where-Object {$_.Oid.Value -eq '2.5.29.19'}
if ($cert.Subject -ne 'CN=127.0.0.1' -or !$constraints -or $constraints.CertificateAuthority) {throw 'Unrecognized certificate.'}
if ((Test-Path "$folder\enabled") -and ((Get-Content "$folder\enabled" -Raw).Trim() -ne $cert.Thumbprint)) { throw 'Fingerprint mismatch.' }
Write-Host 'Removing local Jarvis trust switches the next launch to loopback HTTP.'
Write-Host $cert.Thumbprint
if ((Read-Host 'Type REMOVE to continue') -ne 'REMOVE') { exit 0 }
$target="Cert:\CurrentUser\Root\$($cert.Thumbprint)"
if (Test-Path -LiteralPath $target) {Remove-Item -LiteralPath $target}
if (Test-Path -LiteralPath $target) {throw 'Trust removal failed.'}
Rename-Item -LiteralPath $folder -NewName ("retired-"+$cert.Thumbprint)
Write-Host 'Local trust removed. Run Enable-Jarvis-HTTPS.cmd for a fresh certificate.'
