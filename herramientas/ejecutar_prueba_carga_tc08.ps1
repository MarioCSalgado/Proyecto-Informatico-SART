param(
    [ValidateSet("vista-red", "api")]
    [string]$Escenario = "vista-red",
    [ValidateRange(1, 300)]
    [int]$DuracionSegundos = 300,
    [string]$UrlAplicacion = "http://127.0.0.1:8080",
    [switch]$UsarCuentaDemo
)

$ErrorActionPreference = "Stop"
$UrlAplicacion = $UrlAplicacion.TrimEnd('/')

# Configuración editable de TC-08 (RF-7, RNF-R-1 y RNF-R-2).
$UrlObjetivosApi = @(
    "$UrlAplicacion/api/auth/yo",
    "$UrlAplicacion/api/referencias",
    "$UrlAplicacion/api/centros/estado"
)
$UrlObjetivosVistaRed = @(
    "$UrlAplicacion/red",
    "$UrlAplicacion/api/auth/yo",
    "$UrlAplicacion/api/referencias",
    "$UrlAplicacion/api/centros/estado"
)
$UrlObjetivos = if ($Escenario -eq "vista-red") { $UrlObjetivosVistaRed } else { $UrlObjetivosApi }
$Correo = ""
$UsuariosVirtuales = 70

$VariablesEntorno = @(
    "SART_ESCENARIO",
    "SART_URL_OBJETIVO",
    "SART_URLS_OBJETIVO",
    "SART_COOKIE",
    "SART_COOKIES_ARCHIVO",
    "SART_DURACION_SEGUNDOS"
)
$ValoresAnteriores = @{}
foreach ($Nombre in $VariablesEntorno) {
    $ValoresAnteriores[$Nombre] = [Environment]::GetEnvironmentVariable($Nombre, "Process")
}

$Credencial = $null
$Clave = $null
$Cuerpo = $null
$SesionHttp = $null
$ArchivoCookies = $null

try {
    $UriAplicacion = [uri]$UrlAplicacion
    $HostsLocales = @("127.0.0.1", "::1")
    if (
        $UriAplicacion.Scheme -notin @("http", "https") -or
        $UriAplicacion.AbsolutePath -ne "/" -or
        $UriAplicacion.UserInfo -or
        $UriAplicacion.Query -or
        $UriAplicacion.Fragment
    ) {
        throw "UrlAplicacion debe ser un origen HTTP local sin ruta ni credenciales."
    }
    if ($UriAplicacion.Host -notin $HostsLocales) {
        throw "Por seguridad, la prueba solo admite aplicación y destino en 127.0.0.1 o ::1."
    }
    foreach ($UrlObjetivo in $UrlObjetivos) {
        $UriObjetivo = [uri]$UrlObjetivo
        if ($UriObjetivo.Host -notin $HostsLocales) {
            throw "Por seguridad, la prueba solo admite aplicación y destino en 127.0.0.1 o ::1."
        }
    }

    $Pruebas = Join-Path $PSScriptRoot "pruebas_carga_tc08.test.mjs"
    $Arnes = Join-Path $PSScriptRoot "pruebas_carga_tc08.mjs"
    node --test $Pruebas
    if ($LASTEXITCODE -ne 0) { throw "Fallaron las pruebas del arnés TC-08." }

    $OrigenAplicacion = $UriAplicacion.AbsoluteUri.TrimEnd('/')
    Invoke-RestMethod -Uri "$OrigenAplicacion/api/salud" -TimeoutSec 5 | Out-Null
    if ($Escenario -eq "vista-red") {
        Invoke-WebRequest -Uri "$OrigenAplicacion/red" -TimeoutSec 5 -UseBasicParsing | Out-Null
    }

    if ($UsarCuentaDemo) {
        $RutaReadme = Join-Path $PSScriptRoot "..\README.md"
        $PatronCredencial = '^\s*\|\s*Subdirector\s*\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|\s*$'
        $FilaDemo = Get-Content -LiteralPath $RutaReadme |
            Where-Object { $_ -match '^\s*\|\s*Subdirector\s*\|' } |
            Select-Object -First 1
        if (-not $FilaDemo -or $FilaDemo -notmatch $PatronCredencial) {
            throw "No se encontró la cuenta local de Subdirector en README.md."
        }
        $Correo = $Matches[1]
        $Clave = $Matches[2]
        $Credencial = [System.Management.Automation.PSCredential]::new(
            $Correo,
            (ConvertTo-SecureString $Clave -AsPlainText -Force)
        )
    }
    else {
        $Credencial = Get-Credential -Message "Cuenta local de prueba (preferiblemente Subdirector)"
        $Clave = $Credencial.GetNetworkCredential().Password
    }

    if (-not $Credencial) { throw "No se proporcionó una cuenta local para la carga." }
    $Correo = $Credencial.UserName
    $Clave = $Credencial.GetNetworkCredential().Password
    $Cuerpo = @{ correo = $Credencial.UserName; contrasena = $Clave } | ConvertTo-Json -Compress
    $Cookies = [System.Collections.Generic.List[string]]::new()
    $Tokens = [System.Collections.Generic.HashSet[string]]::new()
    $ArchivoCookies = [System.IO.Path]::GetTempFileName()
    Write-Host "Preparando $UsuariosVirtuales cookies de sesión distintas para TC-08..."
    $intentos = 0
    while ($Cookies.Count -lt $UsuariosVirtuales) {
        $intentos += 1
        if ($intentos -gt $UsuariosVirtuales * 3) {
            throw "No se pudieron preparar $UsuariosVirtuales cookies de sesión distintas."
        }
        $SesionHttp = [Microsoft.PowerShell.Commands.WebRequestSession]::new()
        Invoke-RestMethod `
            -Uri "$OrigenAplicacion/api/auth/sesion" `
            -Method Post `
            -ContentType "application/json" `
            -Body $Cuerpo `
            -WebSession $SesionHttp | Out-Null

        $CookieActual = $SesionHttp.Cookies.GetCookies($UriAplicacion) |
            Where-Object Name -eq "sart_sesion" |
            Select-Object -First 1
        if (-not $CookieActual) { throw "No se obtuvo la cookie de sesión sart_sesion." }
        $ValorCookie = "sart_sesion=$($CookieActual.Value)"
        if ($Tokens.Add($ValorCookie)) {
            $Cookies.Add($ValorCookie)
        }
        else {
            Start-Sleep -Milliseconds 1100
        }
    }
    [System.IO.File]::WriteAllLines(
        $ArchivoCookies,
        $Cookies,
        [System.Text.UTF8Encoding]::new($false)
    )

    Remove-Item Env:SART_URL_OBJETIVO -ErrorAction SilentlyContinue
    Remove-Item Env:SART_COOKIE -ErrorAction SilentlyContinue
    $env:SART_ESCENARIO = $Escenario
    $env:SART_URLS_OBJETIVO = ConvertTo-Json -InputObject $UrlObjetivos -Compress
    $env:SART_COOKIES_ARCHIVO = $ArchivoCookies
    $env:SART_DURACION_SEGUNDOS = "$DuracionSegundos"

    Write-Host "Ejecutando TC-08: escenario $Escenario, $DuracionSegundos segundos, $UsuariosVirtuales usuarios."
    node $Arnes
    if ($LASTEXITCODE -ne 0) { throw "TC-08 no cumplió los umbrales de carga." }
}
finally {
    foreach ($Nombre in $VariablesEntorno) {
        $ValorAnterior = $ValoresAnteriores[$Nombre]
        if ($null -eq $ValorAnterior) {
            Remove-Item "Env:$Nombre" -ErrorAction SilentlyContinue
        }
        else {
            [Environment]::SetEnvironmentVariable($Nombre, $ValorAnterior, "Process")
        }
    }

    if ($ArchivoCookies -and (Test-Path -LiteralPath $ArchivoCookies)) {
        Remove-Item -LiteralPath $ArchivoCookies -Force -ErrorAction SilentlyContinue
    }
    Remove-Variable Credencial, Clave, Cuerpo, SesionHttp, Cookies, Tokens, CookieActual, ValorCookie, `
        Correo, FilaDemo, PatronCredencial, RutaReadme `
        -ErrorAction SilentlyContinue
}
