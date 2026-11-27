param([string]$BaseUrl = 'http://127.0.0.1:5000')
$ErrorActionPreference='Stop'
$BaseUrl=$BaseUrl.TrimEnd('/')
$session=New-Object Microsoft.PowerShell.Commands.WebRequestSession
$health=Invoke-RestMethod "$BaseUrl/healthz" -WebSession $session
if($health.status -ne 'ok'){throw 'Migration ou base non disponible.'}
Write-Host 'OK : MySQL et migration V21' -ForegroundColor Green
foreach($p in @('/','/cours','/exercices','/nouveau','/connexion','/inscription','/mot-de-passe-oublie')){
    $r=Invoke-WebRequest -UseBasicParsing "$BaseUrl$p" -WebSession $session
    if($r.StatusCode -ne 200){throw "Page non disponible : $p"}
    Write-Host "OK : $p"
}
$csrf=(Invoke-RestMethod "$BaseUrl/api/auth/csrf" -WebSession $session).csrf_token
$headers=@{'X-CSRF-Token'=$csrf}
$p=@{C=@(800,600);A=@(@(1,1),@(15,10));b=@(50,600);signes=@('<=','<=');type_optimisation='MAX';methode='classique'} | ConvertTo-Json -Depth 8
$r=Invoke-RestMethod "$BaseUrl/api/simplex/resoudre" -Method Post -WebSession $session -Headers $headers -ContentType 'application/json' -Body $p
if($r.statut -ne 'optimal' -or [Math]::Abs($r.z-34000) -gt 0.0001 -or [Math]::Abs($r.x[0]-20) -gt 0.0001 -or [Math]::Abs($r.x[1]-30) -gt 0.0001){throw 'Resultat mathématique incorrect.'}
Write-Host 'OK : Boucherie, x1=20, x2=30, Z=34000' -ForegroundColor Green
foreach($p in @('/api/profil','/api/admin/stats','/api/admin/support')){
  $code=0
  try{$r=Invoke-WebRequest -UseBasicParsing "$BaseUrl$p" -WebSession $session; $code=[int]$r.StatusCode}catch{if($_.Exception.Response){$code=[int]$_.Exception.Response.StatusCode}else{throw}}
  if($code -ne 401){throw "Acces anonyme inattendu : $p ($code)"}
  Write-Host "OK : acces protege $p"
}
Write-Host 'Controle public termine. Tester ensuite les comptes et e-mails reels selon README-V21.txt.' -ForegroundColor Green
