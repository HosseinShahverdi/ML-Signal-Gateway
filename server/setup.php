<?php
declare(strict_types=1);
$DB_HOST='localhost'; $DB_NAME='CPANEL_DB_NAME'; $DB_USER='CPANEL_DB_USER'; $DB_PASS='CPANEL_DB_PASS';
$pdo=new PDO("mysql:host=$DB_HOST;dbname=$DB_NAME;charset=utf8mb4",$DB_USER,$DB_PASS,[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC]);
$pdo->exec("SET time_zone='+00:00'");
$exists=$pdo->query("SELECT COUNT(*) c FROM accounts a JOIN roles r ON r.id=a.role_id WHERE r.name='Admin' AND a.status='active'")->fetch()['c'];
if($exists>0){http_response_code(409);exit('An active admin already exists. Delete setup.php now.');}
$msg='';
if($_SERVER['REQUEST_METHOD']==='POST'){
  $u=trim($_POST['username']??'');$p=$_POST['password']??'';
  if(!preg_match('/^[A-Za-z0-9_.]{3,}$/',$u))$msg='Username: letters, digits, _ and . only (3+).';
  elseif(strlen($p)<8)$msg='Password must be at least 8 characters.';
  else{
    $hash=password_hash($p,PASSWORD_ARGON2ID);
    $st=$pdo->prepare("INSERT INTO accounts (username,display_name,password_hash,role_id,status,must_change_password) VALUES (?,?,?,1,'active',1)");
    $st->execute([$u,$u,$hash]);$id=(int)$pdo->lastInsertId();
    $pdo->prepare("INSERT INTO account_settings (account_id) VALUES (?)")->execute([$id]);
    $pdo->prepare("INSERT INTO audit_log (actor,action,detail) VALUES ('system','bootstrap_admin',?)")->execute(["@$u"]);
    exit('Admin @'.$u.' created. Change password at first sign-in. NOW DELETE setup.php.');
  }
}
?>
<!doctype html><meta charset="utf-8"><title>PSB setup</title>
<h2>PSB - create first admin</h2>
<?php if($msg)echo '<p style="color:red">'.htmlspecialchars($msg).'</p>';?>
<form method="post"><p>Username <input name="username" required></p><p>Password <input name="password" type="password" required></p><button>Create admin</button></form>
<p>After submitting, DELETE setup.php from the server.</p>
Explain