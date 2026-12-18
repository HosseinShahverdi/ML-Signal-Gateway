<?php
// Parity: PHP score_features() vs Python ScoreModel.predict_score(). Run: php server/tests/score_parity.php
declare(strict_types=1);
require __DIR__.'/../lib.php';
$dir = __DIR__.'/fixtures';
$files = glob($dir.'/model_*.json') ?: [];
if (!$files) { echo "SKIP: no fixtures yet (produced by PART 2 tests/test_model_export.py)\n"; exit(0); }
$fail = 0; $rows = 0;
foreach ($files as $f) {
    $j = json_decode((string)file_get_contents($f), true);
    if (!is_array($j) || empty($j['model']) || empty($j['cases'])) { echo "SKIP malformed {$f}\n"; continue; }
    foreach ($j['cases'] as $c) {
        $got = score_features($j['model'], $c['features']);
        $want = (int)$c['score'];
        $rows++;
        if (abs($got - $want) > 1) { $fail++; echo "FAIL ".basename($f)." row {$rows}: php={$got} python={$want}\n"; }
    }
}
echo $fail === 0 ? "score_parity: OK ({$rows} rows)\n" : "score_parity: {$fail} failures\n";
exit($fail === 0 ? 0 : 1);
