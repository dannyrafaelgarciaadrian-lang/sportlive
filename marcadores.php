<?php
// Intermediario para ESPN: el navegador consulta tu servidor y tu servidor consulta a ESPN
header('Content-Type: application/json; charset=utf-8');
$ligas = ['basketball/nba', 'soccer/esp.1', 'soccer/eng.1', 'soccer/uefa.champions'];
$liga = $_GET['liga'] ?? '';
$fecha = $_GET['dates'] ?? '';
if (!in_array($liga, $ligas, true) || !preg_match('/^\d{8}$/', $fecha)) {
    http_response_code(400);
    exit('{"error":"Parametros no validos"}');
}
$url = "https://site.api.espn.com/apis/site/v2/sports/$liga/scoreboard?dates=$fecha";
if (function_exists('curl_init')) {
    $c = curl_init($url);
    curl_setopt_array($c, [CURLOPT_RETURNTRANSFER => true, CURLOPT_TIMEOUT => 10, CURLOPT_USERAGENT => 'Mozilla/5.0']);
    $datos = curl_exec($c);
    if (curl_getinfo($c, CURLINFO_HTTP_CODE) !== 200) $datos = false;
} else {
    $datos = @file_get_contents($url, false, stream_context_create(['http' => ['timeout' => 10, 'user_agent' => 'Mozilla/5.0']]));
}
if ($datos === false) {
    http_response_code(502);
    exit('{"error":"ESPN no respondio"}');
}
echo $datos;
