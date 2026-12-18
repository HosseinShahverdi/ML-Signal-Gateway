<?php
// PSB shared server library. Included by api.php, webhook.php and the cron scripts.
// PHP 7.4+ / 8.x, PDO MySQL/MariaDB, no frameworks, no long-running processes.
declare(strict_types=1);

if (is_file(__DIR__.'/config.php')) {
    require_once __DIR__.'/config.php';
} elseif (PHP_SAPI === 'cli') {
    // CLI unit tests may run without a real config.
    define('DB_HOST', 'localhost'); define('DB_NAME', 'psb_test');
    define('DB_USER', 'root');      define('DB_PASS', '');
    define('WEBHOOK_SECRET', 'test-secret'); define('SESSION_DAYS', 30);
} else {
    http_response_code(500);
    exit('config.php missing');
}

if (PHP_SAPI !== 'cli') {
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
}

function out($d, int $code = 200) {
    if (PHP_SAPI !== 'cli') { http_response_code($code); }
    echo json_encode($d, JSON_UNESCAPED_UNICODE);
    exit;
}
function fail(string $m, int $code = 400) { out(['error' => $m], $code); }

function db(): PDO {
    static $pdo = null;
    if ($pdo instanceof PDO) { return $pdo; }
    try {
        $pdo = new PDO('mysql:host='.DB_HOST.';dbname='.DB_NAME.';charset=utf8mb4', DB_USER, DB_PASS, [
            PDO::ATTR_ERRMODE            => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
            PDO::ATTR_EMULATE_PREPARES   => false,
            PDO::ATTR_STRINGIFY_FETCHES  => false,
        ]);
        $pdo->exec("SET time_zone='+00:00'");
    } catch (Exception $e) {
        fail('db connection failed', 500);
    }
    return $pdo;
}

function q(PDO $p, string $s, array $a = []) { $st = $p->prepare($s); $st->execute($a); return $st; }
function one(PDO $p, string $s, array $a = []) { return q($p, $s, $a)->fetch(); }
function all(PDO $p, string $s, array $a = []) { return q($p, $s, $a)->fetchAll(); }
function body() { $r = file_get_contents('php://input'); $j = json_decode($r, true); return is_array($j) ? $j : []; }
function now() { return gmdate('Y-m-d H:i:s'); }
function ts(?string $dt): int { return $dt ? (int)strtotime($dt.' UTC') : 0; }

function audit(PDO $p, string $actor, string $action, string $target = '', $detail = '') {
    q($p, "INSERT INTO audit_log (actor,action,target,detail,ip) VALUES (?,?,?,?,?)",
        [$actor, $action, $target, (string)$detail, $_SERVER['REMOTE_ADDR'] ?? 'cli']);
}

function perms(PDO $p, array $acc) {
    if ((int)$acc['role_id'] === 1) { return array_column(all($p, "SELECT `key` FROM permissions"), 'key'); }
    $rows = all($p, "SELECT p.`key`, COALESCE(o.allowed, rp.allowed, 0) allowed
       FROM permissions p
       LEFT JOIN role_permissions rp ON rp.role_id=? AND rp.permission_key=p.`key`
       LEFT JOIN account_permission_overrides o ON o.account_id=? AND o.permission_key=p.`key`",
        [$acc['role_id'], $acc['id']]);
    $out = [];
    foreach ($rows as $r) { if ((int)$r['allowed'] === 1) { $out[] = $r['key']; } }
    return $out;
}
function bearer() {
    $h = $_SERVER['HTTP_AUTHORIZATION'] ?? $_SERVER['REDIRECT_HTTP_AUTHORIZATION'] ?? '';
    if (!$h && function_exists('getallheaders')) {
        foreach (getallheaders() as $k => $v) { if (strcasecmp($k, 'Authorization') === 0) { $h = $v; break; } }
    }
    if (!$h && function_exists('apache_request_headers')) {
        foreach (apache_request_headers() as $k => $v) { if (strcasecmp($k, 'Authorization') === 0) { $h = $v; break; } }
    }
    return $h;
}
function auth(PDO $p) {
    $h = bearer();
    if (!preg_match('/Bearer\s+(\S+)/', $h, $m)) { fail('missing bearer token', 401); }
    $s = one($p, "SELECT * FROM sessions WHERE token_hash=? AND revoked_at IS NULL AND expires_at>?", [hash('sha256', $m[1]), now()]);
    if (!$s) { fail('invalid or expired session', 401); }
    $acc = one($p, "SELECT * FROM accounts WHERE id=? AND status='active'", [$s['account_id']]);
    if (!$acc) { fail('account not active', 403); }
    return [$acc, perms($p, $acc)];
}
function need(array $perms, string $k) { if (!in_array($k, $perms, true)) { fail('permission denied: '.$k, 403); } }
function admin(PDO $p, string $perm) { [$a, $pm] = auth($p); need($pm, $perm); return $a; }
function restrictions(PDO $p, int $aid) {
    $out = [];
    foreach (all($p, "SELECT kind,value FROM account_restrictions WHERE account_id=? AND (ends_at IS NULL OR ends_at>?)", [$aid, now()]) as $r) {
        $out[$r['kind']] = $r['value'];
    }
    return $out;
}
function allowed_strategies(PDO $p, int $aid) {
    return all($p, "SELECT s.id,s.`key`,s.name,s.market,s.style,s.timeframe,
        (SELECT name FROM models m WHERE m.strategy_id=s.id AND m.status='active' LIMIT 1) AS model,
        (CASE WHEN NOT EXISTS(SELECT 1 FROM plan_strategies ps WHERE ps.strategy_id=s.id)
              OR EXISTS(SELECT 1 FROM plan_strategies ps JOIN subscriptions sub ON sub.plan_id=ps.plan_id
                        WHERE ps.strategy_id=s.id AND sub.account_id=? AND sub.status IN ('active','grace') AND sub.ends_at>?)
         THEN 1 ELSE 0 END) AS allowed
        FROM strategies s WHERE s.visible=1 AND s.status='active' ORDER BY s.id", [$aid, now()]);
}

// ------------------------------------------------------------------ status machine
// Port of app/core/status.py (PriceMonitor). Same statuses, same reason strings.
const PSB_CLOSED = ['tp_hit', 'sl_hit', 'expired', 'cancelled'];

function psb_is_open(string $status): bool { return !in_array($status, PSB_CLOSED, true); }

function psb_pct(float $a, float $b): float { return $b != 0.0 ? abs($a - $b) / $b * 100.0 : 0.0; }

function psb_max_distance(array $sig, ?float $atr): float {
    $limits = [];
    if ($sig['expiry_max_pct'] !== null && $sig['expiry_max_pct'] !== '') {
        $limits[] = (float)$sig['entry'] * (float)$sig['expiry_max_pct'] / 100.0;
    }
    if ($sig['expiry_max_atr'] !== null && $sig['expiry_max_atr'] !== '' && $atr) {
        $limits[] = (float)$sig['expiry_max_atr'] * $atr;
    }
    return $limits ? min($limits) : INF;
}

function psb_atr(array $sig): ?float {
    $f = json_decode((string)($sig['features'] ?? '{}'), true);
    if (is_array($f) && isset($f['atr']) && is_numeric($f['atr'])) { return (float)$f['atr']; }
    return null;
}

function psb_r_multiple(array $sig, string $status): ?float {
    $risk = abs((float)$sig['entry'] - (float)$sig['sl']);
    if ($risk == 0.0) { return null; }
    if ($status === 'tp_hit') { return round(abs((float)$sig['tp'] - (float)$sig['entry']) / $risk, 2); }
    if ($status === 'sl_hit') { return -1.0; }
    return null;
}

/** Update a signal + append signal_events in ONE transaction. Refuses closed signals. */
function signal_transition(PDO $pdo, array $sig, string $to, ?float $price, string $reason): bool {
    $from = (string)$sig['status'];
    if (!psb_is_open($from) || $from === $to) { return false; }
    $closed = in_array($to, PSB_CLOSED, true);
    $pdo->beginTransaction();
    try {
        q($pdo, "UPDATE signals SET status=?, status_reason=?, last_price=COALESCE(?,last_price),
                 closed_at=?, result_r=?, updated_at=? WHERE id=? AND status=?",
            [$to, $reason, $price, $closed ? now() : null, psb_r_multiple($sig, $to), now(), $sig['id'], $from]);
        q($pdo, "INSERT INTO signal_events (signal_id,from_status,to_status,price,reason) VALUES (?,?,?,?,?)",
            [$sig['id'], $from, $to, $price, $reason]);
        $pdo->commit();
    } catch (Exception $e) {
        $pdo->rollBack();
        throw $e;
    }
    return true;
}

/**
 * Pure decision: what should this open signal become at this price/time?
 * Mirrors PriceMonitor._check_waiting / _check_in_trade / tick_time exactly.
 * Returns ['to'=>status,'reason'=>string] or null (no transition).
 */
function psb_decide(array $sig, ?float $price, int $nowTs): ?array {
    if (!psb_is_open((string)$sig['status'])) { return null; }
    $status = (string)$sig['status'];
    $isBuy  = strtolower((string)$sig['side']) === 'buy';
    $entry  = (float)$sig['entry']; $sl = (float)$sig['sl']; $tp = (float)$sig['tp'];
    $pub    = ts($sig['published_at'] ?? null);
    $maxAge = (int)($sig['expiry_max_age_min'] ?? 120) * 60;
    $atr    = psb_atr($sig);
    $isArb  = strtolower((string)$sig['side']) === 'arb' || ($sig['style'] ?? '') === 'arbitrage';

    if ($isArb && !empty($sig['arb_max_life_s']) && $nowTs - $pub > (int)$sig['arb_max_life_s']) {
        $n = (int)$sig['arb_max_life_s'];
        return ['to' => 'expired', 'reason' => "max life {$n}s reached"];
    }
    if ($price === null) {
        if ($status === 'waiting_entry' && $nowTs - $pub > $maxAge) { return ['to' => 'expired', 'reason' => 'max age reached']; }
        return null;
    }
    $px = (float)$price;
    if ($status === 'waiting_entry') {
        $tpFirst = $isBuy ? $px >= $tp : $px <= $tp;
        $slFirst = $isBuy ? $px <= $sl : $px >= $sl;
        if ($tpFirst) { return ['to' => 'expired', 'reason' => 'take profit touched before entry (move missed)']; }
        if ($slFirst) { return ['to' => 'expired', 'reason' => 'stop loss touched before entry (setup invalid)']; }
        $etype = (string)($sig['entry_type'] ?? 'limit');
        if ($etype === 'stop') { $touched = $isBuy ? $px >= $entry : $px <= $entry; }
        elseif ($etype === 'market') { $touched = abs($px - $entry) <= psb_max_distance($sig, $atr); }
        else { $touched = $isBuy ? $px <= $entry : $px >= $entry; }
        if ($touched) {
            $reason = $etype === 'market' ? 'market entry within tolerance' : "price reached entry {$entry}";
            return ['to' => 'in_trade', 'reason' => $reason];
        }
        if (abs($px - $entry) > psb_max_distance($sig, $atr)) {
            $p = number_format(psb_pct($px, $entry), 2, '.', '');
            return ['to' => 'expired', 'reason' => "price moved {$p}% away"];
        }
        if ($nowTs - $pub > $maxAge) { return ['to' => 'expired', 'reason' => 'max age reached']; }
        return null;
    }
    if ($isBuy ? $px <= $sl : $px >= $sl) { return ['to' => 'sl_hit', 'reason' => 'stop loss touched']; }
    if ($isBuy ? $px >= $tp : $px <= $tp) { return ['to' => 'tp_hit', 'reason' => 'take profit touched']; }
    return null;
}

/** One price tick for one open signal: decide, then persist (transition or last_price). */
function track_signal(PDO $pdo, array $sig, ?float $price, int $nowTs): ?string {
    if (!psb_is_open((string)$sig['status'])) { return null; }
    $d = psb_decide($sig, $price, $nowTs);
    if ($d !== null) {
        return signal_transition($pdo, $sig, $d['to'], $price, $d['reason']) ? $d['to'] : null;
    }
    if ($price !== null) {
        q($pdo, "UPDATE signals SET last_price=?, updated_at=? WHERE id=?", [(float)$price, now(), $sig['id']]);
    }
    return null;
}

/** Open signals joined with their strategy rules. */
function open_signals(PDO $pdo, ?string $symbol = null): array {
    $sql = "SELECT s.*, st.entry_type, st.expiry_max_pct, st.expiry_max_atr, st.expiry_max_age_min,
                   st.arb_min_net_edge_pct, st.arb_max_life_s, st.style, st.market, st.min_score
            FROM signals s JOIN strategies st ON st.id = s.strategy_id
            WHERE s.status IN ('waiting_entry','in_trade')";
    $a = [];
    if ($symbol !== null) { $sql .= " AND s.symbol=?"; $a[] = $symbol; }
    return all($pdo, $sql.' ORDER BY s.published_at', $a);
}

// ------------------------------------------------------------------ model scoring
function psb_sigmoid(float $x): float {
    if ($x >= 0) { $z = exp(-$x); return 1.0 / (1.0 + $z); }
    $z = exp($x); return $z / (1.0 + $z);
}
function psb_clamp_score(float $v): int { return (int)max(1, min(100, round($v))); }

function psb_encode_value($v, array $map) {
    if (is_numeric($v)) { return (float)$v; }
    if (is_bool($v)) { return $v ? 1.0 : 0.0; }
    $k = strtolower(trim((string)$v));
    return isset($map[$k]) ? (float)$map[$k] : 0.0;
}

function psb_tree_predict(array $t, array $x): float {
    $node = 0;
    $left = $t['left']; $right = $t['right']; $feat = $t['feature']; $thr = $t['threshold']; $val = $t['value'];
    while (isset($left[$node]) && (int)$left[$node] !== -1) {
        $f = (int)$feat[$node];
        $xv = isset($x[$f]) ? (float)$x[$f] : 0.0;
        $node = ($xv <= (float)$thr[$node]) ? (int)$left[$node] : (int)$right[$node];
    }
    $v = $val[$node] ?? 0.0;
    return is_array($v) ? (float)($v[1] ?? 0.0) : (float)$v;
}

function psb_calibrate(array $cal, float $p): float {
    $xs = $cal['x'] ?? []; $ys = $cal['y'] ?? [];
    $n = count($xs);
    if ($n === 0) { return $p; }
    if ($n === 1 || $p <= (float)$xs[0]) { return (float)$ys[0]; }
    if ($p >= (float)$xs[$n - 1]) { return (float)$ys[$n - 1]; }
    for ($i = 1; $i < $n; $i++) {
        if ($p <= (float)$xs[$i]) {
            $x0 = (float)$xs[$i - 1]; $x1 = (float)$xs[$i];
            $y0 = (float)$ys[$i - 1]; $y1 = (float)$ys[$i];
            $t = ($x1 - $x0) != 0.0 ? ($p - $x0) / ($x1 - $x0) : 0.0;
            return $y0 + $t * ($y1 - $y0);
        }
    }
    return (float)$ys[$n - 1];
}

/** Probability from one exported model object (calibrator applied by score_features). */
function psb_model_proba(array $m, array $x): float {
    $kind = (string)($m['kind'] ?? '');
    if ($kind === 'logreg') {
        $raw = (float)($m['logreg']['intercept'] ?? 0.0);
        foreach (($m['logreg']['coef'] ?? []) as $i => $c) { $raw += (float)$c * ($x[$i] ?? 0.0); }
        return psb_sigmoid($raw);
    }
    if ($kind === 'forest') {
        $trees = $m['trees'] ?? [];
        if (!$trees) { return 0.0; }
        $s = 0.0;
        foreach ($trees as $t) { $s += psb_tree_predict($t, $x); }
        return $s / count($trees);
    }
    if ($kind === 'gbm') {
        $raw = (float)($m['gbm']['init'] ?? 0.0);
        $lr  = (float)($m['gbm']['learning_rate'] ?? 0.1);
        foreach (($m['trees'] ?? []) as $t) { $raw += $lr * psb_tree_predict($t, $x); }
        return psb_sigmoid($raw);
    }
    if ($kind === 'vote') {
        $members = $m['members'] ?? []; $w = $m['weights'] ?? [];
        if (!$members) { return 0.0; }
        $tot = 0.0; $acc = 0.0;
        foreach ($members as $i => $sub) {
            $wi = isset($w[$i]) ? (float)$w[$i] : 1.0;
            $acc += $wi * psb_model_proba($sub, $x);
            $tot += $wi;
        }
        return $tot > 0 ? $acc / $tot : 0.0;
    }
    return 0.0;
}

/** score_features($model, $features): 1..100, same contract as ml.ScoreModel.predict_score. */
function score_features(array $model, array $features): int {
    $names = $model['features'] ?? [];
    $map = [];
    foreach (($model['encode'] ?? []) as $col => $m) { if (is_array($m)) { $map = array_merge($map, $m); } }
    $x = [];
    foreach ($names as $i => $f) {
        $x[$i] = array_key_exists($f, $features) ? psb_encode_value($features[$f], $map) : 0.0;
    }
    if (!empty($model['scaler']['mean']) && !empty($model['scaler']['scale'])) {
        foreach ($x as $i => $v) {
            $mu = (float)($model['scaler']['mean'][$i] ?? 0.0);
            $sc = (float)($model['scaler']['scale'][$i] ?? 1.0);
            $x[$i] = $sc != 0.0 ? ($v - $mu) / $sc : 0.0;
        }
    }
    $p = psb_model_proba($model, $x);
    if (!empty($model['calibrator']['x'])) { $p = psb_calibrate($model['calibrator'], $p); }
    $p = max(0.01, min(1.0, $p));
    return psb_clamp_score($p * 100);
}

/** Active exported model of a strategy, or null. */
function active_model(PDO $pdo, int $strategyId): ?array {
    $row = one($pdo, "SELECT id, export_json FROM models WHERE strategy_id=? AND status='active' LIMIT 1", [$strategyId]);
    if (!$row || empty($row['export_json'])) { return null; }
    $j = json_decode((string)$row['export_json'], true);
    if (!is_array($j) || ($j['format'] ?? '') !== 'psb-model-1') { return null; }
    $j['_id'] = (int)$row['id'];
    return $j;
}

function band_key(PDO $pdo, int $score): string {
    $b = one($pdo, "SELECT `key` FROM score_bands WHERE ? BETWEEN low AND high", [$score]);
    return $b ? (string)$b['key'] : 'caution';
}

// ------------------------------------------------------------------ prices
/** Port of app/services/feed.py to_binance(). */
function to_binance(string $symbol): ?string {
    $s = str_replace(['/', '-', '.P'], '', strtoupper($symbol));
    foreach (['USDT', 'USDC', 'BTC', 'ETH', 'BUSD', 'FDUSD'] as $q) {
        if (substr($s, -strlen($q)) === $q && strlen($s) > 4) { return $s; }
    }
    return null;
}

/** Batched Binance bookTicker; returns [symbol => mid]. 5 s timeout, silent on failure. */
function binance_prices(array $symbols): array {
    $map = [];
    foreach ($symbols as $s) { $b = to_binance($s); if ($b !== null) { $map[$b] = $s; } }
    if (!$map) { return []; }
    $keys = array_keys($map); sort($keys);
    $url = 'https://api.binance.com/api/v3/ticker/bookTicker?symbols='
         . rawurlencode(str_replace(' ', '', json_encode($keys)));
    $ctx = stream_context_create(['http' => ['timeout' => 5, 'ignore_errors' => true,
                                            'header' => "User-Agent: PSB-cron\r\n"]]);
    $raw = @file_get_contents($url, false, $ctx);
    if ($raw === false) { return []; }
    $data = json_decode($raw, true);
    if (!is_array($data)) { return []; }
    $out = [];
    foreach ($data as $d) {
        if (!isset($d['symbol'], $d['bidPrice'], $d['askPrice'])) { continue; }
        $s = $map[$d['symbol']] ?? null;
        if ($s === null) { continue; }
        $out[$s] = ((float)$d['bidPrice'] + (float)$d['askPrice']) / 2.0;
    }
    return $out;
}

// ------------------------------------------------------------------ webhook
function webhook_ip_ok(string $ip): bool {
    if (!defined('WEBHOOK_IP_ALLOW') || trim((string)WEBHOOK_IP_ALLOW) === '') { return true; }
    foreach (explode(',', (string)WEBHOOK_IP_ALLOW) as $allow) {
        if (trim($allow) !== '' && trim($allow) === $ip) { return true; }
    }
    return false;
}

/**
 * Shared webhook handler used by api.php?action=webhook AND webhook.php.
 * Returns ['code'=>int,'body'=>array]; never throws for a bad payload (no 5xx).
 */
function handle_webhook(PDO $pdo, string $raw): array {
    $ip = $_SERVER['REMOTE_ADDR'] ?? '';
    $in = json_decode($raw, true);
    if (!is_array($in)) { $in = []; }
    try {
        q($pdo, "INSERT INTO webhook_log (received_at,ip,body,result) VALUES (?,?,?,'received')", [now(), $ip, $raw]);
        $logid = (int)$pdo->lastInsertId();
    } catch (Exception $e) {
        return ['code' => 400, 'body' => ['ok' => false, 'error' => 'cannot log webhook']];
    }
    $done = function (string $result, array $body, int $code = 200) use ($pdo, $logid) {
        q($pdo, "UPDATE webhook_log SET result=? WHERE id=?", [$result, $logid]);
        return ['code' => $code, 'body' => $body];
    };
    try {
        if (!webhook_ip_ok($ip)) { return $done('rejected: ip', ['ok' => false, 'error' => 'ip not allowed'], 401); }
        $sig = $_SERVER['HTTP_X_WEBHOOK_SIGNATURE'] ?? '';
        $secretOk = hash_equals((string)WEBHOOK_SECRET, (string)($in['secret'] ?? ''));
        $hmacOk = $sig && hash_equals(hash_hmac('sha256', $raw, (string)WEBHOOK_SECRET), $sig);
        if (!$secretOk && !$hmacOk) { return $done('rejected: secret', ['ok' => false, 'error' => 'bad webhook secret'], 401); }

        $event = strtolower((string)($in['event'] ?? 'signal'));

        if ($event === 'price') {
            $symbol = (string)($in['symbol'] ?? '');
            $price = (float)($in['price'] ?? 0);
            if ($symbol === '' || $price <= 0) { return $done('rejected: price', ['ok' => false, 'error' => 'invalid price payload'], 400); }
            $rows = open_signals($pdo, $symbol);
            $moves = [];
            foreach ($rows as $s) {
                $to = track_signal($pdo, $s, $price, time());
                if ($to !== null) { $moves[] = ['id' => $s['id'], 'status' => $to]; }
            }
            return $done('price', ['ok' => true, 'result' => 'price', 'tracked' => count($rows), 'transitions' => $moves]);
        }

        if ($event === 'close') {
            $result = (string)($in['result'] ?? '');
            if (!in_array($result, ['tp_hit', 'sl_hit', 'cancelled'], true)) {
                return $done('rejected: close', ['ok' => false, 'error' => 'invalid close result'], 400);
            }
            $price = isset($in['price']) ? (float)$in['price'] : null;
            $cols = "s.*, st.entry_type, st.expiry_max_pct, st.expiry_max_atr, st.expiry_max_age_min,
                     st.arb_min_net_edge_pct, st.arb_max_life_s, st.style, st.market, st.min_score";
            if (!empty($in['id'])) {
                $rows = all($pdo, "SELECT $cols FROM signals s JOIN strategies st ON st.id=s.strategy_id WHERE s.id=?", [(string)$in['id']]);
            } else {
                $st = one($pdo, "SELECT id FROM strategies WHERE `key`=?", [(string)($in['strategy'] ?? '')]);
                if (!$st) { return $done('rejected: close', ['ok' => false, 'error' => 'unknown strategy'], 404); }
                $rows = all($pdo, "SELECT $cols FROM signals s JOIN strategies st ON st.id=s.strategy_id
                                   WHERE s.strategy_id=? AND s.symbol=? AND s.status IN ('waiting_entry','in_trade')
                                   ORDER BY s.published_at DESC", [$st['id'], (string)($in['symbol'] ?? '')]);
            }
            $closed = [];
            foreach ($rows as $s) {
                if (!psb_is_open((string)$s['status'])) { continue; }
                $reason = $result === 'cancelled' ? 'closed by strategy' : 'closed by strategy ('.$result.')';
                if (signal_transition($pdo, $s, $result, $price, $reason)) { $closed[] = (string)$s['id']; }
            }
            if (!$closed) { return $done('close: none open', ['ok' => false, 'error' => 'no open signal matched'], 404); }
            return $done('close', ['ok' => true, 'result' => $result, 'id' => $closed[0], 'closed' => $closed]);
        }

        // event = signal
        $strat = one($pdo, "SELECT * FROM strategies WHERE `key`=? AND status='active'", [(string)($in['strategy'] ?? '')]);
        if (!$strat) { return $done('rejected: strategy', ['ok' => false, 'error' => 'unknown or inactive strategy'], 404); }
        $entry = (float)($in['price'] ?? 0); $sl = (float)($in['sl'] ?? 0); $tp = (float)($in['tp'] ?? 0);
        if ($entry <= 0 || $sl <= 0 || $tp <= 0) { return $done('rejected: levels', ['ok' => false, 'error' => 'invalid levels'], 400); }
        $id = substr(hash('sha256', $strat['id'].'|'.($in['symbol'] ?? '').'|'.($in['side'] ?? '').'|'.$entry.'|'.$sl.'|'.$tp.'|'.($in['time'] ?? '')), 0, 32);
        if (one($pdo, "SELECT id FROM signals WHERE id=?", [$id])) {
            return $done('duplicate', ['ok' => true, 'duplicate' => true, 'id' => $id]);
        }
        $features = [];
        if (isset($in['features']) && is_array($in['features'])) { $features = $in['features']; }
        if (isset($in['atr']) && is_numeric($in['atr'])) { $features['atr'] = (float)$in['atr']; }
        if (!array_key_exists('side', $features)) { $features['side'] = (string)($in['side'] ?? 'buy'); }

        $model = active_model($pdo, (int)$strat['id']);
        if ($model !== null) {
            $score = score_features($model, $features);
            $modelId = (int)$model['_id']; $isBaseline = 0;
        } else {
            $score = psb_clamp_score((float)$strat['baseline_score']);
            $modelId = null; $isBaseline = 1;
        }
        $band = band_key($pdo, $score);
        q($pdo, "INSERT INTO signals (id,strategy_id,model_id,symbol,side,timeframe,entry,sl,tp,model_score,score,band,
                 is_baseline,features,status,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,'waiting_entry',?)",
            [$id, $strat['id'], $modelId, (string)($in['symbol'] ?? ''), (string)($in['side'] ?? 'buy'),
             $in['timeframe'] ?? null, $entry, $sl, $tp, $score, $score, $band, $isBaseline,
             json_encode($features, JSON_UNESCAPED_UNICODE), now()]);
        q($pdo, "INSERT INTO signal_events (signal_id,from_status,to_status,reason) VALUES (?,NULL,'waiting_entry','published')", [$id]);
        audit($pdo, 'webhook', 'signal_published', $id);
        if (($strat['entry_type'] ?? 'limit') === 'market' && isset($in['last_price'])) {
            $row = one($pdo, "SELECT s.*, st.entry_type, st.expiry_max_pct, st.expiry_max_atr, st.expiry_max_age_min,
                                     st.arb_min_net_edge_pct, st.arb_max_life_s, st.style, st.market, st.min_score
                              FROM signals s JOIN strategies st ON st.id=s.strategy_id WHERE s.id=?", [$id]);
            if ($row) { track_signal($pdo, $row, (float)$in['last_price'], time()); }
        }
        return $done('accepted', ['ok' => true, 'id' => $id, 'score' => $score, 'band' => $band, 'result' => 'signal']);
    } catch (Exception $e) {
        q($pdo, "UPDATE webhook_log SET result=? WHERE id=?", ['error: '.substr($e->getMessage(), 0, 40), $logid]);
        return ['code' => 400, 'body' => ['ok' => false, 'error' => 'bad payload']];
    }
}
