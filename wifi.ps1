$ErrorActionPreference = 'Stop'
# Enciende la zona con cobertura movil de Windows y devuelve su nombre y clave.
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Networking.Connectivity.NetworkInformation, Windows.Networking.Connectivity, ContentType = WindowsRuntime]
$null = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager, Windows.Networking.NetworkOperators, ContentType = WindowsRuntime]
$perfil = [Windows.Networking.Connectivity.NetworkInformation]::GetInternetConnectionProfile()
if (-not $perfil) { throw 'El PC no tiene internet' }
$zona = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager]::CreateFromConnectionProfile($perfil)
if ($zona.TetheringOperationalState -ne 'On') {
  $tipo = [Windows.Networking.NetworkOperators.NetworkOperatorTetheringOperationResult]
  $asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
  $tarea = $asTask.MakeGenericMethod($tipo).Invoke($null, @($zona.StartTetheringAsync()))
  if (-not $tarea.Wait(15000)) { throw 'La wifi tarda demasiado en encenderse' }
  if ($tarea.Result.Status -ne 'Success') { throw ('Windows no ha podido encenderla: ' + $tarea.Result.Status) }
}
$c = $zona.GetCurrentAccessPointConfiguration()
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
@{ nombre = $c.Ssid; clave = $c.Passphrase } | ConvertTo-Json -Compress
