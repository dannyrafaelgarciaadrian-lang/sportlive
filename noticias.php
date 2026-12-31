<?php
// Lee los feeds definidos en sportlivevzla.json (el navegador no puede leerlos directo)
header('Content-Type: application/json; charset=utf-8');
$cache = __DIR__ . '/noticias-cache.json';
if (is_file($cache) && time() - filemtime($cache) < 600) { readfile($cache); exit; }

function leer($url) {
    $ctx = stream_context_create(['http' => ['timeout' => 8, 'user_agent' => 'Mozilla/5.0 SportLiveVzla']]);
    $txt = @file_get_contents($url, false, $ctx);
    libxml_use_internal_errors(true);
    $xml = $txt ? simplexml_load_string($txt) : false;
    return ($xml && isset($xml->channel->item)) ? $xml->channel->item : null;
}

$config = json_decode(file_get_contents(__DIR__ . '/sportlivevzla.json'), true);
$salida = [];
foreach ($config['feeds'] ?? [] as $f) {
    // Si el feed del portal falla, se usa Google Noticias filtrado por su dominio
    $items = leer($f['url']) ?: leer('https://news.google.com/rss/search?hl=es-419&gl=VE&ceid=VE:es-419&q=' . urlencode('site:' . $f['dominio']));
    if (!$items) continue;
    $n = 0;
    foreach ($items as $i) {
        $img = (string)($i->enclosure['url'] ?? '');
        $media = $i->children('http://search.yahoo.com/mrss/');
        if (!$img && isset($media->content)) $img = (string)$media->content->attributes()->url;
        $html = (string)$i->children('http://purl.org/rss/1.0/modules/content/')->encoded . (string)$i->description;
        if (!$img && preg_match('/<img[^>]+src=["\'](https?:[^"\']+)/i', $html, $m)) $img = $m[1];
        $salida[] = ['imagen' => $img, 'titulo' => trim((string)$i->title), 'enlace' => trim((string)$i->link),
                     'fuente' => $f['nombre'], 'fecha' => date('c', strtotime((string)$i->pubDate) ?: time())];
        if (++$n >= 6) break;
    }
}
usort($salida, function ($a, $b) { return strtotime($b['fecha']) - strtotime($a['fecha']); });
$json = json_encode($salida);
if ($salida) file_put_contents($cache, $json);
echo $json;
