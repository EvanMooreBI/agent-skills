[CmdletBinding()]
# The default tables are invented test data. Pass -TablesPath to use your own generator tables.
param([string]$TablesPath)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$skillRoot=Split-Path $PSScriptRoot -Parent
$conversionPath = Join-Path $PSScriptRoot 'fixtures/dismounted-cavalry-stands.csv'
if(-not $TablesPath){$TablesPath=Join-Path $PSScriptRoot 'fixtures/synthetic-tables'}
$temp=Join-Path ([IO.Path]::GetTempPath()) ('bff-e2e-'+[guid]::NewGuid().ToString('N'))
try{
    [IO.Directory]::CreateDirectory($temp)|Out-Null
    & pwsh -NoProfile -File (Join-Path $skillRoot 'scripts/Generate-BrigadeFireAndFuryLabels.ps1') -RequestPath (Join-Path $PSScriptRoot 'fixtures/request-mid-war.json') -OutputDirectory $temp -DismountedConversionPath $conversionPath -TablesPath $TablesPath
    if($LASTEXITCODE -ne 0){throw 'Public generator failed.'}
    $pdf=@(Get-ChildItem $temp -Filter '*.pdf');$csv=@(Get-ChildItem $temp -Filter '*.csv')
    if($pdf.Count -ne 1 -or $csv.Count -ne 1){throw "Expected one PDF and one CSV; found $($pdf.Count) and $($csv.Count)."}
    $rows=@(Import-Csv $csv[0].FullName)
    if($rows.Count -lt 50){throw 'Generation log is unexpectedly short.'}
    if(-not($rows|Where-Object{$_.RecordType -eq 'Validation' -and $_.Step -eq 'PDF'})){throw 'PDF validation record is missing.'}
    if(-not($rows|Where-Object{$_.RecordType -eq 'BalanceDecision'})){throw 'Balance decision is missing.'}
    $collisionFailed=$false
    try{& pwsh -NoProfile -File (Join-Path $skillRoot 'scripts/Generate-BrigadeFireAndFuryLabels.ps1') -RequestPath (Join-Path $PSScriptRoot 'fixtures/request-mid-war.json') -OutputDirectory $temp -DismountedConversionPath $conversionPath -TablesPath $TablesPath;if($LASTEXITCODE -ne 0){$collisionFailed=$true}}catch{$collisionFailed=$true}
    if(-not $collisionFailed){throw 'Existing output collision was not rejected.'}
    if(@(Get-ChildItem $temp -Filter '*.pdf').Count -ne 1 -or @(Get-ChildItem $temp -Filter '*.csv').Count -ne 1){throw 'Collision handling changed published files.'}
    "TEST|end-to-end|PASS|pdf=$($pdf[0].Length) logRows=$($rows.Count)"

    $noTables=Join-Path $temp 'no-tables';$noTablesOutput=Join-Path $temp 'no-tables-output'
    [void][IO.Directory]::CreateDirectory($noTables);[void][IO.Directory]::CreateDirectory($noTablesOutput)
    # CI consoles add ANSI color codes and can wrap the error mid-word, so compare the plain text with all whitespace removed.
    $env:NO_COLOR='1'
    try{$message=& pwsh -NoProfile -File (Join-Path $skillRoot 'scripts/Generate-BrigadeFireAndFuryLabels.ps1') -RequestPath (Join-Path $PSScriptRoot 'fixtures/request-mid-war.json') -OutputDirectory $noTablesOutput -DismountedConversionPath $conversionPath -TablesPath $noTables 2>&1}finally{Remove-Item Env:NO_COLOR}
    if($LASTEXITCODE -eq 0){throw 'A random run without generator tables did not fail.'}
    $messageText=(($message -join ' ') -replace "`e\[[0-9;]*m",'')
    if(($messageText -replace '\s','') -notmatch 'Setupyourrulebooktables'){throw "Missing-tables message does not point to setup: $messageText"}
    if(@(Get-ChildItem -LiteralPath $noTablesOutput).Count -ne 0){throw 'A failed random run published files.'}
    "TEST|random-without-tables-stops-with-setup-message|PASS"

    $fixedOutput=Join-Path $temp 'fixed-output';[IO.Directory]::CreateDirectory($fixedOutput)|Out-Null
    & pwsh -NoProfile -File (Join-Path $skillRoot 'scripts/Generate-BrigadeFireAndFuryLabels.ps1') -RequestPath (Join-Path $PSScriptRoot 'fixtures/request-fixed-historical.json') -OutputDirectory $fixedOutput -DismountedConversionPath $conversionPath
    if($LASTEXITCODE -ne 0){throw 'Fixed-roster public generator failed.'}
    $delivery=@(Get-ChildItem -LiteralPath $fixedOutput -Directory)
    if($delivery.Count -ne 1){throw "Expected one fixed-roster delivery folder; found $($delivery.Count)."}
    $fixedPdf=@(Get-ChildItem -LiteralPath $delivery[0].FullName -Filter '*.pdf');$fixedManifest=@(Get-ChildItem -LiteralPath $delivery[0].FullName -Filter '*.json')
    if($fixedPdf.Count -ne 1 -or $fixedManifest.Count -ne 1){throw 'Fixed-roster delivery is missing its PDF or normalized manifest.'}
    $manifest=Get-Content -LiteralPath $fixedManifest[0].FullName -Raw|ConvertFrom-Json
    if(@($manifest.brigades).Count -ne 22 -or @($manifest.standaloneArtillery).Count -ne 9 -or $manifest.divisions[0].name -ne '1st Division'){throw 'Fixed-roster manifest content is invalid.'}
    "TEST|fixed-end-to-end|PASS|pdf=$($fixedPdf[0].Length) brigades=$(@($manifest.brigades).Count) standalone=$(@($manifest.standaloneArtillery).Count)"

    $leaderRequest=Get-Content (Join-Path $PSScriptRoot 'fixtures/request-fixed-historical.json') -Raw|ConvertFrom-Json
    foreach($collection in 'corps','divisions','brigades'){
        $leaderRequest.$collection[0]|Add-Member -NotePropertyName exceptionalLeader -NotePropertyValue $true
    }
    $leaderRequestPath=Join-Path $temp 'exceptional-request.json'
    [IO.File]::WriteAllText($leaderRequestPath,($leaderRequest|ConvertTo-Json -Depth 20),[Text.UTF8Encoding]::new($false))
    $leaderOutput=Join-Path $temp 'exceptional-output';[IO.Directory]::CreateDirectory($leaderOutput)|Out-Null
    & pwsh -NoProfile -File (Join-Path $skillRoot 'scripts/Generate-BrigadeFireAndFuryLabels.ps1') -RequestPath $leaderRequestPath -OutputDirectory $leaderOutput -DismountedConversionPath $conversionPath
    if($LASTEXITCODE -ne 0){throw 'Exceptional fixed-roster public generator failed.'}
    $leaderDelivery=@(Get-ChildItem -LiteralPath $leaderOutput -Directory)
    if($leaderDelivery.Count -ne 1){throw 'Expected one exceptional fixed-roster delivery folder.'}
    $leaderManifests=@(Get-ChildItem -LiteralPath $leaderDelivery[0].FullName -Filter '*.json')
    if($leaderManifests.Count -ne 1){throw 'Expected one exceptional fixed-roster manifest.'}
    $leaderManifest=Get-Content -LiteralPath $leaderManifests[0].FullName -Raw|ConvertFrom-Json
    foreach($collection in 'corps','divisions','brigades'){
        if(-not $leaderManifest.$collection[0].exceptionalLeader -or $leaderManifest.$collection[1].exceptionalLeader){throw "Exceptional leader values changed in $collection."}
    }
    "TEST|exceptional-fixed-end-to-end|PASS|corps=True divisions=True brigades=True omitted=False"
    foreach($case in 'unassigned-only','standalone-only','mixed-unassigned') {
        $caseOutput=Join-Path $temp $case;[void][IO.Directory]::CreateDirectory($caseOutput)
        $caseConversion = if ($case -eq 'standalone-only') { Join-Path $temp 'unavailable.csv' } else { $conversionPath }
        & pwsh -NoProfile -File (Join-Path $skillRoot 'scripts/Generate-BrigadeFireAndFuryLabels.ps1') -RequestPath (Join-Path $PSScriptRoot "fixtures/request-$case.json") -OutputDirectory $caseOutput -DismountedConversionPath $caseConversion
        if($LASTEXITCODE -ne 0){throw "Public $case generation failed"}
        $casePdf=@(Get-ChildItem -LiteralPath $caseOutput -Recurse -Filter '*.pdf');$caseJson=@(Get-ChildItem -LiteralPath $caseOutput -Recurse -Filter '*.json')
        if($casePdf.Count -ne 1 -or $caseJson.Count -ne 1){throw "Incomplete $case delivery"}
        $normalized=Get-Content -LiteralPath $caseJson[0].FullName -Raw|ConvertFrom-Json
        if($case -eq 'standalone-only') {if(@($normalized.standaloneArtillery).Count -ne 2){throw 'Standalone-only records changed'}}
        elseif(@($normalized.unassignedBrigades).Count -lt 4){throw 'Unassigned brigade records missing'}
        "TEST|public-$case|PASS"
    }

    $rejectOutput = Join-Path $temp 'rejected-conversion'
    [void][IO.Directory]::CreateDirectory($rejectOutput)
    $existingPdf = Join-Path $rejectOutput 'existing.pdf'
    $existingJson = Join-Path $rejectOutput 'existing.json'
    [IO.File]::WriteAllText($existingPdf, 'original PDF')
    [IO.File]::WriteAllText($existingJson, 'original manifest')
    $negativeInputs = @(
        @{ Name = 'missing'; Rows = $null; Error = 'require a conversion CSV' }
        @{ Name = 'malformed'; Rows = "9,4,2"; Error = 'Invalid conversion' }
        @{ Name = 'duplicate'; Rows = "9,4`n9,5"; Error = 'Duplicate mounted stand count' }
        @{ Name = 'unmapped'; Rows = '2,2'; Error = '9 mounted stands' }
    )
    foreach ($test in $negativeInputs) {
        $badConversion = Join-Path $temp "$($test.Name).csv"
        if ($null -ne $test.Rows) {
            [IO.File]::WriteAllText($badConversion, "cavalry_stands,dismounted_stands`n$($test.Rows)`n")
        }
        $failure = & pwsh -NoProfile -File (Join-Path $skillRoot 'scripts/Generate-BrigadeFireAndFuryLabels.ps1') -RequestPath (Join-Path $PSScriptRoot 'fixtures/request-unassigned-only.json') -OutputDirectory $rejectOutput -DismountedConversionPath $badConversion 2>&1
        if ($LASTEXITCODE -eq 0 -or (($failure -join ' ') -notmatch $test.Error)) {
            throw "Unexpected result for $($test.Name) conversion: $failure"
        }
        if (@(Get-ChildItem -LiteralPath $rejectOutput -Force).Count -ne 2 -or
            [IO.File]::ReadAllText($existingPdf) -ne 'original PDF' -or
            [IO.File]::ReadAllText($existingJson) -ne 'original manifest') {
            throw "The $($test.Name) conversion changed the output directory."
        }
        "TEST|reject-$($test.Name)-conversion|PASS"
    }
}finally{if(Test-Path $temp){Remove-Item $temp -Recurse -Force}}
