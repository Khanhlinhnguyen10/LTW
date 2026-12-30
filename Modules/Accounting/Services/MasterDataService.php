<?php

namespace Modules\Accounting\Services;

use App\Models\User;
use Illuminate\Support\Facades\DB;
use Illuminate\Validation\ValidationException;
use Modules\Accounting\Models\Account;
use Modules\Accounting\Models\AccountingEntity;
use Modules\Accounting\Models\AccountingPeriod;

class MasterDataService
{
    public function __construct(
        private readonly AccountingAuthorizationService $auth,
        private readonly AuditLogService $audit,
    ) {}

    public function createEntity(array $data, User $actor): AccountingEntity
    {
        $this->auth->authorizeOrFail(
            $this->auth->canManageMasterData($actor),
            'Chỉ Kế toán trưởng mới có quyền tạo đơn vị kế toán mới.'
        );

        return DB::transaction(function () use ($data, $actor): AccountingEntity {
            $entity = AccountingEntity::create([
                'code' => strtoupper(trim($data['code'])),
                'name' => trim($data['name']),
                'base_currency' => strtoupper(trim($data['base_currency'] ?? config('accounting_options.default_currency', 'VND'))),
                'timezone' => trim($data['timezone'] ?? config('accounting_options.timezone', 'Asia/Ho_Chi_Minh')),
                'is_active' => true,
            ]);

            $this->audit->record(
                entityId: $entity->id,
                auditable: $entity,
                auditableId: $entity->id,
                action: 'entity.created',
                beforeState: null,
                afterState: $entity->only(['code', 'name', 'base_currency', 'timezone', 'is_active']),
                actorId: $actor->id,
                reason: $data['reason'] ?? 'Khởi tạo đơn vị kế toán mới',
            );

            return $entity;
        });
    }

    public function createAccount(array $data, User $actor): Account
    {
        $this->auth->authorizeOrFail(
            $this->auth->canManageMasterData($actor),
            'Chỉ Kế toán trưởng mới có quyền thêm tài khoản kế toán.'
        );

        $entityId = (int) $data['entity_id'];
        $parentId = isset($data['parent_id']) && $data['parent_id'] !== '' ? (int) $data['parent_id'] : null;

        if ($parentId !== null) {
            $parentExists = Account::query()
                ->where('id', $parentId)
                ->where('entity_id', $entityId)
                ->exists();

            if (! $parentExists) {
                throw ValidationException::withMessages([
                    'parent_id' => 'Tài khoản cha không tồn tại trong cùng đơn vị kế toán.',
                ]);
            }
        }

        return DB::transaction(function () use ($data, $actor, $entityId, $parentId): Account {
            $account = Account::create([
                'entity_id' => $entityId,
                'code' => strtoupper(trim($data['code'])),
                'name' => trim($data['name']),
                'account_type' => $data['account_type'],
                'parent_id' => $parentId,
                'is_postable' => (bool) ($data['is_postable'] ?? true),
                'is_active' => true,
            ]);

            $this->audit->record(
                entityId: $entityId,
                auditable: $account,
                auditableId: $account->id,
                action: 'account.created',
                beforeState: null,
                afterState: $account->only(['code', 'name', 'account_type', 'is_postable', 'is_active']),
                actorId: $actor->id,
                reason: $data['reason'] ?? 'Thêm tài khoản vào danh mục TT200',
            );

            return $account;
        });
    }

    public function createPeriod(array $data, User $actor): AccountingPeriod
    {
        $this->auth->authorizeOrFail(
            $this->auth->canManageMasterData($actor),
            'Chỉ Kế toán trưởng mới có quyền mở kỳ kế toán mới.'
        );

        $entityId = (int) $data['entity_id'];
        $startDate = (string) $data['start_date'];
        $endDate = (string) $data['end_date'];

        // Chặn chồng lấn khoảng ngày trong cùng đơn vị kế toán (CORE_ERD.md)
        $hasOverlap = AccountingPeriod::query()
            ->where('entity_id', $entityId)
            ->where('start_date', '<=', $endDate)
            ->where('end_date', '>=', $startDate)
            ->exists();

        if ($hasOverlap) {
            throw ValidationException::withMessages([
                'start_date' => 'Khoảng ngày của kỳ kế toán bị chồng lấn với một kỳ đã tồn tại trong cùng đơn vị.',
            ]);
        }

        return DB::transaction(function () use ($data, $actor, $entityId, $startDate, $endDate): AccountingPeriod {
            $period = AccountingPeriod::create([
                'entity_id' => $entityId,
                'code' => strtoupper(trim($data['code'])),
                'start_date' => $startDate,
                'end_date' => $endDate,
                'status' => AccountingPeriod::STATUS_OPEN,
                'version' => 1,
            ]);

            $this->audit->record(
                entityId: $entityId,
                auditable: $period,
                auditableId: $period->id,
                action: 'period.created',
                beforeState: null,
                afterState: $period->only(['code', 'start_date', 'end_date', 'status', 'version']),
                actorId: $actor->id,
                reason: $data['reason'] ?? 'Tạo kỳ kế toán mới',
            );

            return $period;
        });
    }
}
