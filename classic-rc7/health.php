<?php
// Public, read-only system health. No configuration, network identifiers or command execution.
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store, max-age=0');
header('X-Content-Type-Options: nosniff');
if ($_SERVER['REQUEST_METHOD'] !== 'GET') {
    http_response_code(405);
    header('Allow: GET');
    echo '{"error":"GET only"}';
    exit;
}
function ff7_read($path) {
    if (!is_readable($path)) return null;
    $value = @file_get_contents($path, false, null, 0, 8192);
    return $value === false ? null : trim($value);
}
$temp = ff7_read('/sys/class/thermal/thermal_zone0/temp');
$tempC = is_numeric($temp) && (float)$temp >= -40000 && (float)$temp <= 150000 ? round((float)$temp / 1000, 1) : null;
$mem = ff7_read('/proc/meminfo');
$total = $available = null;
if ($mem !== null) {
    if (preg_match('/^MemTotal:\s+(\d+)\s+kB/m', $mem, $m)) $total = (int)$m[1];
    if (preg_match('/^MemAvailable:\s+(\d+)\s+kB/m', $mem, $m)) $available = (int)$m[1];
}
$used = ($total !== null && $available !== null && $total > 0 && $available <= $total) ? round(100 * ($total-$available)/$total, 1) : null;
$uptime = ff7_read('/proc/uptime');
$seconds = null;
if ($uptime !== null && preg_match('/^(\d+(?:\.\d+)?)(?:\s|$)/', $uptime, $m)) $seconds = (int)$m[1];
echo json_encode(array('temperature_c'=>$tempC, 'memory_used_percent'=>$used, 'uptime_seconds'=>$seconds), JSON_PRESERVE_ZERO_FRACTION);
