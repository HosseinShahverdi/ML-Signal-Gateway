<?php
// PSB ML Signal Gateway - central JSON API. PHP 7.4+/8.x, PDO MySQL.
// Deploy: config.php + api.php in a web folder (e.g. public_html/psb/). Call api.php?action=...
declare(strict_types=1);
require __DIR__.'/config.php';
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
function out($d,int $code=200){ http_response_code($code); echo json_encode($d,JSON_UNESCAPED_UNICODE); exit; }
function fail(string $m,int $code=400){ out(['error'=>$m],$code); }
try{
  $pdo=new PDO('mysql:host='.DB_HOST.';dbname='.DB_NAME.';charset=utf8mb4',DB_USER,DB_PASS,[
    PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION, PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC]);
  $pdo->exec("SET time_zone='+00:00'");
}catch(Exception $e){ fail('db connection failed',500); }
function q(PDO $p,string $s,array $a=[]){ $st=$p->prepare($s); $st->execute($a); return $st; }
function one(PDO $p,string $s,array $a=[]){ return q($p,$s,$a)->fetch(); }
function all(PDO $p,string $s,array $a=[]){ return q($p,$s,$a)->fetchAll(); }
function body(){ $r=file_get_contents('php://input'); $j=json_decode($r,true); return is_array($j)?$j:[]; }
function now(){ return gmdate('Y-m-d H:i:s'); }
function audit(PDO $p,string $actor,string $action,string $target='',$detail=''){
  q($p,"INSERT INTO audit_log (actor,action,target,detail,ip) VALUES (?,?,?,?,?)",
    [$actor,$action,$target,$detail,$_SERVER['REMOTE_ADDR']??'']);
}
function perms(PDO $p,array $acc){
  if((int)$acc['role_id']===1){ return array_column(all($p,"SELECT `key` FROM permissions"),'key'); }
  $rows=all($p,"SELECT p.`key`, COALESCE(o.allowed, rp.allowed, 0) allowed
     FROM permissions p
     LEFT JOIN role_permissions rp ON rp.role_id=? AND rp.permission_key=p.`key`
     LEFT JOIN account_permission_overrides o ON o.account_id=? AND o.permission_key=p.`key`",
     [$acc['role_id'],$acc['id']]);
  $out=[]; foreach($rows as $r){ if((int)$r['allowed']===1) $out[]=$r['key']; } return $out;
}
function bearer(){
  // cPanel/Apache often strips Authorization; read every place it can appear.
  $h=$_SERVER['HTTP_AUTHORIZATION']??$_SERVER['REDIRECT_HTTP_AUTHORIZATION']??'';
  if(!$h && function_exists('getallheaders')){ foreach(getallheaders() as $k=>$v){ if(strcasecmp($k,'Authorization')===0){$h=$v;break;} } }
  if(!$h && function_exists('apache_request_headers')){ foreach(apache_request_headers() as $k=>$v){ if(strcasecmp($k,'Authorization')===0){$h=$v;break;} } }
  return $h;
}
function auth(PDO $p){
  $h=bearer();
  if(!preg_match('/Bearer\s+(\S+)/',$h,$m)) fail('missing bearer token',401);
  $hash=hash('sha256',$m[1]);
  $s=one($p,"SELECT * FROM sessions WHERE token_hash=? AND revoked_at IS NULL AND expires_at>?",[$hash,now()]);
  if(!$s) fail('invalid or expired session',401);
  $acc=one($p,"SELECT * FROM accounts WHERE id=? AND status='active'",[$s['account_id']]);
  if(!$acc) fail('account not active',403);
  return [$acc, perms($p,$acc)];
}
function need(array $perms,string $k){ if(!in_array($k,$perms,true)) fail('permission denied: '.$k,403); }
$action=$_GET['action']??'';
$in=body();
switch($action){
case 'register':
  $u=trim((string)($in['username']??'')); $pw=(string)($in['password']??'');
  $dn=trim((string)($in['display_name']??'')); if($dn==='') $dn=$u;
  $sw=one($pdo,"SELECT `value` FROM settings WHERE `key`='switch.signups'");
  if($sw && $sw['value']==='0') fail('registration is disabled',403);
  if(!preg_match('/^[A-Za-z0-9_.]{3,}$/',$u)) fail('username: letters, digits, _ and . only (3+)',400);
  if(strlen($pw)<8) fail('password must be at least 8 characters',400);
  if(one($pdo,"SELECT id FROM accounts WHERE username=?",[$u])) fail('username already taken',409);
  q($pdo,"INSERT INTO accounts (username,display_name,password_hash,role_id,status,must_change_password) VALUES (?,?,?,2,'active',0)",
    [$u,$dn,password_hash($pw,PASSWORD_ARGON2ID)]);
  $id=(int)$pdo->lastInsertId();
  q($pdo,"INSERT INTO account_settings (account_id) VALUES (?)",[$id]);
  audit($pdo,'@'.$u,'register');
  $acc=one($pdo,"SELECT * FROM accounts WHERE id=?",[$id]);
  $tok=bin2hex(random_bytes(32));
  q($pdo,"INSERT INTO sessions (id,account_id,token_hash,expires_at) VALUES (?,?,?,?)",
    [bin2hex(random_bytes(16)),$id,hash('sha256',$tok),gmdate('Y-m-d H:i:s',time()+86400*SESSION_DAYS)]);
  out(['token'=>$tok,'must_change_password'=>0,'account'=>['id'=>$id,'username'=>$u,'role_id'=>2],'permissions'=>perms($pdo,$acc)]);
case 'health':
  $n=one($pdo,"SELECT COUNT(*) c FROM information_schema.tables WHERE table_schema=DATABASE()");
  out(['ok'=>true,'tables'=>(int)$n['c'],'time'=>now()]);
case 'login':
  $u=trim((string)($in['username']??'')); $pw=(string)($in['password']??'');
  $acc=one($pdo,"SELECT * FROM accounts WHERE username=?",[$u]);
  if(!$acc || !password_verify($pw,(string)$acc['password_hash'])){
    if($acc) q($pdo,"UPDATE accounts SET failed_logins=failed_logins+1 WHERE id=?",[$acc['id']]);
    audit($pdo,$u,'login_failed'); fail('invalid credentials',401);
  }
  if($acc['status']!=='active') fail('account not active',403);
  if($acc['locked_until'] && $acc['locked_until']>now()) fail('account locked',423);
  $tok=bin2hex(random_bytes(32));
  q($pdo,"INSERT INTO sessions (id,account_id,token_hash,expires_at) VALUES (?,?,?,?)",
    [bin2hex(random_bytes(16)),$acc['id'],hash('sha256',$tok),gmdate('Y-m-d H:i:s',time()+86400*SESSION_DAYS)]);
  q($pdo,"UPDATE accounts SET failed_logins=0,last_seen_at=? WHERE id=?", [now(),$acc['id']]);
  audit($pdo,'@'.$u,'login');
  out(['token'=>$tok,'must_change_password'=>(int)$acc['must_change_password'],
       'account'=>['id'=>(int)$acc['id'],'username'=>$acc['username'],'role_id'=>(int)$acc['role_id']],
       'permissions'=>perms($pdo,$acc)]);
case 'logout':
  [$acc,$pm]=auth($pdo);
  $h=$_SERVER['HTTP_AUTHORIZATION']??''; preg_match('/Bearer\s+(\S+)/',$h,$m);
  q($pdo,"UPDATE sessions SET revoked_at=? WHERE token_hash=?", [now(),hash('sha256',$m[1])]);
  out(['ok'=>true]);
case 'me':
  [$acc,$pm]=auth($pdo);
  out(['account'=>['id'=>(int)$acc['id'],'username'=>$acc['username'],'role_id'=>(int)$acc['role_id'],
        'must_change_password'=>(int)$acc['must_change_password']],'permissions'=>$pm]);
case 'password':
  [$acc,$pm]=auth($pdo);
  $new=(string)($in['new']??''); $old=(string)($in['old']??'');
  if(strlen($new)<8) fail('password must be at least 8 characters',400);
  if(!$acc['must_change_password'] && !password_verify($old,(string)$acc['password_hash'])) fail('current password wrong',403);
  q($pdo,"UPDATE accounts SET password_hash=?,must_change_password=0 WHERE id=?",[password_hash($new,PASSWORD_ARGON2ID),$acc['id']]);
  audit($pdo,'@'.$acc['username'],'password_change');
  out(['ok'=>true]);
case 'signals':
  [$acc,$pm]=auth($pdo); need($pm,'signals.view');
  $lim=min(500,max(1,(int)($_GET['limit']??200)));
  out(all($pdo,"SELECT * FROM v_signal_feed ORDER BY pinned DESC, published_at DESC LIMIT $lim"));
case 'signal':
  [$acc,$pm]=auth($pdo); need($pm,'signals.view');
  $s=one($pdo,"SELECT * FROM signals WHERE id=?",[$_GET['id']??'']);
  if(!$s) fail('not found',404);
  $s['events']=all($pdo,"SELECT from_status,to_status,reason,created_at FROM signal_events WHERE signal_id=? ORDER BY id",[$s['id']]);
  out($s);
case 'signal_status':
  [$acc,$pm]=auth($pdo); need($pm,'signals.manage');
  $id=(string)($in['id']??''); $st=(string)($in['status']??'');
  $s=one($pdo,"SELECT * FROM signals WHERE id=?",[$id]); if(!$s) fail('not found',404);
  $closed=['tp_hit','sl_hit','expired','cancelled'];
  if(in_array($s['status'],$closed,true) && $st!==$s['status']) fail('closed signal cannot change status',409);
  $closedAt=in_array($st,$closed,true)?now():$s['closed_at'];
  q($pdo,"UPDATE signals SET status=?,status_reason=?,closed_at=?,result_r=? WHERE id=?",
    [$st,$in['reason']??null,$closedAt,$in['result_r']??$s['result_r'],$id]);
  q($pdo,"INSERT INTO signal_events (signal_id,from_status,to_status,reason) VALUES (?,?,?,?)",
    [$id,$s['status'],$st,$in['reason']??null]);
  audit($pdo,'@'.$acc['username'],'signal_status',$id,$st);
  out(['ok'=>true]);
case 'strategies':
  [$acc,$pm]=auth($pdo); need($pm,'strategies.view');
  out(all($pdo,"SELECT id,`key`,name,market,style,status,execution_venue,min_score,baseline_score FROM strategies ORDER BY id"));
case 'users':
  [$acc,$pm]=auth($pdo); need($pm,'users.manage');
  out(all($pdo,"SELECT a.id,a.username,a.display_name,r.name role,a.status,a.last_seen_at
        FROM accounts a JOIN roles r ON r.id=a.role_id WHERE a.status<>'deleted' ORDER BY a.username"));
case 'plans':
  out(all($pdo,"SELECT * FROM v_plan_availability ORDER BY id"));
case 'settings':
  [$acc,$pm]=auth($pdo); need($pm,'system.risk');
  out(all($pdo,"SELECT `key`,`value` FROM settings ORDER BY `key`"));
case 'setting_set':
  [$acc,$pm]=auth($pdo); need($pm,'system.risk');
  q($pdo,"INSERT INTO settings (`key`,`value`) VALUES (?,?) ON DUPLICATE KEY UPDATE `value`=VALUES(`value`)",
    [(string)($in['key']??''),(string)($in['value']??'')]);
  audit($pdo,'@'.$acc['username'],'setting_set',(string)($in['key']??''));
  out(['ok'=>true]);
case 'invoice_paid':
  [$acc,$pm]=auth($pdo); need($pm,'billing.manage');
  $id=(int)($in['id']??0);
  $inv=one($pdo,"SELECT * FROM invoices WHERE id=?",[$id]); if(!$inv) fail('not found',404);
  if($inv['status']==='paid') fail('already paid',409);
  q($pdo,"UPDATE invoices SET status='paid',paid_at=?,tx_hash=? WHERE id=?", [now(),$in['tx_hash']??null,$id]);
  $days=(int)one($pdo,"SELECT period_days FROM plans WHERE id=?",[$inv['plan_id']])['period_days'];
  $base=one($pdo,"SELECT GREATEST(?, IFNULL((SELECT MAX(ends_at) FROM subscriptions WHERE account_id=? AND status='active'),?)) b",[now(),$inv['account_id'],now()])['b'];
  q($pdo,"INSERT INTO subscriptions (account_id,plan_id,status,starts_at,ends_at,source) VALUES (?,?, 'active', ?, DATE_ADD(?, INTERVAL ? DAY),'payment')",
    [$inv['account_id'],$inv['plan_id'],$base,$base,$days]);
  q($pdo,"INSERT INTO payment_events (invoice_id,kind,detail) VALUES (?,'paid',?)",[$id,$in['tx_hash']??null]);
  audit($pdo,'@'.$acc['username'],'invoice_paid',(string)$id);
  out(['ok'=>true]);
case 'webhook':
  $raw=file_get_contents('php://input');
  $sig=$_SERVER['HTTP_X_WEBHOOK_SIGNATURE']??'';
  $secretOk = (($in['secret']??'')===WEBHOOK_SECRET);
  $hmacOk = $sig && hash_equals(hash_hmac('sha256',$raw,WEBHOOK_SECRET),$sig);
  if(!$secretOk && !$hmacOk) fail('bad webhook secret',401);
  $strat=one($pdo,"SELECT * FROM strategies WHERE `key`=? AND status='active'",[(string)($in['strategy']??'')]);
  if(!$strat) fail('unknown or inactive strategy',404);
  $entry=(float)($in['price']??0); $sl=(float)($in['sl']??0); $tp=(float)($in['tp']??0);
  if($entry<=0||$sl<=0||$tp<=0) fail('invalid levels',400);
  $id=substr(hash('sha256',$strat['id'].'|'.($in['symbol']??'').'|'.($in['side']??'').'|'.$entry.'|'.$sl.'|'.$tp.'|'.($in['time']??'')),0,32);
  $exists=one($pdo,"SELECT id FROM signals WHERE id=?",[$id]);
  if($exists) out(['ok'=>true,'duplicate'=>true,'id'=>$id]);
  $score=max(1,min(100,(int)$strat['baseline_score']));
  $band=one($pdo,"SELECT `key` FROM score_bands WHERE ? BETWEEN low AND high",[$score]);
  q($pdo,"INSERT INTO signals (id,strategy_id,symbol,side,timeframe,entry,sl,tp,model_score,score,band,is_baseline,status)
     VALUES (?,?,?,?,?,?,?,?,?,?,?,1,'waiting_entry')",
    [$id,$strat['id'],(string)($in['symbol']??''),(string)($in['side']??'buy'),$in['timeframe']??null,$entry,$sl,$tp,$score,$score,$band['key']]);
  q($pdo,"INSERT INTO signal_events (signal_id,from_status,to_status,reason) VALUES (?,NULL,'waiting_entry','published')",[$id]);
  audit($pdo,'webhook','signal_published',$id);
  out(['ok'=>true,'id'=>$id,'score'=>$score,'band'=>$band['key']]);
default:
  fail('unknown action',404);
}
