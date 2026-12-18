<?php
// Integration test against a real MariaDB. Run: PSB_TEST_DSN="mysql:host=localhost;dbname=psb_test" php server/tests/webhook_test.php
declare(strict_types=1);
$dsn = getenv('PSB_TEST_DSN');
if (!$dsn) { echo "SKIP: set PSB_TEST_DSN (mysql:host=...;dbname=...) to run webhook_test\n"; exit(0); }
require __DIR__.'/../lib.php';

$pdo = new PDO($dsn, getenv('PSB_TEST_USER') ?: 'root', getenv('PSB_TEST_PASS') ?: '', [
    PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
    PDO::ATTR_EMULATE_PREPARES => false,
    PDO::ATTR_STRINGIFY_FETCHES => false,
]);
$pdo->exec("SET time_zone='+00:00'");
$pdo->exec("DELETE FROM signal_events"); $pdo->exec("DELETE FROM signals"); $pdo->exec("DELETE FROM webhook_log");
$pdo->exec("DELETE FROM strategies WHERE `key`='t_test'");
$pdo->exec("INSERT INTO strategies (`key`,name,market,style,status,entry_type,expiry_max_pct,expiry_max_age_min,baseline_score,visible,test_alert_at)
            VALUES ('t_test','Test','forex','swing','active','limit',0.15,120,60,1,UTC_TIMESTAMP())");
$strat = one($pdo, "SELECT id FROM strategies WHERE `key`='t_test'");
$secret = (string)WEBHOOK_SECRET;
$fail = 0;
$call = function (array $payload) use ($pdo, &$fail) {
    $res = handle_webhook($pdo, json_encode($payload));
    return $res;
};

// 1) bad secret -> 401
$r = $call(['secret' => 'nope', 'strategy' => 't_test', 'symbol' => 'XAUUSD', 'side' => 'buy', 'price' => 2650.5, 'sl' => 2640, 'tp' => 2670]);
if ($r['code'] !== 401) { $fail++; echo "FAIL bad secret code={$r['code']}\n"; }

// 2) good signal
$base = ['secret' => $secret, 'strategy' => 't_test', 'symbol' => 'XAUUSD', 'side' => 'buy',
         'price' => 2650.5, 'sl' => 2640.0, 'tp' => 2670.0, 'time' => 't1'];
$r = $call($base);
if ($r['code'] !== 200 || empty($r['body']['id'])) { $fail++; echo "FAIL signal insert\n"; }
$id = $r['body']['id'] ?? '';

// 3) duplicate
$r = $call($base);
if (empty($r['body']['duplicate'])) { $fail++; echo "FAIL duplicate not detected\n"; }

// 4) price event: waiting -> in_trade
$r = $call(['secret' => $secret, 'event' => 'price', 'symbol' => 'XAUUSD', 'price' => 2650.4]);
$s = one($pdo, "SELECT status FROM signals WHERE id=?", [$id]);
if (($s['status'] ?? '') !== 'in_trade') { $fail++; echo "FAIL price->in_trade got=".($s['status'] ?? '-')."\n"; }

// 5) price event: in_trade -> tp_hit + result_r
$r = $call(['secret' => $secret, 'event' => 'price', 'symbol' => 'XAUUSD', 'price' => 2670.5]);
$s = one($pdo, "SELECT status,result_r,closed_at FROM signals WHERE id=?", [$id]);
if (($s['status'] ?? '') !== 'tp_hit') { $fail++; echo "FAIL price->tp_hit\n"; }
if (abs((float)$s['result_r'] - 1.86) > 0.01) { $fail++; echo "FAIL result_r={$s['result_r']}\n"; }
if (empty($s['closed_at'])) { $fail++; echo "FAIL closed_at empty\n"; }

// 6) close event on a fresh signal
$base['time'] = 't2';
$r = $call($base);
$id2 = $r['body']['id'] ?? '';
$r = $call(['secret' => $secret, 'event' => 'close', 'id' => $id2, 'result' => 'cancelled', 'price' => 2651.0]);
$s = one($pdo, "SELECT status FROM signals WHERE id=?", [$id2]);
if (($s['status'] ?? '') !== 'cancelled') { $fail++; echo "FAIL close event\n"; }

// 7) close on already-closed -> 404
$r = $call(['secret' => $secret, 'event' => 'close', 'id' => $id2, 'result' => 'tp_hit']);
if ($r['code'] !== 404) { $fail++; echo "FAIL close on closed should 404, got {$r['code']}\n"; }

// 8) bad levels -> 400 (never 5xx)
$r = $call(['secret' => $secret, 'strategy' => 't_test', 'symbol' => 'X', 'side' => 'buy', 'price' => 0, 'sl' => 1, 'tp' => 2]);
if ($r['code'] !== 400) { $fail++; echo "FAIL bad levels code={$r['code']}\n"; }

$pdo->exec("DELETE FROM signal_events"); $pdo->exec("DELETE FROM signals"); $pdo->exec("DELETE FROM webhook_log");
$pdo->exec("DELETE FROM strategies WHERE `key`='t_test'");
echo $fail === 0 ? "webhook_test: OK\n" : "webhook_test: {$fail} failures\n";
exit($fail === 0 ? 0 : 1);
