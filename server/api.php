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
    PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC,
    PDO::ATTR_EMULATE_PREPARES=>false,
    PDO::ATTR_STRINGIFY_FETCHES=>false]);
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
function admin(PDO $p,string $perm){ [$a,$pm]=auth($p); need($pm,$perm); return $a; }
function restrictions(PDO $p,int $aid){
  $out=[];
  foreach(all($p,"SELECT kind,value FROM account_restrictions WHERE account_id=? AND (ends_at IS NULL OR ends_at>?)",[$aid,now()]) as $r){ $out[$r['kind']]=$r['value']; }
  return $out;
}
function allowed_strategies(PDO $p,int $aid){
  return all($p,"SELECT s.id,s.`key`,s.name,s.market,s.style,s.timeframe,
        (SELECT name FROM models m WHERE m.strategy_id=s.id AND m.status='active' LIMIT 1) AS model,
        (CASE WHEN NOT EXISTS(SELECT 1 FROM plan_strategies ps WHERE ps.strategy_id=s.id)
              OR EXISTS(SELECT 1 FROM plan_strategies ps JOIN subscriptions sub ON sub.plan_id=ps.plan_id
                        WHERE ps.strategy_id=s.id AND sub.account_id=? AND sub.status IN ('active','grace') AND sub.ends_at>?)
         THEN 1 ELSE 0 END) AS allowed
        FROM strategies s WHERE s.visible=1 AND s.status='active' ORDER BY s.id",[$aid,now()]);
}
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
  $h=bearer();
  if(preg_match('/Bearer\s+(\S+)/',$h,$m)){
    q($pdo,"UPDATE sessions SET revoked_at=? WHERE token_hash=?", [now(),hash('sha256',$m[1])]);
  }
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
  $since=(string)($_GET['since']??'');
  $sql="SELECT f.*, s.strategy_id, s.model_score, s.flags, s.last_price, s.updated_at FROM v_signal_feed f JOIN signals s ON s.id=f.id";
  $args=[];
  if($since!==''){ $sql.=" WHERE s.updated_at>=?"; $args[]=$since; }
  out(all($pdo,$sql." ORDER BY f.published_at DESC LIMIT $lim",$args));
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
  q($pdo,"UPDATE signals SET status=?,status_reason=?,closed_at=?,result_r=?,updated_at=? WHERE id=?",
    [$st,$in['reason']??null,$closedAt,$in['result_r']??$s['result_r'],now(),$id]);
  q($pdo,"INSERT INTO signal_events (signal_id,from_status,to_status,reason) VALUES (?,?,?,?)",
    [$id,$s['status'],$st,$in['reason']??null]);
  audit($pdo,'@'.$acc['username'],'signal_status',$id,$st);
  out(['ok'=>true]);
case 'strategies':
  [$acc,$pm]=auth($pdo); need($pm,'strategies.view');
  $sql="SELECT s.*, (SELECT name FROM models m WHERE m.strategy_id=s.id AND m.status='active' LIMIT 1) AS model FROM strategies s";
  if(($_GET['active_only']??'')==='1') $sql.=" WHERE s.status='active'";
  out(all($pdo,$sql." ORDER BY s.id"));
case 'strategies_save':
  $adm=admin($pdo,'strategies.edit');
  $id=(int)($in['id']??0);
  $fields=['key','name','market','style','source_type','entry_type','expiry_max_pct','expiry_max_atr','expiry_max_age_min','arb_min_net_edge_pct','arb_max_life_s','timeframe','risk_level','execution_venue','min_score','desc_en','desc_fa','visible','baseline_score'];
  $data=[]; foreach($fields as $k){ if(array_key_exists($k,$in)) $data[$k]=$in[$k]; }
  if(empty($data['key'])||empty($data['name'])) fail('Name is required',400);
  $pdo->beginTransaction();
  try{
    if($id){
      $set=[];$args=[]; foreach($data as $k=>$v){ $set[]="`$k`=?"; $args[]=$v; }
      $args[]=now();$args[]=$id;
      q($pdo,"UPDATE strategies SET ".implode(',',$set).",updated_at=? WHERE id=?",$args);
      audit($pdo,'@'.$adm['username'],'edit strategy',$data['key']);
    }else{
      if(one($pdo,"SELECT id FROM strategies WHERE `key`=?",[$data['key']])) fail("A strategy with key '{$data['key']}' already exists",409);
      $cols=array_keys($data);
      q($pdo,"INSERT INTO strategies (`".implode('`,`',$cols)."`) VALUES (".implode(',',array_fill(0,count($cols),'?')).")",array_values($data));
      $id=(int)$pdo->lastInsertId();
      audit($pdo,'@'.$adm['username'],'create strategy',$data['key']);
    }
    $row=one($pdo,"SELECT * FROM strategies WHERE id=?",[$id]);
    $v=(int)(one($pdo,"SELECT COALESCE(MAX(version),0) v FROM strategy_versions WHERE strategy_id=?",[$id])['v'])+1;
    q($pdo,"INSERT INTO strategy_versions (strategy_id,version,definition) VALUES (?,?,?)",[$id,$v,json_encode($row,JSON_UNESCAPED_UNICODE)]);
    $pdo->commit();
  }catch(Exception $e){ $pdo->rollBack(); fail('save strategy failed',500); }
  out(['ok'=>true,'id'=>$id]);
case 'strategies_set_status':
  admin($pdo,'strategies.edit'); $id=(int)($in['id']??0); $st=(string)($in['status']??'draft');
  if($st==='active'){ $s=one($pdo,"SELECT style,test_alert_at FROM strategies WHERE id=?",[$id]); if(!$s||!$s['style']||!$s['test_alert_at']) fail('strategy needs a style and a test alert before activation',409); }
  q($pdo,"UPDATE strategies SET status=?,updated_at=? WHERE id=?",[$st,now(),$id]); out(['ok'=>true]);
case 'users':
  admin($pdo,'users.manage');
  $sql="SELECT * FROM v_user_overview WHERE 1=1"; $args=[];
  $status=$_GET['status']??''; $search=$_GET['search']??'';
  if($status!=='deleted') $sql.=" AND status<>'deleted'";   // deleted accounts only under the 'deleted' filter
  if($status==='pc') $sql.=" AND (has_pc=1 OR role='PC trader')";
  elseif($status!==''){ $sql.=" AND status=?"; $args[]=$status; }
  if($search!==''){ $sql.=" AND (username LIKE ? OR display_name LIKE ?)"; $args[]="%$search%"; $args[]="%$search%"; }
  out(all($pdo,$sql." ORDER BY username",$args));
case 'plans':
  out(all($pdo,"SELECT p.*, v.sold, v.state FROM plans p JOIN v_plan_availability v ON v.id=p.id ORDER BY p.id"));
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
  $ip=$_SERVER['REMOTE_ADDR']??'';
  q($pdo,"INSERT INTO webhook_log (received_at,ip,body,result) VALUES (?,?,?,'received')",[now(),$ip,$raw]);
  $logid=(int)$pdo->lastInsertId();
  $sig=$_SERVER['HTTP_X_WEBHOOK_SIGNATURE']??'';
  $secretOk = hash_equals(WEBHOOK_SECRET,(string)($in['secret']??''));
  $hmacOk = $sig && hash_equals(hash_hmac('sha256',$raw,WEBHOOK_SECRET),$sig);
  if(!$secretOk && !$hmacOk){ q($pdo,"UPDATE webhook_log SET result='rejected: secret' WHERE id=?",[$logid]); fail('bad webhook secret',401); }
  $strat=one($pdo,"SELECT * FROM strategies WHERE `key`=? AND status='active'",[(string)($in['strategy']??'')]);
  if(!$strat){ q($pdo,"UPDATE webhook_log SET result='rejected: strategy' WHERE id=?",[$logid]); fail('unknown or inactive strategy',404); }
  $entry=(float)($in['price']??0); $sl=(float)($in['sl']??0); $tp=(float)($in['tp']??0);
  if($entry<=0||$sl<=0||$tp<=0){ q($pdo,"UPDATE webhook_log SET result='rejected: levels' WHERE id=?",[$logid]); fail('invalid levels',400); }
  $id=substr(hash('sha256',$strat['id'].'|'.($in['symbol']??'').'|'.($in['side']??'').'|'.$entry.'|'.$sl.'|'.$tp.'|'.($in['time']??'')),0,32);
  $exists=one($pdo,"SELECT id FROM signals WHERE id=?",[$id]);
  if($exists){ q($pdo,"UPDATE webhook_log SET result='duplicate' WHERE id=?",[$logid]); out(['ok'=>true,'duplicate'=>true,'id'=>$id]); }
  $score=max(1,min(100,(int)$strat['baseline_score']));
  $band=one($pdo,"SELECT `key` FROM score_bands WHERE ? BETWEEN low AND high",[$score]);
  q($pdo,"INSERT INTO signals (id,strategy_id,symbol,side,timeframe,entry,sl,tp,model_score,score,band,is_baseline,status,updated_at)
     VALUES (?,?,?,?,?,?,?,?,?,?,?,1,'waiting_entry',?)",
    [$id,$strat['id'],(string)($in['symbol']??''),(string)($in['side']??'buy'),$in['timeframe']??null,$entry,$sl,$tp,$score,$score,$band['key'],now()]);
  q($pdo,"INSERT INTO signal_events (signal_id,from_status,to_status,reason) VALUES (?,NULL,'waiting_entry','published')",[$id]);
  q($pdo,"UPDATE webhook_log SET result='accepted' WHERE id=?",[$logid]);
  audit($pdo,'webhook','signal_published',$id);
  out(['ok'=>true,'id'=>$id,'score'=>$score,'band'=>$band['key']]);

case 'roles_list':
  admin($pdo,'users.manage'); out(all($pdo,"SELECT id,name,is_system FROM roles ORDER BY id"));
case 'permission_matrix':
  admin($pdo,'users.manage');
  out(['roles'=>all($pdo,"SELECT id,name,is_system FROM roles ORDER BY id"),
       'perms'=>all($pdo,"SELECT `key`,section,name_en,name_fa,name_en AS label_en,name_fa AS label_fa FROM permissions ORDER BY section,`key`"),
       'cells'=>array_map(fn($r)=>[(int)$r['role_id'],$r['permission_key'],(int)$r['allowed']], all($pdo,"SELECT role_id,permission_key,allowed FROM role_permissions"))]);
case 'user_get':
  admin($pdo,'users.manage'); out(one($pdo,"SELECT a.*,r.name role FROM accounts a JOIN roles r ON r.id=a.role_id WHERE a.id=?",[(int)($_GET['id']??0)])?:new stdClass);
case 'user_counts':
  admin($pdo,'users.manage');
  $rows=all($pdo,"SELECT status,has_pc,role FROM v_user_overview WHERE status<>'deleted'");
  $c=['all'=>count($rows),'pc'=>0,'active'=>0,'pending'=>0,'suspended'=>0,'banned'=>0];
  foreach($rows as $r){ if($r['has_pc']||$r['role']==='PC trader') $c['pc']++; if(isset($c[$r['status']])) $c[$r['status']]++; }
  out($c);
case 'users_create':
  admin($pdo,'users.manage');
  $u=trim((string)($in['username']??'')); $pw=(string)($in['password']??''); $rid=(int)($in['role_id']??2); $dn=(string)($in['display_name']??$u);
  if(!preg_match('/^[A-Za-z0-9_.]{3,}$/',$u)) fail('username invalid',400);
  if(strlen($pw)<8) fail('password must be at least 8 characters',400);
  if(!in_array($rid,[1,2,3],true)) fail('role invalid',400);
  if(one($pdo,"SELECT id FROM accounts WHERE username=?",[$u])) fail('username already taken',409);
  q($pdo,"INSERT INTO accounts (username,display_name,password_hash,role_id,status,must_change_password) VALUES (?,?,?,?, 'active',1)",[$u,$dn,password_hash($pw,PASSWORD_ARGON2ID),$rid]);
  $id=(int)$pdo->lastInsertId(); q($pdo,"INSERT INTO account_settings (account_id) VALUES (?)",[$id]);
  audit($pdo,'admin','users_create',$u); out(['ok'=>true,'id'=>$id]);
case 'users_rename':
  admin($pdo,'users.manage'); q($pdo,"UPDATE accounts SET display_name=? WHERE id=?",[(string)($in['display_name']??''),(int)($in['id']??0)]); out(['ok'=>true]);
case 'users_reset_password':
  admin($pdo,'users.manage'); q($pdo,"UPDATE accounts SET password_hash=?,must_change_password=1 WHERE id=?",[password_hash((string)($in['password']??''),PASSWORD_ARGON2ID),(int)($in['id']??0)]); out(['ok'=>true]);
case 'users_set_role':
  $adm=admin($pdo,'users.manage'); $id=(int)($in['id']??0);
  if(isset($in['role'])){ $rr=one($pdo,"SELECT id FROM roles WHERE name=?",[(string)$in['role']]); if(!$rr) fail('role not found',404); $rid=(int)$rr['id']; }
  else $rid=(int)($in['role_id']??2);
  $tgt=one($pdo,"SELECT role_id,status FROM accounts WHERE id=?",[$id]);
  if(!$tgt) fail('account not found',404);
  if($rid!==1 && (int)$tgt['role_id']===1 && $tgt['status']==='active'
     && (int)one($pdo,"SELECT COUNT(*) c FROM accounts WHERE role_id=1 AND status='active' AND id<>?",[$id])['c']===0)
    fail('Keep at least one active admin: create another admin first',409);
  q($pdo,"UPDATE accounts SET role_id=? WHERE id=?",[$rid,$id]);
  audit($pdo,'@'.$adm['username'],'change role','@'.(one($pdo,"SELECT username FROM accounts WHERE id=?",[$id])['username']??''),(string)$rid);
  out(['ok'=>true]);
case 'users_set_status':
  $adm=admin($pdo,'users.manage'); $id=(int)($in['id']??0); $st=(string)($in['status']??''); $reason=(string)($in['reason']??'');
  if($id===(int)$adm['id'] && $st!=='active') fail('You cannot block your own account',409);
  $tgt=one($pdo,"SELECT role_id,status FROM accounts WHERE id=?",[$id]);
  if(!$tgt) fail('account not found',404);
  if($st!=='active' && (int)$tgt['role_id']===1 && $tgt['status']==='active'
     && (int)one($pdo,"SELECT COUNT(*) c FROM accounts WHERE role_id=1 AND status='active' AND id<>?",[$id])['c']===0)
    fail('Keep at least one active admin: create another admin first',409);
  $pdo->beginTransaction();
  try{
    q($pdo,"UPDATE accounts SET status=?,status_reason=? WHERE id=?",[$st,$reason!==''?$reason:null,$id]);
    if($st==='banned') q($pdo,"UPDATE exchange_connections SET status='revoked' WHERE account_id=?",[$id]);
    if($st==='banned'||$st==='suspended'){
      q($pdo,"UPDATE sessions SET revoked_at=? WHERE account_id=? AND revoked_at IS NULL",[now(),$id]);
      q($pdo,"UPDATE autotrade_profiles SET paused=1 WHERE account_id=?",[$id]);
      q($pdo,"UPDATE mt5_clients SET paused=1 WHERE account_id=?",[$id]);
    }
    audit($pdo,'@'.$adm['username'],'status '.$st,'@'.(one($pdo,"SELECT username FROM accounts WHERE id=?",[$id])['username']??''),$reason);
    $pdo->commit();
  }catch(Exception $e){ $pdo->rollBack(); fail('status change failed',500); }
  out(['ok'=>true]);
case 'users_delete':
  $adm=admin($pdo,'users.manage'); $id=(int)($in['id']??0);
  if($id===(int)$adm['id']) fail('You cannot delete your own account',409);
  $tgt=one($pdo,"SELECT role_id,status,username FROM accounts WHERE id=?",[$id]);
  if(!$tgt) fail('account not found',404);
  if((int)$tgt['role_id']===1 && $tgt['status']==='active'
     && (int)one($pdo,"SELECT COUNT(*) c FROM accounts WHERE role_id=1 AND status='active' AND id<>?",[$id])['c']===0)
    fail('Keep at least one active admin: create another admin first',409);
  if($tgt['status']==='deleted') fail('account already deleted',409);
  // Soft delete: keep the row so invoices, subscriptions, payments and audit history stay intact.
  // Free the username for reuse, end access, and remove stored exchange secrets.
  $pdo->beginTransaction();
  try{
    $freed=substr($tgt['username'],0,40).'~del'.$id;
    q($pdo,"UPDATE accounts SET status='deleted',status_reason=?,username=?,must_change_password=1 WHERE id=?",
      ['deleted by @'.$adm['username'],$freed,$id]);
    q($pdo,"UPDATE sessions SET revoked_at=? WHERE account_id=? AND revoked_at IS NULL",[now(),$id]);
    q($pdo,"DELETE FROM exchange_connections WHERE account_id=?",[$id]);
    q($pdo,"UPDATE subscriptions SET status='cancelled' WHERE account_id=? AND status='active'",[$id]);
    q($pdo,"UPDATE autotrade_profiles SET enabled=0,paused=1 WHERE account_id=?",[$id]);
    q($pdo,"UPDATE mt5_clients SET paused=1 WHERE account_id=?",[$id]);
    audit($pdo,'@'.$adm['username'],'delete account (history kept, keys removed)','@'.$tgt['username'],'renamed to '.$freed);
    $pdo->commit();
  }catch(Exception $e){ $pdo->rollBack(); fail('delete failed',500); }
  out(['ok'=>true]);
case 'codes_list':
  admin($pdo,'codes.manage'); out(all($pdo,"SELECT c.*,r.name role FROM access_codes c JOIN roles r ON r.id=c.role_id ORDER BY c.id DESC"));
case 'codes_generate':
  admin($pdo,'codes.manage'); $rid=(int)($in['role_id']??2); if(!in_array($rid,[2,3],true)) fail('codes cannot create admins',400);
  $code=strtoupper(bin2hex(random_bytes(4))); $days=(int)($in['days']??7);
  q($pdo,"INSERT INTO access_codes (code_hash,code_enc,label,role_id,max_uses,expires_at,auto_approve) VALUES (?,'',?,?,?, ?,1)",
    [hash('sha256',$code),(string)($in['label']??'code'),$rid,(int)($in['max_uses']??1),gmdate('Y-m-d H:i:s',time()+86400*$days)]);
  out(['ok'=>true,'code'=>$code,'id'=>(int)$pdo->lastInsertId()]);
case 'codes_revoke':
  admin($pdo,'codes.manage'); q($pdo,"UPDATE access_codes SET revoked_at=? WHERE id=?",[now(),(int)($in['id']??0)]); out(['ok'=>true]);
case 'codes_delete':
  admin($pdo,'codes.manage'); q($pdo,"DELETE FROM access_codes WHERE id=?",[(int)($in['id']??0)]); out(['ok'=>true]);
case 'audit_list':
  admin($pdo,'users.manage'); $lim=min(1000,max(1,(int)($_GET['limit']??200))); $target=$_GET['target']??'';
  if($target!=='') out(all($pdo,"SELECT * FROM audit_log WHERE target=? OR detail LIKE ? ORDER BY id DESC LIMIT $lim",[$target,"%$target%"]));
  out(all($pdo,"SELECT * FROM audit_log ORDER BY id DESC LIMIT $lim"));
case 'payment_methods_list':
  [$a,$pm]=auth($pdo); out(all($pdo,"SELECT * FROM payment_methods ORDER BY id"));
case 'exchanges_list':
  auth($pdo); out(all($pdo,"SELECT e.*, (SELECT COUNT(*) FROM exchange_connections c WHERE c.exchange_id=e.id AND c.status='ok') AS members FROM exchanges e ORDER BY e.id"));
case 'invoices_create':
  admin($pdo,'billing.manage');
  $ref='INV-'.strtoupper(bin2hex(random_bytes(3)));
  q($pdo,"INSERT INTO invoices (ref,account_id,plan_id,method_id,amount,pay_address,client,expires_at) VALUES (?,?,?,?,?,?,'admin',?)",
    [$ref,(int)($in['account_id']??0),(int)($in['plan_id']??1),(int)($in['method_id']??1),(float)($in['amount']??0),(string)($in['pay_address']??''),gmdate('Y-m-d H:i:s',time()+1800)]);
  out(['ok'=>true,'id'=>(int)$pdo->lastInsertId(),'ref'=>$ref]);
case 'strategies_get':
  [$a,$pm]=auth($pdo); need($pm,'strategies.view'); out(one($pdo,"SELECT * FROM strategies WHERE id=?",[(int)($_GET['id']??0)])?:new stdClass);
case 'strategies_set_visible':
  admin($pdo,'strategies.edit'); q($pdo,"UPDATE strategies SET visible=? WHERE id=?",[(int)($in['visible']??1),(int)($in['id']??0)]); out(['ok'=>true]);
case 'strategies_delete':
  admin($pdo,'strategies.edit'); q($pdo,"DELETE FROM strategies WHERE id=?",[(int)($in['id']??0)]); out(['ok'=>true]);
case 'signals_timeline':
  [$a,$pm]=auth($pdo); need($pm,'signals.view'); out(all($pdo,"SELECT from_status,to_status,reason,created_at FROM signal_events WHERE signal_id=? ORDER BY id",[(string)($_GET['id']??'')]));
case 'signals_deliveries':
  admin($pdo,'signals.manage'); out(all($pdo,"SELECT * FROM signal_deliveries ORDER BY id DESC LIMIT 200"));
case 'orders_list':
  [$a,$pm]=auth($pdo); need($pm,'signals.view'); out(all($pdo,"SELECT * FROM orders ORDER BY id DESC LIMIT 200"));
case 'signals_pin':
  admin($pdo,'signals.manage');
  q($pdo,"UPDATE signals SET pinned=?,updated_at=? WHERE id=?",[(int)($in['pinned']??1),now(),(string)($in['id']??'')]);
  out(['ok'=>true]);
case 'signals_invalidate':
  admin($pdo,'signals.manage'); $id=(string)($in['id']??'');
  $s=one($pdo,"SELECT status FROM signals WHERE id=?",[$id]); if(!$s) fail('not found',404);
  if(in_array($s['status'],['tp_hit','sl_hit','expired','cancelled'],true)) fail('closed signal cannot change status',409);
  q($pdo,"UPDATE signals SET status='cancelled',status_reason=?,closed_at=?,updated_at=? WHERE id=?",[(string)($in['reason']??'invalidated'),now(),now(),$id]);
  q($pdo,"INSERT INTO signal_events (signal_id,from_status,to_status,reason) VALUES (?,?, 'cancelled',?)",[$id,$s['status'],(string)($in['reason']??'invalidated')]);
  out(['ok'=>true]);
case 'announcements_list':
  [$a,$pm]=auth($pdo); out(all($pdo,"SELECT * FROM announcements ORDER BY pinned DESC,id DESC"));
case 'announcements_delete':
  admin($pdo,'system.content'); q($pdo,"DELETE FROM announcements WHERE id=?",[(int)($in['id']??0)]); out(['ok'=>true]);
case 'announcements_pin':
  admin($pdo,'system.content'); q($pdo,"UPDATE announcements SET pinned=? WHERE id=?",[(int)($in['pinned']??1),(int)($in['id']??0)]); out(['ok'=>true]);
case 'legal_list':
  auth($pdo); out(all($pdo,"SELECT d.*, (SELECT COUNT(*) FROM legal_acceptances la WHERE la.document_id=d.id) AS accepted FROM legal_documents d WHERE d.id IN (SELECT MAX(id) FROM legal_documents GROUP BY doc_key) ORDER BY d.id"));
case 'legal_get':
  [$a,$pm]=auth($pdo); out(one($pdo,"SELECT * FROM legal_documents WHERE id=?",[(int)($_GET['id']??0)])?:new stdClass);
case 'legal_create':
  admin($pdo,'system.content'); $k=(string)($in['doc_key']??'tos');
  $v=(int)(one($pdo,"SELECT COALESCE(MAX(version),0)+1 v FROM legal_documents WHERE doc_key=?",[$k])['v']);
  q($pdo,"INSERT INTO legal_documents (doc_key,version,title_en,title_fa,body_en,body_fa,status) VALUES (?,?,?,?,?,?,'draft')",
    [$k,$v,(string)($in['title_en']??$k),(string)($in['title_fa']??$k),(string)($in['body_en']??''),(string)($in['body_fa']??'')]);
  out(['ok'=>true,'id'=>(int)$pdo->lastInsertId(),'version'=>$v]);
case 'legal_save_draft':
  admin($pdo,'system.content'); q($pdo,"UPDATE legal_documents SET title_en=?,title_fa=?,body_en=?,body_fa=? WHERE id=?",
    [(string)($in['title_en']??''),(string)($in['title_fa']??''),(string)($in['body_en']??''),(string)($in['body_fa']??''),(int)($in['id']??0)]); out(['ok'=>true]);
case 'legal_publish':
  admin($pdo,'system.content'); q($pdo,"UPDATE legal_documents SET status='published',published_at=? WHERE id=?",[now(),(int)($in['id']??0)]); out(['ok'=>true]);
case 'datasets_list':
  admin($pdo,'models.manage'); out(all($pdo,"SELECT * FROM datasets ORDER BY id DESC"));
case 'models_list':
  admin($pdo,'models.manage'); out(all($pdo,"SELECT * FROM models ORDER BY id DESC"));
case 'model_get':
  admin($pdo,'models.manage'); out(one($pdo,"SELECT * FROM models WHERE id=?",[(int)($_GET['id']??0)])?:new stdClass);
case 'datasets_delete':
  admin($pdo,'models.manage'); q($pdo,"DELETE FROM datasets WHERE id=?",[(int)($in['id']??0)]); out(['ok'=>true]);
case 'models_delete':
  admin($pdo,'models.manage'); q($pdo,"DELETE FROM models WHERE id=?",[(int)($in['id']??0)]); out(['ok'=>true]);
case 'models_set_status':
  admin($pdo,'models.manage'); $id=(int)($in['id']??0); $st=(string)($in['status']??'shadow');
  if($st==='active'){ $row=one($pdo,"SELECT strategy_id FROM models WHERE id=?",[$id]); $sid=(int)($row?$row['strategy_id']:0); q($pdo,"UPDATE models SET status='archived' WHERE strategy_id=? AND status='active' AND id<>?",[$sid,$id]); }
  q($pdo,"UPDATE models SET status=? WHERE id=?",[$st,$id]); out(['ok'=>true]);


case 'users_issue_login_code':
  admin($pdo,'users.manage'); $id=(int)($in['id']??0); $code=strtoupper(bin2hex(random_bytes(3)));
  q($pdo,"INSERT INTO login_codes (account_id,code_hash,purpose,expires_at) VALUES (?,?,'reset_password',?)",[$id,hash('sha256',$code),gmdate('Y-m-d H:i:s',time()+600)]);
  out(['ok'=>true,'code'=>$code]);
case 'users_create_pc_access':
  admin($pdo,'codes.manage'); $code=strtoupper(bin2hex(random_bytes(4)));
  q($pdo,"INSERT INTO access_codes (code_hash,code_enc,label,role_id,max_uses,expires_at,auto_approve) VALUES (?,'','pc access',3,1,?,1)",[hash('sha256',$code),gmdate('Y-m-d H:i:s',time()+86400*7)]);
  out(['ok'=>true,'code'=>$code]);
case 'messages_list':
  admin($pdo,'users.manage'); out(all($pdo,"SELECT * FROM messages WHERE to_account=? OR from_account=? ORDER BY id DESC LIMIT 100",[(int)($_GET['id']??0),(int)($_GET['id']??0)]));

case 'client_me':
  [$acc,$pm]=auth($pdo);
  $prof=one($pdo,"SELECT * FROM autotrade_profiles WHERE account_id=?",[$acc['id']]);
  $sub=one($pdo,"SELECT * FROM v_active_subscription WHERE account_id=?",[$acc['id']]);
  out(['account'=>['id'=>(int)$acc['id'],'username'=>$acc['username'],'display_name'=>$acc['display_name'],'role'=>((int)$acc['role_id']===1?'Admin':((int)$acc['role_id']===3?'PC trader':'Member'))],
       'permissions'=>$pm,'restrictions'=>(object)restrictions($pdo,(int)$acc['id']),'plan'=>$sub?:null,
       'mode'=>strtoupper((string)(one($pdo,"SELECT `value` FROM settings WHERE `key`='mode'")['value']??'paper')),
       'server_version'=>'','autotrade'=>$prof?:new stdClass(),'strategies'=>allowed_strategies($pdo,(int)$acc['id'])]);
case 'client_orders':
  [$acc,$pm]=auth($pdo); out(all($pdo,"SELECT * FROM orders WHERE account_id=? ORDER BY id DESC LIMIT 300",[$acc['id']]));
case 'client_report_order':
  [$acc,$pm]=auth($pdo); need($pm,'autotrade.mt5_pc');
  q($pdo,"INSERT IGNORE INTO orders (signal_id,account_id,venue,mode,symbol,side,volume,price,status,broker_ref,error) VALUES (?,?, 'mt5_pc_client',?,?,?,?,?,?,?)",
    [(string)($in['signal_id']??''),$acc['id'],(string)($in['mode']??'demo'),(string)($in['symbol']??''),(string)($in['side']??'buy'),(float)($in['volume']??0),$in['price']??null,(string)($in['status']??'accepted'),$in['ref']??null,$in['error']??null]);
  out(['ok'=>true]);
case 'client_save_autotrade':
  [$acc,$pm]=auth($pdo); need($pm,'autotrade.mt5_pc');
  $cap=(float)(restrictions($pdo,(int)$acc['id'])['autotrade_risk_cap_pct']??10);
  $risk=min((float)($in['risk_pct']??1.0),$cap,10.0);
  q($pdo,"INSERT INTO autotrade_profiles (account_id,enabled,risk_pct,max_open_trades,min_score,paused) VALUES (?,?,?,?,?,?) ON DUPLICATE KEY UPDATE enabled=VALUES(enabled),risk_pct=VALUES(risk_pct),max_open_trades=VALUES(max_open_trades),min_score=VALUES(min_score),paused=VALUES(paused)",
    [$acc['id'],(int)!empty($in['enabled']),$risk,(int)($in['max_open_trades']??3),(int)($in['min_score']??60),(int)!empty($in['paused'])]);
  out(['ok'=>true]);
case 'invoices_list':
  admin($pdo,'billing.manage');
  out(all($pdo,"SELECT i.*,a.username,p.name_en AS plan,pm.asset,pm.network,pm.min_confirmations FROM invoices i JOIN accounts a ON a.id=i.account_id JOIN plans p ON p.id=i.plan_id JOIN payment_methods pm ON pm.id=i.method_id ORDER BY i.id DESC"));
case 'dataset_get':
  admin($pdo,'models.manage'); out(one($pdo,"SELECT * FROM datasets WHERE id=?",[(int)($_GET['id']??0)])?:new stdClass);
case 'strategy_has_active_model':
  admin($pdo,'models.manage'); out(one($pdo,"SELECT 1 AS `1` FROM models WHERE strategy_id=? AND status='active' LIMIT 1",[(int)($_GET['id']??0)])?:new stdClass);
case 'code_label':
  admin($pdo,'codes.manage'); out(one($pdo,"SELECT label FROM access_codes WHERE id=?",[(int)($_GET['id']??0)])?:new stdClass);
case 'user_key_count':
  admin($pdo,'users.manage'); out(['n'=>(int)one($pdo,"SELECT COUNT(*) n FROM exchange_connections WHERE account_id=?",[(int)($_GET['id']??0)])['n']]);
case 'user_autotrade':
  admin($pdo,'users.manage'); out(one($pdo,"SELECT * FROM autotrade_profiles WHERE account_id=?",[(int)($_GET['id']??0)])?:new stdClass);
case 'active_sub_count':
  admin($pdo,'billing.manage'); out(['n'=>(int)one($pdo,"SELECT COUNT(DISTINCT account_id) n FROM v_active_subscription")['n']]);
case 'pending_invoice_count':
  admin($pdo,'billing.manage'); out(['n'=>(int)one($pdo,"SELECT COUNT(*) n FROM invoices WHERE status IN ('awaiting','confirming','review','underpaid')")['n']]);
case 'member_count':
  admin($pdo,'billing.manage'); out(['n'=>(int)one($pdo,"SELECT COUNT(*) n FROM accounts a JOIN roles r ON r.id=a.role_id WHERE r.name<>'Admin' AND a.status='active'")['n']]);
case 'expiring_subs':
  admin($pdo,'billing.manage'); $d=(int)($_GET['days']??7);
  out(all($pdo,"SELECT account_id,plan,ends_at FROM v_active_subscription WHERE ends_at<=?",[gmdate('Y-m-d H:i:s',time()+86400*$d)]));
case 'signal_orders':
  [$acc,$pm]=auth($pdo); need($pm,'signals.view'); out(all($pdo,"SELECT venue,status,mode,error FROM orders WHERE signal_id=?",[$_GET['id']??'']));
case 'deliveries_export':
  admin($pdo,'signals.manage'); out(all($pdo,"SELECT d.created_at,s.symbol,s.side,s.score,d.channel,d.status FROM signal_deliveries d JOIN signals s ON s.id=d.signal_id ORDER BY d.id DESC LIMIT 40"));
case 'login_attempts':
  admin($pdo,'users.manage'); out(all($pdo,"SELECT created_at,success FROM login_attempts WHERE username=? ORDER BY id DESC LIMIT 20",[$_GET['username']??'']));
case 'user_subscription':
  admin($pdo,'users.manage'); out(one($pdo,"SELECT * FROM v_active_subscription WHERE account_id=?",[(int)($_GET['id']??0)])?:new stdClass);
case 'user_restrictions':
  admin($pdo,'users.manage'); out((object)restrictions($pdo,(int)($_GET['id']??0)));
case 'plan_strategies':
  auth($pdo); out(array_map(fn($r)=>(int)$r['strategy_id'], all($pdo,"SELECT strategy_id FROM plan_strategies WHERE plan_id=?",[(int)($_GET['id']??0)])));
case 'revenue_30d':
  admin($pdo,'billing.manage'); out(['v'=>(float)one($pdo,"SELECT COALESCE(SUM(amount),0) v FROM invoices WHERE status='paid' AND paid_at>=?",[gmdate('Y-m-d H:i:s',time()-86400*30)])['v']]);
case 'stats_kpis':
  admin($pdo,'models.manage');
  $wr=function($lo,$hi)use($pdo){ $r=one($pdo,"SELECT SUM(status='tp_hit') w, COUNT(*) n FROM signals WHERE status IN ('tp_hit','sl_hit') AND score BETWEEN ? AND ?",[$lo,$hi]); return ($r&&$r['n'])?round(100*$r['w']/$r['n'],1):null; };
  $today=one($pdo,"SELECT COUNT(*) signals FROM signals WHERE published_at>=?",[gmdate('Y-m-d 00:00:00')]);
  $open=one($pdo,"SELECT COUNT(*) n FROM signals WHERE status IN ('waiting_entry','in_trade')");
  $avg=one($pdo,"SELECT AVG(score) v FROM signals WHERE published_at>=?",[gmdate('Y-m-d 00:00:00')]);
  out(['wr80'=>$wr(80,100),'wr_all'=>$wr(1,100),'wr_low'=>$wr(1,39),'signals'=>(int)$today['signals'],'open'=>(int)$open['n'],'avg'=>$avg['v']!==null?round((float)$avg['v'],1):null]);
case 'stats_equity':
  admin($pdo,'models.manage'); $d=(int)($_GET['days']??60);
  out(all($pdo,"SELECT closed_at, result_r FROM signals WHERE status IN ('tp_hit','sl_hit') AND closed_at>=? ORDER BY closed_at",[gmdate('Y-m-d H:i:s',time()-86400*$d)]));
case 'stats_bands':
  admin($pdo,'models.manage');
  out(all($pdo,"SELECT b.`key` AS band, b.low, b.high, ROUND(100*SUM(s.status='tp_hit')/NULLIF(COUNT(s.id),0),1) AS win_rate, COUNT(s.id) AS n FROM score_bands b LEFT JOIN signals s ON s.band=b.`key` AND s.status IN ('tp_hit','sl_hit') GROUP BY b.`key`,b.low,b.high ORDER BY b.low DESC"));

case 'users_kick':
  $adm=admin($pdo,'users.manage'); $id=(int)($in['id']??0); $log=!empty($in['log']);
  q($pdo,"UPDATE sessions SET revoked_at=? WHERE account_id=? AND revoked_at IS NULL",[now(),$id]);
  if($log) audit($pdo,'@'.$adm['username'],'kick (sessions ended)','@'.(one($pdo,"SELECT username FROM accounts WHERE id=?",[$id])['username']??''));
  out(['ok'=>true]);
case 'users_revoke_keys':
  $adm=admin($pdo,'users.manage'); $id=(int)($in['id']??0);
  $st=q($pdo,"DELETE FROM exchange_connections WHERE account_id=?",[$id]);
  $n=$st->rowCount();
  audit($pdo,'@'.$adm['username'],'revoke exchange keys','@'.(one($pdo,"SELECT username FROM accounts WHERE id=?",[$id])['username']??''),$n.' removed');
  out(['ok'=>true,'n'=>$n]);
case 'users_send_message':
  $adm=admin($pdo,'users.manage'); $id=(int)($in['id']??0); $text=(string)($in['text']??'');
  q($pdo,"INSERT INTO messages (from_account,to_account,body_enc) VALUES (?,?,?)",[(int)$adm['id'],$id,$text]);
  audit($pdo,'@'.$adm['username'],'message','@'.(one($pdo,"SELECT username FROM accounts WHERE id=?",[$id])['username']??''));
  out(['ok'=>true]);
case 'users_set_restriction':
  $adm=admin($pdo,'users.manage'); $id=(int)($in['id']??0); $kind=(string)($in['kind']??''); $value=$in['value']??null;
  if(($value===null||$value===''||$value==='0') && $kind!=='signal_delay_s'){
    q($pdo,"DELETE FROM account_restrictions WHERE account_id=? AND kind=?",[$id,$kind]);
  }else{
    q($pdo,"INSERT INTO account_restrictions (account_id,kind,value) VALUES (?,?,?) ON DUPLICATE KEY UPDATE value=VALUES(value)",[$id,$kind,(string)$value]);
  }
  audit($pdo,'@'.$adm['username'],'restriction','@'.(one($pdo,"SELECT username FROM accounts WHERE id=?",[$id])['username']??''),$kind.'='.var_export($value,true));
  out(['ok'=>true]);
case 'users_grant_plan':
  $adm=admin($pdo,'users.manage'); $id=(int)($in['id']??0); $pid=(int)($in['plan_id']??0);
  $days=isset($in['days'])&&$in['days']!==null?(int)$in['days']:null; $source=(string)($in['source']??'admin_grant');
  $p=one($pdo,"SELECT period_days FROM plans WHERE id=?",[$pid]); if(!$p) fail('plan not found',404);
  $d=$days?: (int)$p['period_days'];
  $pdo->beginTransaction();
  try{
    q($pdo,"UPDATE subscriptions SET status='cancelled' WHERE account_id=? AND status='active'",[$id]);
    q($pdo,"INSERT INTO subscriptions (account_id,plan_id,status,starts_at,ends_at,source) VALUES (?,?,'active',?,?,?)",
      [$id,$pid,now(),gmdate('Y-m-d H:i:s',time()+86400*$d),$source]);
    audit($pdo,'@'.$adm['username'],'grant plan','@'.(one($pdo,"SELECT username FROM accounts WHERE id=?",[$id])['username']??''),"plan $pid $d days");
    $pdo->commit();
  }catch(Exception $e){ $pdo->rollBack(); fail('grant plan failed',500); }
  out(['ok'=>true]);
case 'roles_set_permission':
  $adm=admin($pdo,'users.manage'); $rid=(int)($in['role_id']??0); $key=(string)($in['key']??''); $allowed=!empty($in['allowed']);
  $r=one($pdo,"SELECT name FROM roles WHERE id=?",[$rid]); if(!$r) fail('role not found',404);
  if($r['name']==='Admin') fail('Admin always has every permission',409);
  if($allowed) q($pdo,"INSERT INTO role_permissions (role_id,permission_key,allowed) VALUES (?,?,1) ON DUPLICATE KEY UPDATE allowed=1",[$rid,$key]);
  else q($pdo,"DELETE FROM role_permissions WHERE role_id=? AND permission_key=?",[$rid,$key]);
  audit($pdo,'@'.$adm['username'],'role permission',$r['name'],$key.'='.intval($allowed));
  out(['ok'=>true]);
case 'roles_create':
  $adm=admin($pdo,'users.manage'); $name=trim((string)($in['name']??''));
  if($name==='') fail('name required',400);
  q($pdo,"INSERT INTO roles (name) VALUES (?)",[$name]);
  $id=(int)$pdo->lastInsertId();
  audit($pdo,'@'.$adm['username'],'create role',$name);
  out(['ok'=>true,'id'=>$id]);
case 'plans_save':
  $adm=admin($pdo,'billing.manage'); $pid=(int)($in['id']??0);
  $allowed=['name_en','name_fa','price','currency','period_days','seats','available','available_from','available_until','f_mobile_signals','f_crypto_autotrade','f_pc_mt5_autotrade','f_arbitrage','max_exchanges','max_devices','desc_en','desc_fa'];
  $data=[]; foreach($allowed as $k){ if(array_key_exists($k,$in)) $data[$k]=$in[$k]; }
  $pdo->beginTransaction();
  try{
    if($data){ $set=[];$args=[]; foreach($data as $k=>$v){ $set[]="`$k`=?"; $args[]=$v; } $args[]=now();$args[]=$pid;
      q($pdo,"UPDATE plans SET ".implode(',',$set).",updated_at=? WHERE id=?",$args); }
    if(array_key_exists('strategy_ids',$in)){
      q($pdo,"DELETE FROM plan_strategies WHERE plan_id=?",[$pid]);
      foreach((array)$in['strategy_ids'] as $sid) q($pdo,"INSERT INTO plan_strategies (plan_id,strategy_id) VALUES (?,?)",[$pid,(int)$sid]);
    }
    audit($pdo,'@'.$adm['username'],'edit plan',(string)$pid,($data['name_en']??'').' '.($data['price']??'').' '.($data['currency']??''));
    $pdo->commit();
  }catch(Exception $e){ $pdo->rollBack(); fail('save plan failed',500); }
  out(['ok'=>true]);
case 'payment_methods_save':
  $adm=admin($pdo,'billing.manage'); $mid=(int)($in['id']??0);
  q($pdo,"UPDATE payment_methods SET enabled=?,address=?,min_confirmations=? WHERE id=?",
    [!empty($in['enabled'])?1:0, trim((string)($in['address']??''))!==''?trim((string)$in['address']):null, (int)($in['min_conf']??20), $mid]);
  audit($pdo,'@'.$adm['username'],'payment method',(string)$mid,'enabled='.intval(!empty($in['enabled'])));
  out(['ok'=>true]);
case 'invoices_action':
  $adm=admin($pdo,'billing.manage'); $ref=(string)($in['ref']??''); $action=(string)($in['action']??''); $tx=$in['tx']??null;
  $map=['paid'=>'paid','cancel'=>'cancelled','review'=>'review'];
  if(!isset($map[$action])) fail('unknown action',400);
  $st=$map[$action];
  $inv=one($pdo,"SELECT id FROM invoices WHERE ref=?",[$ref]); if(!$inv) fail('invoice not found',404);
  $pdo->beginTransaction();
  try{
    if($tx) q($pdo,"UPDATE invoices SET tx_hash=? WHERE ref=?",[$tx,$ref]);
    q($pdo,"UPDATE invoices SET status=? WHERE ref=?",[$st,$ref]);
    q($pdo,"INSERT INTO payment_events (invoice_id,kind,detail) VALUES (?,?,?)",[(int)$inv['id'],'manual_'.$st,$tx]);
    audit($pdo,'@'.$adm['username'],'invoice '.$st,$ref);
    $pdo->commit();
  }catch(Exception $e){ $pdo->rollBack(); fail('invoice action failed',500); }
  out(['ok'=>true]);
case 'invoices_expire':
  admin($pdo,'billing.manage');
  $st=q($pdo,"UPDATE invoices SET status='expired' WHERE status='awaiting' AND expires_at<?",[now()]);
  out(['ok'=>true,'n'=>$st->rowCount()]);
case 'exchanges_save':
  $adm=admin($pdo,'billing.manage'); $eid=(int)($in['id']??0);
  $allowed=['enabled','adapter_status','docs_link','guide_en','guide_fa','passphrase_required','docs'];
  $kw=[]; foreach($allowed as $k){ if(array_key_exists($k,$in)) $kw[$k]=$in[$k]; }
  if(!empty($kw['enabled'])){
    $cur=one($pdo,"SELECT adapter_status FROM exchanges WHERE id=?",[$eid]);
    if(!$cur||$cur['adapter_status']!=='ready') fail('Only exchanges whose adapter status is Ready can be enabled',409);
  }
  if($kw){ $set=[];$args=[]; foreach($kw as $k=>$v){ $set[]="`$k`=?"; $args[]=$v; } $args[]=$eid;
    q($pdo,"UPDATE exchanges SET ".implode(',',$set)." WHERE id=?",$args); }
  audit($pdo,'@'.$adm['username'],'edit exchange',(string)$eid,implode(',',array_keys($kw)));
  out(['ok'=>true]);
case 'exchanges_add':
  $adm=admin($pdo,'billing.manage'); $name=trim((string)($in['name']??'')); $markets=(string)($in['markets']??'');
  q($pdo,"INSERT INTO exchanges (name,markets) VALUES (?,?)",[$name,$markets]);
  $id=(int)$pdo->lastInsertId();
  audit($pdo,'@'.$adm['username'],'add exchange',$name);
  out(['ok'=>true,'id'=>$id]);
case 'announcements_publish':
  $adm=admin($pdo,'system.content');
  q($pdo,"INSERT INTO announcements (kind,title_en,title_fa,body_en,body_fa,audience,send_push,pinned,expires_at) VALUES (?,?,?,?,?,?,?,?,?)",
    [(string)($in['kind']??'news'),(string)($in['title_en']??''),(string)($in['title_fa']??'')!==''?(string)$in['title_fa']:null,
     (string)($in['body_en']??''),(string)($in['body_fa']??'')!==''?(string)$in['body_fa']:null,
     (string)($in['audience']??'all'),!empty($in['push'])?1:0,!empty($in['pinned'])?1:0,(string)($in['expires']??'')!==''?(string)$in['expires']:null]);
  $id=(int)$pdo->lastInsertId();
  audit($pdo,'@'.$adm['username'],'publish news',(string)($in['title_en']??''));
  out(['ok'=>true,'id'=>$id]);
default:
  fail('unknown action',404);
}