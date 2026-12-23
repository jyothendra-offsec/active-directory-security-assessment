# Parse every lab script with PowerShell's own parser, then lint it if
# PSScriptAnalyzer is installed. Write-Host is allowed: the scripts use it only
# for operator messages. Nothing in scripts/ is executed.
# Run: pwsh tests/check_powershell.ps1
$ErrorActionPreference='Stop'
$failed=$false
$lint=[bool](Get-Module -ListAvailable PSScriptAnalyzer)
foreach($file in Get-ChildItem (Join-Path $PSScriptRoot '../scripts') -Filter *.ps1 | Sort-Object Name){
 $tokens=$null; $errors=$null
 [void][Management.Automation.Language.Parser]::ParseFile($file.FullName,[ref]$tokens,[ref]$errors)
 $found=@($errors | ForEach-Object { "line $($_.Extent.StartLineNumber): $($_.Message)" })
 if($lint){$found+=@(Invoke-ScriptAnalyzer -Path $file.FullName -ExcludeRule PSAvoidUsingWriteHost | ForEach-Object { "line $($_.Line): $($_.RuleName)" })}
 if($found.Count){$failed=$true; "FAIL  $($file.Name)"; $found | ForEach-Object { "      $_" }}
 else{"PASS  $($file.Name)"}
}
if($lint){"Parsed and linted with PSScriptAnalyzer $((Get-Module PSScriptAnalyzer).Version) (PSAvoidUsingWriteHost excluded)"}
else{'Parsed only. Install PSScriptAnalyzer to lint as well.'}
exit [int]$failed
