$ErrorActionPreference = 'Stop'
# PowerShell Core ships with Roslyn.
[Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree].Assembly.FullName
$entries = (Get-Content -Raw -Encoding utf8 DeepTutor_Knowledge_Bank_v1/knowledge_bank.json | ConvertFrom-Json).entries
$found = 0
foreach ($entry in $entries) {
    if ($entry.example.text -match '(?s)^```csharp\n(.+)\n```$') {
        $tree = [Microsoft.CodeAnalysis.CSharp.CSharpSyntaxTree]::ParseText($Matches[1])
        $errors = @($tree.GetDiagnostics() | Where-Object Severity -eq Error)
        if ($errors.Count) {throw "Syntax error $($entry.id)"}
        "Roslyn syntax OK $($entry.id)"
        $found++
    }
}
if (!$found) {throw 'No C# examples found'}
