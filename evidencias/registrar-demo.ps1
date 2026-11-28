$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$evidence = $PSScriptRoot

Push-Location $root
try {
    docker compose up -d
    if ($LASTEXITCODE -ne 0) {
        throw "Não foi possível iniciar o ElasticMQ."
    }

    Start-Sleep -Seconds 5
    python .\verificar_fila.py 2>&1 |
        Out-File -FilePath (Join-Path $evidence "fila-inicial.txt") -Encoding utf8
    if ($LASTEXITCODE -ne 0) {
        throw "Não foi possível verificar as filas. Confira se o ElasticMQ iniciou."
    }

    python .\limpar_filas.py
    if ($LASTEXITCODE -ne 0) {
        throw "Não foi possível limpar as filas para iniciar a demonstração."
    }

    $saida1 = Join-Path $evidence "consumidor-1.txt"
    $erro1 = Join-Path $evidence "consumidor-1-erro.txt"
    $saida2 = Join-Path $evidence "consumidor-2.txt"
    $erro2 = Join-Path $evidence "consumidor-2-erro.txt"
    $argumentos = @("-u", "consumidor.py", "--duration-seconds", "75")

    $consumidor1 = Start-Process -FilePath "python" -ArgumentList $argumentos `
        -WorkingDirectory $root -RedirectStandardOutput $saida1 `
        -RedirectStandardError $erro1 -PassThru
    $consumidor2 = Start-Process -FilePath "python" -ArgumentList $argumentos `
        -WorkingDirectory $root -RedirectStandardOutput $saida2 `
        -RedirectStandardError $erro2 -PassThru

    Start-Sleep -Seconds 2
    python -u .\produtor.py 2>&1 |
        Out-File -FilePath (Join-Path $evidence "produtor.txt") -Encoding utf8
    if ($LASTEXITCODE -ne 0) {
        throw "O produtor não conseguiu publicar as mensagens."
    }

    $consumidor1.WaitForExit()
    $consumidor2.WaitForExit()
    $erro1Texto = Get-Content $erro1 -Raw
    $erro2Texto = Get-Content $erro2 -Raw
    if (-not [string]::IsNullOrWhiteSpace($erro1Texto) -or
        -not [string]::IsNullOrWhiteSpace($erro2Texto)) {
        throw "Um consumidor registrou erro. Confira os arquivos *-erro.txt."
    }
    Remove-Item -LiteralPath $erro1, $erro2

    foreach ($arquivoSaida in @($saida1, $saida2)) {
        if ((Get-Content $arquivoSaida -Raw) -notmatch "Consumidor encerrado; PID=") {
            throw "Um consumidor não encerrou normalmente. Confira sua saída e erro."
        }
    }

    $linhas = @(Get-Content $saida1) + @(Get-Content $saida2)
    $linhasOrdenadas = $linhas | Sort-Object {
        [DateTimeOffset]::Parse(([regex]::Match($_, "^\S+")).Value)
    }
    $arquivoConsumidores = Join-Path $evidence "consumidores.txt"
    $linhasOrdenadas | Set-Content $arquivoConsumidores -Encoding utf8

    python .\verificar_fila.py 2>&1 |
        Out-File -FilePath (Join-Path $evidence "fila-final.txt") -Encoding utf8
    if ($LASTEXITCODE -ne 0) {
        throw "Não foi possível registrar o estado final das filas."
    }

    $textoProdutor = Get-Content (Join-Path $evidence "produtor.txt") -Raw
    if ($textoProdutor -notmatch "Total: 21 mensagens") {
        throw "O produtor não confirmou o envio das 21 mensagens."
    }

    $textoConsumidores = Get-Content $arquivoConsumidores -Raw
    $confirmacoes = [regex]::Matches($textoConsumidores, "ACK; ReceiptHandle confirmado")
    if ($confirmacoes.Count -ne 20) {
        throw "Esperadas 20 confirmações; encontradas $($confirmacoes.Count)."
    }

    $tentativasInvalidas = [regex]::Matches(
        $textoConsumidores,
        "FALHA; mensagem mantida na fila; tentativa=(\d+)"
    )
    $numerosTentativas = @(
        $tentativasInvalidas | ForEach-Object { [int]$_.Groups[1].Value } |
            Sort-Object -Unique
    )
    if ($tentativasInvalidas.Count -ne 3 -or ($numerosTentativas -join ",") -ne "1,2,3") {
        throw "Não foram registradas exatamente as três tentativas inválidas."
    }

    $pids = [regex]::Matches($textoConsumidores, "Consumidor iniciado; PID=(\d+)")
    $pidsUnicos = @($pids | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique)
    if ($pidsUnicos.Count -ne 2) {
        throw "A evidência não contém dois PIDs de consumidores distintos."
    }

    $textoFilaFinal = Get-Content (Join-Path $evidence "fila-final.txt") -Raw
    if ($textoFilaFinal -notmatch "guias-dlq:.*disponiveis=1;") {
        throw "A mensagem inválida não foi encontrada na DLQ."
    }

    Write-Host "Evidencias gravadas em $evidence"
}
finally {
    Pop-Location
}
