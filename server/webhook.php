<?php
// PSB TradingView entry point. Tiny on purpose: lib.php + raw body + answer. No auth, no session.
declare(strict_types=1);
require __DIR__.'/lib.php';
$raw = file_get_contents('php://input');
$res = handle_webhook(db(), (string)$raw);
out($res['body'], (int)$res['code']);
