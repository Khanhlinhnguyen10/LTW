<?php

/**
 * Bộ kiểm thử tự động nền tảng Tuần 2 của phân hệ Accounting (TV1 – Leader).
 * Chạy toàn bộ bên trong DB::beginTransaction() / rollBack() để không làm thay đổi dữ liệu thật.
 *
 * Lệnh chạy trong Docker:
 *   docker compose --profile mysql exec -T app php Modules/Accounting/Tests/verify_week2_core.php
 */

require __DIR__.'/../../../vendor/autoload.php';
$app = require __DIR__.'/../../../bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

use App\Models\User;
use Illuminate\Auth\Access\AuthorizationException;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;
use Illuminate\Validation\ValidationException;
use Modules\Accounting\Models\Account;
use Modules\Accounting\Models\AuditLog;
use Modules\Accounting\Models\PeriodSnapshot;
use Modules\Accounting\Services\AccountingAuthorizationService;
use Modules\Accounting\Services\MasterDataService;

$passed = 0;
$failed = 0;

function assertCheck(bool $condition, string $label): void
{
    global $passed, $failed;
    if ($condition) {
        $passed++;
        echo "[PASS] {$label}\n";
    } else {
        $failed++;
        echo "[FAIL] {$label}\n";
    }
}

DB::beginTransaction();

try {
    // 1. Kiểm tra đủ 6 bảng lõi acc_*
    foreach (['acc_entities', 'acc_accounts', 'acc_periods', 'acc_period_snapshots', 'acc_audit_logs', 'acc_ai_predictions'] as $table) {
        assertCheck(Schema::hasTable($table), "Bảng lõi tồn tại: {$table}");
    }

    // 2. Kiểm tra cấu hình G0
    assertCheck(config('accounting_options.default_currency') === 'VND', 'Config default_currency = VND');
    assertCheck((int) config('accounting_options.default_tax_rate_bps') === 1000, 'Config default_tax_rate_bps = 1000 (10%)');
    assertCheck(config('accounting_options.balance_tolerance') === '0.00', 'Config balance_tolerance = 0.00');

    // 3. Tạo 3 tài khoản tạm cho 3 vai trò (sẽ rollback sạch cuối script)
    $ktv = User::create(['name' => 'Test KTV', 'email' => 'verify.ktv@erp.invalid', 'password' => 'secret123', 'is_super_admin' => false]);
    $ktv->assignRole('Kế toán viên');

    $ktt = User::create(['name' => 'Test KTT', 'email' => 'verify.ktt@erp.invalid', 'password' => 'secret123', 'is_super_admin' => false]);
    $ktt->assignRole('Kế toán trưởng');

    $ksv = User::create(['name' => 'Test KSV', 'email' => 'verify.ksv@erp.invalid', 'password' => 'secret123', 'is_super_admin' => false]);
    $ksv->assignRole('Kiểm soát viên');

    $auth = app(AccountingAuthorizationService::class);
    $master = app(MasterDataService::class);

    // 4. Kiểm tra ma trận phân quyền 3 vai trò + tách lập/duyệt + hạn mức
    assertCheck($auth->canCreateOrEditDraft($ktv) === true, 'Kế toán viên được lập bản nháp');
    assertCheck($auth->canApproveAndPost($ktv, 999999) === false, 'Kế toán viên KHÔNG được duyệt ghi sổ');
    assertCheck($auth->canManageMasterData($ktv) === false, 'Kế toán viên KHÔNG được sửa danh mục lõi');
    assertCheck($auth->canApproveAndPost($ktt, $ktv->id) === true, 'Kế toán trưởng được duyệt hồ sơ của người khác');
    assertCheck($auth->canApproveAndPost($ktt, $ktt->id) === false, 'Chặn Kế toán trưởng tự duyệt hồ sơ của chính mình');
    assertCheck($auth->canApprovePayment($ktt, '100000000.00', $ktv->id) === true, 'Duyệt chi trong hạn mức 100.000.000 VND');
    assertCheck($auth->canApprovePayment($ktt, '100000000.01', $ktv->id) === false, 'Chặn duyệt chi vượt hạn mức 100.000.000,01 VND');
    assertCheck($auth->canViewRecords($ksv) === true, 'Kiểm soát viên được đọc dữ liệu');
    assertCheck($auth->canCreateOrEditDraft($ksv) === false && $auth->canManageMasterData($ksv) === false, 'Kiểm soát viên bị chặn mọi thao tác ghi');

    // 5. Kiểm tra chặn KTV / KSV tạo đơn vị qua MasterDataService (403 server-side)
    $blockedKsv = false;
    try {
        $master->createEntity(['code' => 'UNAUTH-01', 'name' => 'Không được phép'], $ksv);
    } catch (AuthorizationException) {
        $blockedKsv = true;
    }
    assertCheck($blockedKsv, 'MasterDataService chặn Kiểm soát viên tạo đơn vị (AuthorizationException)');

    // 6. Kế toán trưởng tạo Đơn vị + Tài khoản + Kỳ thành công và sinh AuditLog
    $entity = $master->createEntity(['code' => 'TEST-W2', 'name' => 'Đơn vị kiểm thử Tuần 2'], $ktt);
    $account = $master->createAccount([
        'entity_id' => $entity->id,
        'code' => '156',
        'name' => 'Hàng hóa',
        'account_type' => Account::TYPE_ASSET,
    ], $ktt);
    $period = $master->createPeriod([
        'entity_id' => $entity->id,
        'code' => '2027-01',
        'start_date' => '2027-01-01',
        'end_date' => '2027-01-31',
    ], $ktt);

    $auditCount = AuditLog::where('entity_id', $entity->id)->count();
    assertCheck($auditCount === 3, 'Tạo Đơn vị + Tài khoản + Kỳ sinh đủ 3 bản ghi acc_audit_logs');

    // 7. Kiểm tra chặn kỳ kế toán chồng lấn ngày trong cùng đơn vị
    $overlapBlocked = false;
    try {
        $master->createPeriod([
            'entity_id' => $entity->id,
            'code' => '2027-01B',
            'start_date' => '2027-01-15',
            'end_date' => '2027-02-15',
        ], $ktt);
    } catch (ValidationException) {
        $overlapBlocked = true;
    }
    assertCheck($overlapBlocked, 'Chặn tạo kỳ kế toán có khoảng ngày chồng lấn trong cùng đơn vị');

    // 8. Kiểm tra bất biến (append-only) của AuditLog và PeriodSnapshot
    $auditImmutable = false;
    try {
        $firstLog = AuditLog::where('entity_id', $entity->id)->firstOrFail();
        $firstLog->update(['reason' => 'Cố tình sửa log']);
    } catch (LogicException) {
        $auditImmutable = true;
    }
    assertCheck($auditImmutable, 'AuditLog bất biến: chặn sửa trực tiếp bằng LogicException');

    $snapshot = PeriodSnapshot::create([
        'period_id' => $period->id,
        'snapshot_version' => 1,
        'summary_payload' => ['total_debit' => '0.00', 'total_credit' => '0.00'],
        'checksum_sha256' => hash('sha256', 'test-snapshot'),
        'created_by' => $ktt->id,
        'created_at' => now(),
    ]);
    $snapshotImmutable = false;
    try {
        $snapshot->delete();
    } catch (LogicException) {
        $snapshotImmutable = true;
    }
    assertCheck($snapshotImmutable, 'PeriodSnapshot bất biến: chặn xóa trực tiếp bằng LogicException');
} finally {
    DB::rollBack();
}

echo "\nTong ket verify_week2_core: PASS={$passed}, FAIL={$failed}\n";
exit($failed > 0 ? 1 : 0);
