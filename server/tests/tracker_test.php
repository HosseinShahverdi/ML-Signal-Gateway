<?php
// Table-driven tracker cases. SAME table as tests/test_status_parity.py. Run: php server/tests/tracker_test.php
declare(strict_types=1);
require __DIR__.'/../lib.php';

$BASE = ['id' => 's1', 'symbol' => 'XAUUSD', 'entry' => 2650.5, 'sl' => 2640.0, 'tp' => 2670.0,
         'published_at' => '1970-01-01 00:00:00', 'features' => '{}'];

// name, side, entry_type, status, price, age_s, pct, atr_mult, atr, max_age_min, arb_life_s, expected, reason_part
$CASES = [
 ['buy_limit_above_entry','buy','limit','waiting_entry',2652.0,0,0.15,null,null,120,null,null,''],
 ['buy_limit_touch_entry','buy','limit','waiting_entry',2650.4,0,0.15,null,null,120,null,'in_trade','price reached entry'],
 ['buy_in_trade_tp','buy','limit','in_trade',2670.1,0,0.15,null,null,120,null,'tp_hit','take profit touched'],
 ['buy_in_trade_sl','buy','limit','in_trade',2639.0,0,0.15,null,null,120,null,'sl_hit','stop loss touched'],
 ['sell_limit_below_entry','sell','limit','waiting_entry',2648.0,0,0.15,null,null,120,null,null,''],
 ['sell_limit_touch_entry','sell','limit','waiting_entry',2650.6,0,0.15,null,null,120,null,'in_trade','price reached entry'],
 ['sell_in_trade_tp','sell','limit','in_trade',2630.0,0,0.15,null,null,120,null,'tp_hit','take profit touched'],
 ['sell_in_trade_sl','sell','limit','in_trade',2662.0,0,0.15,null,null,120,null,'sl_hit','stop loss touched'],
 ['distance_expiry','buy','limit','waiting_entry',2656.1,0,0.15,null,null,120,null,'expired','0.21% away'],
 ['tp_before_entry','buy','limit','waiting_entry',2671.0,0,5.0,null,null,120,null,'expired','move missed'],
 ['sl_before_entry','buy','limit','waiting_entry',2639.0,0,5.0,null,null,120,null,'expired','setup invalid'],
 ['age_expiry','buy','limit','waiting_entry',null,121,0.15,null,null,1,null,'expired','max age reached'],
 ['market_within_tol','buy','market','waiting_entry',2650.6,0,0.15,null,null,120,null,'in_trade','market entry within tolerance'],
 ['market_outside_tol','buy','market','waiting_entry',2660.0,0,0.15,null,null,120,null,'expired','away'],
 ['stop_entry_buy','buy','stop','waiting_entry',2650.6,0,0.15,null,null,120,null,'in_trade','price reached entry'],
 ['arb_max_life','buy','limit','waiting_entry',null,121,0.15,null,null,120,60,'expired','max life 60s reached'],
 ['closed_is_untouched','buy','limit','tp_hit',2639.0,0,0.15,null,null,120,null,null,''],
 ['atr_distance_expiry','buy','limit','waiting_entry',2661.0,0,null,2.0,5.0,120,null,'expired','away'],
];

$fail = 0;
foreach ($CASES as $c) {
    [$name,$side,$etype,$status,$price,$age,$pct,$atrm,$atr,$maxage,$arblife,$exp,$reason] = $c;
    $sig = $BASE;
    if ($side === 'sell') { $sig['sl'] = 2661.0; $sig['tp'] = 2631.0; }
    $sig['side'] = $side;
    $sig['status'] = $status;
    $sig['entry_type'] = $etype;
    $sig['expiry_max_pct'] = $pct;
    $sig['expiry_max_atr'] = $atrm;
    $sig['expiry_max_age_min'] = $maxage;
    $sig['arb_max_life_s'] = $arblife;
    $sig['style'] = $arblife !== null ? 'arbitrage' : 'swing';
    $sig['features'] = $atr !== null ? json_encode(['atr' => $atr]) : '{}';
    $d = psb_decide($sig, $price, $age);
    $got = $d['to'] ?? null;
    $want = $exp ?? null;
    $ok = ($got === $want) && ($reason === '' || ($d !== null && strpos($d['reason'], $reason) !== false));
    if (!$ok) {
        $fail++;
        echo "FAIL {$name}: got=".var_export($got, true)." want=".var_export($want, true)
            ." reason=".($d['reason'] ?? '-')."\n";
    }
}
// result_r parity
$tp = $BASE; $tp['status'] = 'in_trade';
$r = psb_r_multiple($tp, 'tp_hit');
if (abs($r - 1.86) > 0.01) { $fail++; echo "FAIL r_multiple tp: {$r}\n"; }
if (psb_r_multiple($tp, 'sl_hit') !== -1.0) { $fail++; echo "FAIL r_multiple sl\n"; }

echo $fail === 0 ? "tracker_test: OK (".(count($CASES) + 2)." checks)\n" : "tracker_test: {$fail} failures\n";
exit($fail === 0 ? 0 : 1);
