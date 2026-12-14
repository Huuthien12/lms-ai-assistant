param([ValidateSet('Start','Check','Stop','Restart')][string]$Action='Start')
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$repo=[IO.Path]::GetFullPath($root).TrimEnd('\')
$py=Join-Path $root 'lms-dlu-demo\venv\Scripts\python.exe'
$api='http://127.0.0.1:8002'; $web='http://127.0.0.1:3001'; $moodle='http://127.0.0.1:8088'
$backendDir=Join-Path $root 'lms-dlu-demo'; $frontendDir=Join-Path $root 'lms-next-frontend'
$runtime=Join-Path $root 'tmp\ui-backend-test-20261205\runtime'
$retrieval=Join-Path $root 'tmp\ui-backend-test-20261205\retrieval'
$uploads=Join-Path $root 'tmp\ui-backend-test-20261205\uploads'
$temp=Join-Path $root 'tmp\ui-backend-test-20261205\temp'
$stateDir=Join-Path $root 'logs\agent-demo'; $statePath=Join-Path $stateDir 'owned-processes.json'
$logPath=Join-Path $stateDir ($Action.ToLower()+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.log')
New-Item -ItemType Directory -Force -Path $stateDir | Out-Null
function Say([string]$s){Write-Host $s;Add-Content -LiteralPath $logPath -Value $s -Encoding UTF8}
function Fail([string]$s){Say ('[STOP] '+$s);throw $s}
function Listener([int]$port){try{return @(Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction Stop|Where-Object LocalAddress -eq '127.0.0.1'|Select-Object -ExpandProperty OwningProcess -Unique)}catch{return @()}}
function Proc([int]$id){try{$w=Get-CimInstance Win32_Process -Filter "ProcessId=$id" -ErrorAction Stop;$p=Get-Process -Id $id -ErrorAction Stop;return [pscustomobject]@{pid=$id;parent=[int]$w.ParentProcessId;exe=[IO.Path]::GetFullPath([string]$w.ExecutablePath);ticks=$p.StartTime.ToUniversalTime().Ticks;cmd=[string]$w.CommandLine}}catch{return $null}}
function Http([string]$url,[int]$seconds=5){try{$r=Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec $seconds -MaximumRedirection 2;return [pscustomobject]@{code=[int]$r.StatusCode;body=[string]$r.Content}}catch{if($_.Exception.Response){return [pscustomobject]@{code=[int]$_.Exception.Response.StatusCode;body=''}};return [pscustomobject]@{code=0;body=''}}}
function LoadState{if(Test-Path -LiteralPath $statePath){try{return Get-Content -LiteralPath $statePath -Raw|ConvertFrom-Json}catch{}};return [pscustomobject]@{backend=$null;frontend=$null}}
function SaveState($s){$json=$s|ConvertTo-Json -Depth 8;$tmp=Join-Path $stateDir ('owned-processes.'+[Guid]::NewGuid().ToString('N')+'.tmp');[IO.File]::WriteAllText($tmp,$json,[Text.UTF8Encoding]::new($false));try{Move-Item -LiteralPath $tmp -Destination $statePath -Force -ErrorAction Stop}finally{if(Test-Path -LiteralPath $tmp){Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue}}}
function SourceFingerprint([string]$kind){
 if($kind -eq 'backend'){$dirs=@($backendDir,(Join-Path $root 'backend'),(Join-Path $root 'deeptutor_integration'));$files=@(foreach($dir in $dirs){if(Test-Path -LiteralPath $dir){Get-ChildItem -LiteralPath $dir -Recurse -File -Filter '*.py' -ErrorAction SilentlyContinue}});$files+=Get-Item -LiteralPath (Join-Path $root 'tmp\ui-backend-test-20261205\launch_root_api_test_20261208.py')}
 else{$files=@(Get-ChildItem -LiteralPath (Join-Path $frontendDir 'app') -Recurse -File -ErrorAction SilentlyContinue|Where-Object Extension -in @('.ts','.tsx','.css'));$files+=Get-Item -LiteralPath (Join-Path $frontendDir 'package.json')}
 $parts=foreach($file in ($files|Sort-Object FullName -Unique)){$relative=$file.FullName.Substring($root.Length).TrimStart('\');$fileStream=[IO.File]::OpenRead($file.FullName);$fileSha=[Security.Cryptography.SHA256]::Create();try{$hash=([BitConverter]::ToString($fileSha.ComputeHash($fileStream))).Replace('-','')}finally{$fileStream.Dispose();$fileSha.Dispose()};"$relative|$hash"};$bytes=[Text.Encoding]::UTF8.GetBytes(($parts -join [Environment]::NewLine));$sha=[Security.Cryptography.SHA256]::Create();try{return ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','')}finally{$sha.Dispose()}
}

function StopStartupAttempt($rootRecord,[int]$port,[string]$rootMarker,[string]$listenerMarker){
 if(-not $rootRecord){return $false};$rootNow=Proc ([int]$rootRecord.pid)
 if(-not $rootNow -or $rootNow.ticks -ne [long]$rootRecord.ticks -or $rootNow.exe -ine [string]$rootRecord.exe -or $rootNow.cmd -cne [string]$rootRecord.cmd -or $rootNow.cmd.IndexOf($rootMarker,[StringComparison]::OrdinalIgnoreCase) -lt 0){return $false}
 $ids=Listener $port;if($ids.Count -gt 1){return $false}
 if($ids.Count -eq 1){$child=Proc ([int]$ids[0]);if(-not $child){return $false}
  if($child.pid -ne $rootNow.pid){if($child.cmd.IndexOf($listenerMarker,[StringComparison]::OrdinalIgnoreCase) -lt 0){return $false};$parent=$child.parent;$found=$false;for($i=0;$i -lt 8 -and $parent -gt 0;$i++){$ancestor=Proc $parent;if(-not $ancestor){break};if($ancestor.pid -eq $rootNow.pid){$found=$true;break};$parent=$ancestor.parent};if(-not $found){return $false};Stop-Process -Id $child.pid -ErrorAction Stop}
 }
 if(Proc $rootNow.pid){$again=Proc $rootNow.pid;if($again -and $again.ticks -eq $rootNow.ticks -and $again.exe -ieq $rootNow.exe -and $again.cmd -ceq $rootNow.cmd){Stop-Process -Id $rootNow.pid -ErrorAction Stop}}
 return $true
}
function TestOwned($entry,[int]$port,[string]$needle){if(-not $entry){return $false};$p=Proc ([int]$entry.pid);if(-not $p){return $false};$ls=Listener $port;return ($p.ticks -eq [long]$entry.ticks -and $p.exe -ieq [string]$entry.exe -and $p.cmd -ceq [string]$entry.cmd -and $p.cmd.IndexOf($needle,[StringComparison]::OrdinalIgnoreCase) -ge 0 -and $ls.Count -eq 1 -and [int]$ls[0] -eq [int]$entry.pid)}
function TestBackendSourceCurrent($entry){return ($entry -and $entry.source_fingerprint -ceq (SourceFingerprint 'backend'))}
function TestFrontendSourceCurrent($entry){return ($entry -and $entry.source_fingerprint -ceq (SourceFingerprint 'frontend'))}
function TestBackendOwned($entry){if(-not $entry -or -not $entry.launcher -or -not $entry.listener){return $false};$rootProc=Proc ([int]$entry.launcher.pid);$listenProc=Proc ([int]$entry.listener.pid);$ls=Listener 8002;if(-not $rootProc -or -not $listenProc -or $ls.Count -ne 1 -or [int]$ls[0] -ne [int]$entry.listener.pid){return $false};if($rootProc.ticks -ne [long]$entry.launcher.ticks -or $rootProc.exe -ine [string]$entry.launcher.exe -or $rootProc.cmd -cne [string]$entry.launcher.cmd -or $rootProc.exe -ine $py){return $false};if($listenProc.ticks -ne [long]$entry.listener.ticks -or $listenProc.exe -ine [string]$entry.listener.exe -or $listenProc.cmd -cne [string]$entry.listener.cmd -or $listenProc.cmd.IndexOf('launch_root_api_test_20261208.py',[StringComparison]::OrdinalIgnoreCase) -lt 0){return $false};$wrapper=[IO.Path]::GetFullPath((Join-Path $root 'tmp\ui-backend-test-20261205\launch_root_api_test_20261208.py'));if($rootProc.cmd.IndexOf($wrapper,[StringComparison]::OrdinalIgnoreCase) -lt 0 -or $entry.database -ne 'LMS_DeepTutor_UI_Test' -or $entry.runtime -ne $runtime -or $entry.retrieval -ne $retrieval -or $entry.uploads -ne $uploads){return $false};$parent=$listenProc.parent;for($i=0;$i -lt 8 -and $parent -gt 0;$i++){$p=Proc $parent;if(-not $p){break};if($p.pid -eq $rootProc.pid){return $true};$parent=$p.parent};return $false}
function BackendEntry([int]$launcherPid){$rootProc=Proc $launcherPid;$ls=Listener 8002;if(-not $rootProc -or $ls.Count -ne 1){return $null};$listenProc=Proc ([int]$ls[0]);if(-not $listenProc){return $null};$wrapper=[IO.Path]::GetFullPath((Join-Path $root 'tmp\ui-backend-test-20261205\launch_root_api_test_20261208.py'));if($rootProc.exe -ine $py -or $rootProc.cmd.IndexOf($wrapper,[StringComparison]::OrdinalIgnoreCase) -lt 0 -or $listenProc.cmd.IndexOf('launch_root_api_test_20261208.py',[StringComparison]::OrdinalIgnoreCase) -lt 0){return $null};$parent=$listenProc.parent;$found=$false;for($i=0;$i -lt 8 -and $parent -gt 0;$i++){$p=Proc $parent;if(-not $p){break};if($p.pid -eq $rootProc.pid){$found=$true;break};$parent=$p.parent};if(-not $found){return $null};return [pscustomobject]@{launcher=$rootProc;listener=$listenProc;port=8002;owner='START_AGENT_DEMO';database='LMS_DeepTutor_UI_Test';runtime=$runtime;retrieval=$retrieval;uploads=$uploads;source_fingerprint=(SourceFingerprint 'backend')}}
function TestFrontendOwned($entry){if(-not $entry -or -not $entry.launcher -or -not $entry.listener){return $false};$rootProc=Proc ([int]$entry.launcher.pid);$listenProc=Proc ([int]$entry.listener.pid);$ls=Listener 3001;if(-not $rootProc -or -not $listenProc -or $ls.Count -ne 1 -or [int]$ls[0] -ne [int]$entry.listener.pid){return $false};if($rootProc.ticks -ne [long]$entry.launcher.ticks -or $rootProc.exe -ine [string]$entry.launcher.exe -or $rootProc.cmd -cne [string]$entry.launcher.cmd -or $rootProc.cmd.IndexOf('node_modules\next\dist\bin\next',[StringComparison]::OrdinalIgnoreCase) -lt 0){return $false};if($listenProc.ticks -ne [long]$entry.listener.ticks -or $listenProc.exe -ine [string]$entry.listener.exe -or $listenProc.cmd -cne [string]$entry.listener.cmd -or $listenProc.cmd.IndexOf('node_modules\next\dist\server\lib\start-server.js',[StringComparison]::OrdinalIgnoreCase) -lt 0){return $false};$parent=$listenProc.parent;for($i=0;$i -lt 8 -and $parent -gt 0;$i++){$p=Proc $parent;if(-not $p){break};if($p.pid -eq $rootProc.pid){return $true};$parent=$p.parent};return $false}
function FrontendEntry([int]$launcherPid){$rootProc=Proc $launcherPid;$ls=Listener 3001;if(-not $rootProc -or $ls.Count -ne 1){return $null};$listenProc=Proc ([int]$ls[0]);if(-not $listenProc){return $null};if($rootProc.cmd.IndexOf('node_modules\next\dist\bin\next',[StringComparison]::OrdinalIgnoreCase) -lt 0){return $null};if($listenProc.pid -ne $rootProc.pid){$parent=$listenProc.parent;$found=$false;for($i=0;$i -lt 8 -and $parent -gt 0;$i++){$p=Proc $parent;if(-not $p){break};if($p.pid -eq $rootProc.pid){$found=$true;break};$parent=$p.parent};if(-not $found){return $null}};if($listenProc.cmd.IndexOf('node_modules\next\dist\server\lib\start-server.js',[StringComparison]::OrdinalIgnoreCase) -lt 0 -and $listenProc.cmd.IndexOf('node_modules\next\dist\bin\next',[StringComparison]::OrdinalIgnoreCase) -lt 0){return $null};return [pscustomobject]@{launcher=$rootProc;listener=$listenProc;port=3001;owner='START_AGENT_DEMO';source_fingerprint=(SourceFingerprint 'frontend')}}
function SqlPreflight{
 $preflight=Join-Path $PSScriptRoot 'agent_demo_sql_preflight.py'
 $out=@(& $py $preflight 2>&1)
 if($LASTEXITCODE -ne 0){Say ('[SQL] '+($out -join ' '));return $null}
 try{return ($out -join "`n")|ConvertFrom-Json}catch{return $null}
}
function VerifyRuntime{
 Say '[INFO] Checking required paths and local runtimes.'
 foreach($p in @($py,(Join-Path $backendDir 'main.py'),(Join-Path $root 'tmp\ui-backend-test-20261205\launch_root_api_test_20261208.py'),(Join-Path $frontendDir 'package.json'),(Join-Path $frontendDir 'node_modules\next\dist\bin\next'),(Join-Path $frontendDir 'node_modules\.bin\next.cmd'),$runtime,$retrieval,$uploads,$temp)){if(-not(Test-Path -LiteralPath $p)){Fail "Required isolated path missing: $p"}}
 if(-not(Get-Command node.exe -ErrorAction SilentlyContinue)){Fail 'Node.js is unavailable.'};if(-not(Get-Command docker.exe -ErrorAction SilentlyContinue)){Fail 'Docker CLI is unavailable.'};if(-not(Get-Command curl.exe -ErrorAction SilentlyContinue)){Fail 'curl.exe is unavailable.'}
 $env:DEEPTUTOR_DIR=Join-Path $root 'DeepTutor';$env:DEEPTUTOR_EXE=Join-Path $root 'DeepTutor\.venv\Scripts\deeptutor.exe';$env:DEEPTUTOR_RUNTIME_DIR=$runtime;$env:DEEPTUTOR_HOME=$retrieval;$env:LMS_UPLOAD_DIR=$uploads
 $cfgPath=Join-Path $PSScriptRoot 'agent_demo_runtime_preflight.py';$cfgOut=@(& $py $cfgPath 2>&1)
 if($LASTEXITCODE -ne 0){Say ('[BLOCKED] Runtime/retrieval check: '+($cfgOut -join ' '));Fail 'Isolated retrieval/runtime dependencies or ACTIVE indexes failed verification.'}
 Say ('[OK] Documented Python imports, isolated paths, and ACTIVE INT1339 indexes verified: '+($cfgOut -join ' '))
 Say '[OK] Python venv, FastAPI entrypoint, Next.js dependencies, and isolated directories exist.'
}
function EnsureSqlService{try{$s=Get-Service MSSQLSERVER -ErrorAction Stop}catch{Fail 'SQL Server service MSSQLSERVER was not found.'};if($s.Status -ne 'Running'){Say '[INFO] Starting the existing SQL Server service...';try{Start-Service MSSQLSERVER;$s.WaitForStatus('Running',[TimeSpan]::FromSeconds(30))}catch{Fail 'SQL Server did not start. Check Windows service permissions; no application was started.'}}}
function EnsureMoodle{
 $null=& docker.exe info 2>$null;if($LASTEXITCODE -ne 0){Fail 'Docker Engine is unavailable.'}
 foreach($x in @(@{name='deeptutor-moodle-db';service='db'},@{name='deeptutor-moodle';service='moodle'})){$raw=& docker.exe inspect --format '{{json .}}' $x.name 2>$null;if($LASTEXITCODE -ne 0){Fail "Expected existing Moodle container $($x.name) was not found; no container was created."};$c=$raw|ConvertFrom-Json;$labels=$c.Config.Labels;if($labels.'com.docker.compose.project' -ne 'deeptutor-moodle' -or $labels.'com.docker.compose.service' -ne $x.service){Fail "Moodle container $($x.name) ownership labels do not match."};if($c.State.Status -ne 'running'){$null=& docker.exe start $x.name 2>$null;if($LASTEXITCODE -ne 0){Fail "Could not start existing Moodle container $($x.name)."}}}
 $sw=[Diagnostics.Stopwatch]::StartNew();do{$p=& docker.exe inspect --format '{{.State.Health.Status}}' deeptutor-moodle 2>$null;$d=& docker.exe inspect --format '{{.State.Health.Status}}' deeptutor-moodle-db 2>$null;if($p -eq 'healthy' -and $d -eq 'healthy'){break};Start-Sleep -Seconds 1}while($sw.Elapsed.TotalSeconds -lt 90);if($p -ne 'healthy' -or $d -ne 'healthy'){Fail 'Existing Moodle containers did not become healthy within 90 seconds.'};$m=Http ($moodle+'/login/index.php') 8;if($m.code -ne 200){Fail 'Moodle login page did not return HTTP 200.'};Say '[OK] Existing Moodle and MariaDB containers healthy; login page HTTP 200.'
}
function EnsureOllama{
 $u='http://127.0.0.1:11434/api/tags';$r=Http $u 3
 if($r.code -ne 200){if(Get-Process -Name 'ollama*' -ErrorAction SilentlyContinue){Fail 'Ollama process exists but API is unavailable; refusing a duplicate.'};$exe=Get-Command ollama.exe -ErrorAction SilentlyContinue;if(-not $exe){Fail 'Existing Ollama executable unavailable; no install/model download attempted.'};Start-Process -FilePath $exe.Source -ArgumentList 'serve' -WindowStyle Hidden|Out-Null;$r=$null;$sw=[Diagnostics.Stopwatch]::StartNew();while($sw.Elapsed.TotalSeconds -lt 90){$r=Http $u 3;if($r.code -eq 200){break};Start-Sleep -Seconds 1}}
 if(-not $r -or $r.code -ne 200){Fail 'Ollama API did not become ready.'};$names=@((ConvertFrom-Json $r.body).models|ForEach-Object name);foreach($n in @('qwen2.5:3b','embeddinggemma:latest')){if($names -notcontains $n){Fail "Required local Ollama model '$n' is unavailable; no model was downloaded."}};Say '[OK] Ollama API and existing Qwen2.5:3b / embeddinggemma:latest models verified.'
}
function VerifyExistingApi($db){
 $open=Http ($api+'/openapi.json');$h=Http ($api+'/health/ready') 10;if($open.code -ne 200 -or $h.code -ne 200){return $false};try{$o=$open.body|ConvertFrom-Json;$ready=$h.body|ConvertFrom-Json}catch{return $false};if($o.info.title -ne 'LMS DeepTutor API'){return $false}
 $components=$ready.components;$runtimeHealthy=($components.deeptutor -eq 'available' -and $components.course_kb -eq 'available' -and $components.ollama -eq 'available' -and $components.moodle -in @('configured','unconfigured'))
  $owner=LoadState; if(TestBackendOwned $owner.backend){return $runtimeHealthy}
 $procIds=Listener 8002;if($procIds.Count -ne 1){return $false};$p=Proc ([int]$procIds[0]);if(-not $p){return $false};$wrapper=[IO.Path]::GetFullPath((Join-Path $root 'tmp\ui-backend-test-20261205\launch_root_api_test_20261208.py'))
  if($p.cmd.IndexOf($wrapper,[StringComparison]::OrdinalIgnoreCase) -lt 0){return $false}
  $parent=$p.parent;$found=$false;for($i=0;$i -lt 8 -and $parent -gt 0;$i++){$ancestor=Proc $parent;if(-not $ancestor){break};if($ancestor.exe -ieq $py -and $ancestor.cmd.IndexOf($wrapper,[StringComparison]::OrdinalIgnoreCase) -ge 0){$found=$true;break};$parent=$ancestor.parent}
  return ($runtimeHealthy -and $found)
}
function VerifyExistingFrontend{
 $homeResp=Http ($web+'/');$quick=Http ($web+'/api/quick-login');$ids=Listener 3001
 if($homeResp.code -ne 200 -or $quick.code -ne 200 -or $ids.Count -ne 1){return $false}
 $p=Proc ([int]$ids[0]);if(-not $p -or $p.exe -notmatch '(?i)\\node\.exe$'){return $false}
 $cli=[IO.Path]::GetFullPath((Join-Path $frontendDir 'node_modules\next\dist\bin\next'))
 $server=[IO.Path]::GetFullPath((Join-Path $frontendDir 'node_modules\next\dist\server\lib\start-server.js'))
 return ($p.cmd.IndexOf($cli,[StringComparison]::OrdinalIgnoreCase) -ge 0 -or $p.cmd.IndexOf($server,[StringComparison]::OrdinalIgnoreCase) -ge 0)
}
function StartApi{
 $owner=LoadState;$pids=Listener 8002
  if($pids.Count){$db=SqlPreflight;if(-not $db -or $db.database -ne 'LMS_DeepTutor_UI_Test'){Fail 'FastAPI listener exists but isolated SQL identity could not be verified.'};if(VerifyExistingApi $db){if(TestBackendOwned $owner.backend){if(TestBackendSourceCurrent $owner.backend){Say '[OK] FastAPI 8002 reused: healthy launcher-owned process and current source verified.';return};Fail 'FastAPI is launcher-owned but its source fingerprint is stale; use RESTART_AGENT_DEMO.bat.'};Fail 'FastAPI is healthy but externally owned. It was not claimed; stop it through its verified owner before START.'};Fail ('Port 8002 is occupied by an unverified process (PID '+($pids -join ',')+'); it was not terminated.')}
 $env:LMS_DB_SERVER='localhost';$env:LMS_DB_NAME='LMS_DeepTutor_UI_Test';$env:LMS_DB_DRIVER='ODBC Driver 17 for SQL Server';$env:LMS_UPLOAD_DIR=$uploads;$env:LMS_FASTAPI_URL=$api;$env:MOODLE_BASE_URL=$moodle;$env:DEEPTUTOR_DIR=Join-Path $root 'DeepTutor';$env:DEEPTUTOR_EXE=Join-Path $root 'DeepTutor\.venv\Scripts\deeptutor.exe';$env:DEEPTUTOR_RUNTIME_DIR=$runtime;$env:DEEPTUTOR_HOME=$retrieval;$env:OLLAMA_BASE_URL='http://127.0.0.1:11434';$env:OLLAMA_MODEL='qwen2.5:3b';$env:OLLAMA_TIMEOUT_SECONDS='120';$env:LEARNING_GENERATION_PROVIDER='ollama';$env:LEARNING_GENERATION_MODEL='qwen2.5:3b';$env:LEARNING_GENERATION_PROVIDER_TIMEOUT_SECONDS='120';$env:LEARNING_REQUEST_TIMEOUT_SECONDS='150';$env:DEMO_CHAT_PROVIDER='ollama';$env:DEMO_CHAT_MODEL='qwen2.5:3b';$env:DEMO_CHAT_FALLBACK='none';$env:DEMO_QUICK_LOGIN_ENABLED='true';$env:DEMO_QUICK_LOGIN_PYTHON=$py;$env:DEMO_QUICK_LOGIN_MODULE_DIR=$backendDir;$env:DEMO_DPAPI_SECRET_DIR=Join-Path $env:LOCALAPPDATA 'DeepTutor\demo-accounts';$env:PYTHONUTF8='1';$env:PYTHONIOENCODING='utf-8';$env:PYTHONDONTWRITEBYTECODE='1';$env:PYTHON_DOTENV_DISABLED='1'
 $p=Start-Process -FilePath $py -ArgumentList @('-B',(Join-Path $root 'tmp\ui-backend-test-20261205\launch_root_api_test_20261208.py')) -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput (Join-Path $stateDir 'fastapi.stdout.log') -RedirectStandardError (Join-Path $stateDir 'fastapi.stderr.log') -PassThru
  Start-Sleep -Milliseconds 250;$id=Proc $p.Id;if(-not $id){Fail 'FastAPI process identity could not be captured.'}
  try{$owner=LoadState;$owner.backend=[pscustomobject]@{launcher=$id;listener=$null;port=8002;owner='START_AGENT_DEMO';database='LMS_DeepTutor_UI_Test';runtime=$runtime;retrieval=$retrieval;uploads=$uploads;source_fingerprint=(SourceFingerprint 'backend')};SaveState $owner;$sw=[Diagnostics.Stopwatch]::StartNew();do{$h=Http ($api+'/openapi.json') 3;if($h.code -eq 200 -and (VerifyExistingApi (SqlPreflight))){$entry=BackendEntry $p.Id;if(-not $entry){Fail 'FastAPI is responding but its launcher/listener ownership tree could not be verified.'};$owner=LoadState;$owner.backend=$entry;SaveState $owner;Say '[OK] FastAPI 8002 started with isolated wrapper, SQL identity, current source fingerprint, and process ownership verified.';return};Start-Sleep -Seconds 1}while($sw.Elapsed.TotalSeconds -lt 90);Fail 'FastAPI did not become ready within 90 seconds. See logs/agent-demo/fastapi.stderr.log.'}catch{$created=$false;try{$created=StopStartupAttempt $id 8002 (Join-Path $root 'tmp\ui-backend-test-20261205\launch_root_api_test_20261208.py') 'launch_root_api_test_20261208.py'}catch{};if($created){$owner=LoadState;if($owner.backend -and [int]$owner.backend.launcher.pid -eq $id.pid){$owner.backend=$null;SaveState $owner};Say '[CLEANUP] Failed FastAPI startup: only the process tree created by this attempt was stopped.'}else{Say '[BLOCKED] Failed FastAPI startup could not be safely cleaned up; ownership record retained.'};throw}
}
function StartFrontend{
 $owner=LoadState;$pids=Listener 3001
  if($pids.Count){if($pids.Count -ne 1){Fail 'Multiple listeners occupy port 3001; none was terminated.'};$p=Proc ([int]$pids[0]);$homeResp=Http ($web+'/');$quick=Http ($web+'/api/quick-login');$cmdNeedle=[IO.Path]::GetFullPath((Join-Path $frontendDir 'node_modules\next\dist\bin\next'))
  $serverNeedle=[IO.Path]::GetFullPath((Join-Path $frontendDir 'node_modules\next\dist\server\lib\start-server.js'))
   if($p -and $p.exe -match '(?i)\\node\.exe$' -and ($p.cmd.IndexOf($cmdNeedle,[StringComparison]::OrdinalIgnoreCase) -ge 0 -or $p.cmd.IndexOf($serverNeedle,[StringComparison]::OrdinalIgnoreCase) -ge 0) -and $homeResp.code -eq 200 -and $quick.code -eq 200){if(TestFrontendOwned $owner.frontend){if(TestFrontendSourceCurrent $owner.frontend){Say '[OK] React 3001 reused: healthy launcher-owned process and current source verified.';return};Fail 'React is launcher-owned but its source fingerprint is stale; use RESTART_AGENT_DEMO.bat.'};Fail 'React is healthy but externally owned. It was not claimed; stop it through its verified owner before START.'}
  Fail ('Port 3001 is occupied by an unverified process (PID '+$pids[0]+'); it was not terminated.')
 }
 $env:LMS_FASTAPI_URL=$api;$env:DEEPTUTOR_AGENT_TEST='true';$env:DEMO_QUICK_LOGIN_ENABLED='true';$env:DEMO_QUICK_LOGIN_PYTHON=$py;$env:DEMO_QUICK_LOGIN_MODULE_DIR=$backendDir;$env:DEMO_QUICK_LOGIN_HOST='127.0.0.1';$env:DEMO_QUICK_LOGIN_PORT='3001';$env:DEMO_DPAPI_SECRET_DIR=Join-Path $env:LOCALAPPDATA 'DeepTutor\demo-accounts';$env:TEMP=$temp;$env:TMP=$temp;$env:NEXT_TELEMETRY_DISABLED='1';$env:PYTHONUTF8='1'
 $node=(Get-Command node.exe).Source;$cli=Join-Path $frontendDir 'node_modules\next\dist\bin\next';$out=Join-Path $stateDir 'react.stdout.log';$err=Join-Path $stateDir 'react.stderr.log';$p=Start-Process -FilePath $node -ArgumentList @($cli,'dev','--webpack','--hostname','127.0.0.1','--port','3001') -WorkingDirectory $frontendDir -WindowStyle Hidden -RedirectStandardOutput $out -RedirectStandardError $err -PassThru
  Start-Sleep -Milliseconds 250;$id=Proc $p.Id;if(-not $id){Fail 'React process identity could not be captured.'};try{$owner=LoadState;$owner.frontend=[pscustomobject]@{launcher=$id;listener=$null;port=3001;owner='START_AGENT_DEMO';source_fingerprint=(SourceFingerprint 'frontend')};SaveState $owner;$sw=[Diagnostics.Stopwatch]::StartNew();do{$h=Http ($web+'/') 5;$q=Http ($web+'/api/quick-login') 5;if($h.code -eq 200 -and $q.code -eq 200){$entry=FrontendEntry $p.Id;if($entry){$owner=LoadState;$owner.frontend=$entry;SaveState $owner;Say '[OK] React Agent UI 3001 ready; Next lineage and current source fingerprint verified.';return}};Start-Sleep -Seconds 2}while($sw.Elapsed.TotalSeconds -lt 150);Fail 'React did not become ready within 150 seconds. See logs/agent-demo/react.stderr.log.'}catch{$created=$false;try{$created=StopStartupAttempt $id 3001 'node_modules\next\dist\bin\next' 'node_modules\next\dist\server\lib\start-server.js'}catch{};if($created){$owner=LoadState;if($owner.frontend -and [int]$owner.frontend.launcher.pid -eq $id.pid){$owner.frontend=$null;SaveState $owner};Say '[CLEANUP] Failed React startup: only the process tree created by this attempt was stopped.'}else{Say '[BLOCKED] Failed React startup could not be safely cleaned up; ownership record retained.'};throw}
}
function StopOwned{
 $s=LoadState;$ok=$true
 $backendEntry=$s.backend
 if(-not $backendEntry){Say '[SKIP] FastAPI: no Agent launcher ownership record.'}
  elseif(-not (Proc ([int]$backendEntry.launcher.pid)) -and -not (Proc ([int]$backendEntry.listener.pid))){Say '[OK] FastAPI: already stopped.';$s.backend=$null}
  elseif(-not $backendEntry.listener -and $backendEntry.launcher -and $backendEntry.launcher.exe -ieq $py -and $backendEntry.database -eq 'LMS_DeepTutor_UI_Test' -and $backendEntry.runtime -eq $runtime -and $backendEntry.retrieval -eq $retrieval -and $backendEntry.uploads -eq $uploads -and (StopStartupAttempt $backendEntry.launcher 8002 (Join-Path $root 'tmp\ui-backend-test-20261205\launch_root_api_test_20261208.py') 'launch_root_api_test_20261208.py')){Say '[OK] FastAPI: cleaned up only the verified launcher-owned startup tree.';$s.backend=$null}
  elseif(TestBackendOwned $backendEntry){$listenerId=[int]$backendEntry.listener.pid;$launcherId=[int]$backendEntry.launcher.pid;Stop-Process -Id $listenerId -ErrorAction Stop;if($launcherId -ne $listenerId -and (Proc $launcherId)){Stop-Process -Id $launcherId -ErrorAction SilentlyContinue};Say ('[OK] FastAPI: stopped Agent-owned Python process tree on 8002 (PID '+$listenerId+').');$s.backend=$null}
 else{Say '[BLOCKED] FastAPI identity/port ownership changed; process left running.';$ok=$false}
 $frontendEntry=$s.frontend
 if(-not $frontendEntry){Say '[SKIP] React: no Agent launcher ownership record.'}
 elseif($frontendEntry.listener -and (TestFrontendOwned $frontendEntry)){
  $listenerId=[int]$frontendEntry.listener.pid;$launcherId=[int]$frontendEntry.launcher.pid
  Stop-Process -Id $listenerId -ErrorAction Stop
  if($launcherId -ne $listenerId -and (Proc $launcherId)){Stop-Process -Id $launcherId -ErrorAction SilentlyContinue}
  Say ('[OK] React: stopped Agent-owned Next process tree on 3001 (PID '+$listenerId+').');$s.frontend=$null
 }
 elseif(-not (Proc ([int]$frontendEntry.launcher.pid))){Say '[OK] React: already stopped.';$s.frontend=$null}
 elseif(-not $frontendEntry.listener -and $frontendEntry.launcher.exe -ieq (Get-Command node.exe).Source -and (StopStartupAttempt $frontendEntry.launcher 3001 'node_modules\next\dist\bin\next' 'node_modules\next\dist\server\lib\start-server.js')){Say '[OK] React: cleaned up only the verified launcher-owned startup tree.';$s.frontend=$null}
 else{Say '[BLOCKED] React process tree or port ownership changed; process left running.';$ok=$false}
 SaveState $s;return $ok
}
$mutex=$null
try{
 $mutex=New-Object Threading.Mutex($false,'Local\DeepTutorAgentDemoLauncher');if(-not $mutex.WaitOne(0)){Fail 'Another Agent launcher action is already running.'}
 Say "DeepTutor Agent demo — $Action"
 if($Action -eq 'Stop'){if(-not(StopOwned)){Fail 'Ownership verification failed for at least one process. Shared services were left untouched.'};Say '[OK] Moodle, SQL Server, Ollama, databases, retrieval indexes, and uploads were not stopped or changed.';exit 0}
 if($Action -eq 'Restart'){VerifyRuntime;$db=SqlPreflight;if(-not $db -or $db.server -ne 'ACER' -or $db.database -ne 'LMS_DeepTutor_UI_Test' -or -not $db.schema_ok){Fail 'Restart requires the verified isolated SQL identity/schema; shared services were not changed.'};if(-not(StopOwned)){Fail 'Restart stopped only verified owned applications; another process failed identity checks.'};if((Listener 8002).Count -or (Listener 3001).Count){Fail 'Restart will not terminate an unowned process occupying an app port.'};StartApi;StartFrontend;$db=SqlPreflight;if(-not $db -or $db.database -ne 'LMS_DeepTutor_UI_Test' -or (Http ($api+'/openapi.json')).code -ne 200 -or (Http ($api+'/health/ready') 10).code -ne 200 -or (Http ($web+'/')).code -ne 200){Fail 'Restart final identity/source/health check failed.'};$s=LoadState;if(-not(TestBackendOwned $s.backend) -or -not(TestBackendSourceCurrent $s.backend) -or -not(TestFrontendOwned $s.frontend) -or -not(TestFrontendSourceCurrent $s.frontend)){Fail 'Restart ownership/source activation verification failed.'};Say '[OK] RESTART refreshed only launcher-owned FastAPI and React; SQL Server, Moodle, and Ollama stayed running.';exit 0}
 VerifyRuntime
 if($Action -eq 'Start'){
  EnsureSqlService
  $db=SqlPreflight;if(-not $db -or $db.database -ne 'LMS_DeepTutor_UI_Test' -or -not $db.schema_ok){Fail 'Read-only SQL identity/schema preflight failed. Application startup was stopped.'}
  Say "[OK] SQL $($db.server) / $($db.database) verified by read-only query; schema ready. Existing attempts=$($db.attempts), artifacts=$($db.artifacts)."
  EnsureMoodle;EnsureOllama
  StartApi;StartFrontend
  $db=SqlPreflight;if(-not $db -or $db.database -ne 'LMS_DeepTutor_UI_Test'){Fail 'Post-start SQL identity check failed.'};$a=Http ($api+'/openapi.json');$ready=Http ($api+'/health/ready') 10;$w=Http ($web+'/');$q=Http ($web+'/api/quick-login');if($a.code -ne 200 -or $ready.code -ne 200 -or $w.code -ne 200 -or $q.code -ne 200){Fail 'Final HTTP/API identity verification failed.'}
  Say '[OK] Final checks: FastAPI 8002, React 3001, Agent Quick Login, and isolated SQL identity.'
  Start-Process $web;Say '[OK] Browser opened at http://127.0.0.1:3001/'
  Say 'DEEPTUTOR AGENT DEMO — SẴN SÀNG';Say 'React: http://127.0.0.1:3001/  | FastAPI: http://127.0.0.1:8002/docs';Say 'Moodle: http://127.0.0.1:8088/login/index.php  | SQL: LMS_DeepTutor_UI_Test';Say 'Đăng nhập Student A hoặc Student B bằng Quick Login; các dịch vụ dùng chung sẽ không bị STOP_AGENT_DEMO dừng.'
 }else{
  $sqlSvc=Get-Service MSSQLSERVER -ErrorAction SilentlyContinue
  $sql=SqlPreflight
  $dbOk=($sql -and $sql.database -eq 'LMS_DeepTutor_UI_Test' -and $sql.schema_ok)
  $dbStatus='BLOCKED';$dbName='unverified';$sqlStatus='unverified';$serviceStatus='missing'
  if($dbOk){$dbStatus='OK';$sqlStatus='ready'}
  if($sql){$dbName=[string]$sql.database}
  if($sqlSvc){$serviceStatus=[string]$sqlSvc.Status}
  Say ("[$dbStatus] SQL Server: service=$serviceStatus; database=$dbName; schema=$sqlStatus")
   $moodleUrl="$moodle/login/index.php"
   $ollamaUrl='http://127.0.0.1:11434/api/tags'
   $apiUrl="$api/openapi.json"
   $webUrl="$web/"
   $services=@(
    [pscustomobject]@{name='Moodle';url=$moodleUrl;port=8088},
    [pscustomobject]@{name='Ollama';url=$ollamaUrl;port=11434},
    [pscustomobject]@{name='FastAPI';url=$apiUrl;port=8002},
    [pscustomobject]@{name='React';url=$webUrl;port=3001}
   )
  foreach($n in $services){
   $resp=Http $n.url
    $serviceMessage="$($n.name) port $($n.port) HTTP $($resp.code)"
    if($n.name -eq 'FastAPI'){
      $verified=$false;$state=LoadState
      if($dbOk -and $resp.code -eq 200){$verified=VerifyExistingApi $sql}
      if($verified){$serviceMessage+='; isolated identity verified'} else {$serviceMessage+='; identity/config unverified'}
      if(TestBackendOwned $state.backend){if(TestBackendSourceCurrent $state.backend){$serviceMessage+='; healthy launcher-owned; latest backend source fingerprint matches'}else{$serviceMessage+='; healthy launcher-owned; STALE backend source fingerprint'}}
      elseif($verified){if($state.backend){$serviceMessage+='; healthy external; stale ownership record retained'}else{$serviceMessage+='; healthy external; ownership/source version unknown'}}
      elseif($resp.code -eq 0){$serviceMessage+='; unavailable';if($state.backend){$serviceMessage+='; stale ownership record'}}
      elseif($state.backend){$serviceMessage+='; stale/unverified ownership record'}
     }
     if($n.name -eq 'React'){
      $state=LoadState;$verified=($resp.code -eq 200 -and (VerifyExistingFrontend))
      if($verified){$serviceMessage+='; Agent UI/proxy configuration verified'} else {$serviceMessage+='; Agent UI configuration unverified'}
      if(TestFrontendOwned $state.frontend){if(TestFrontendSourceCurrent $state.frontend){$serviceMessage+='; healthy launcher-owned; latest frontend source fingerprint matches'}else{$serviceMessage+='; healthy launcher-owned; STALE frontend source fingerprint'}}
      elseif($verified){if($state.frontend){$serviceMessage+='; healthy external; stale ownership record retained'}else{$serviceMessage+='; healthy external; ownership/source version unknown'}}
      elseif($resp.code -eq 0){$serviceMessage+='; unavailable';if($state.frontend){$serviceMessage+='; stale ownership record'}}
      elseif($state.frontend){$serviceMessage+='; stale/unverified ownership record'}
     }
     if($n.name -eq 'Ollama' -and $resp.code -eq 200){
     try{$tags=@((ConvertFrom-Json $resp.body).models|ForEach-Object name);if($tags -contains 'qwen2.5:3b' -and $tags -contains 'embeddinggemma:latest'){$serviceMessage+='; required local models present'}else{$serviceMessage+='; required local model missing'}}catch{$serviceMessage+='; model tags unreadable'}
    }
   Say $serviceMessage
  }
  if($dbOk){
   $serverName=$sql.server
   $databaseName=$sql.database
    $message="SQL identity verified: $serverName / $databaseName"
   Say $message
  }
  if(-not $dbOk){Say "SQL database identity was not verified."}
 }
 exit 0
} catch {
 $message=[string]$_.Exception.Message
 Say ("[ERROR] " + $message)
 exit 1
} finally {
 if($mutex){try{$mutex.ReleaseMutex()}catch{};$mutex.Dispose()}
}
