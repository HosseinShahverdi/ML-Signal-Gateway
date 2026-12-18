<?php
// PSB signal tracker cron. CLI ONLY.
// cPanel: * * * * * /usr/local/bin/php /home/CPANEL_USER/public_html/psb/cron_signals.php >/dev/null 2>&1
declare(strict_types=1);
if (PHP_SAPI !== 'cli') { http_response_code(403); exit("cli only\n"); }
require __DIR__.'/lib.php';

$pdo = db();
$t0 = microtime(true);
$started = now();
$lock = one($pdo, "SELECT GET_LOCK('psb_cron_signals', 0) AS l");
if (!$lock || (int)$lock['l'] !== 1) { exit(0); }   // another run is in progress

$transitions = 0; $open = 0; $error = '';
try {
    $rows = open_signals($pdo);
    $open = count($rows);
    $nowTs = time();

    // 1) time-based checks with the last known price (age expiry, arbitrage life)
    foreach ($rows as $s) {
        $lp = $s['last_price'] !== null ? (float)$s['last_price'] : null;
        if (track_signal($pdo, $s, $lp, $nowTs) !== null) { $transitions++; }
    }

    // 2) crypto: one batched Binance bookTicker call, mid price, then track
    $rows = open_signals($pdo);
    $crypto = [];
    foreach ($rows as $s) {
        if (($s['market'] ?? '') === 'crypto' || to_binance((string)$s['symbol']) !== null) { $crypto[] = (string)$s['symbol']; }
    }
    $crypto = array_values(array_unique($crypto));
    if ($crypto) {
        $prices = binance_prices($crypto);
        foreach ($rows as $s) {
            $px = $prices[$s['symbol']] ?? null;
            if ($px === null) { continue; }
            if (track_signal($pdo, $s, (float)$px, $nowTs) !== null) { $transitions++; }
        }
    }
} catch (Throwable $e) {
    $error = substr($e->getMessage(), 0, 240);
}

$ms = (int)round((microtime(true) - $t0) * 1000);
try {
    q($pdo, "INSERT INTO cron_log (job,started_at,ms,open_signals,transitions,error) VALUES ('signals',?,?,?,?,?)",
        [$started, $ms, $open, $transitions, $error]);
} catch (Throwable $e) { /* migration not run yet */ }
q($pdo, "SELECT RELEASE_LOCK('psb_cron_signals')");
echo "signals cron: open={$open} transitions={$transitions} ms={$ms}".($error !== '' ? " error={$error}" : '')."\n";
exit($error !== '' ? 1 : 0);
