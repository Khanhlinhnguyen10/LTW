<?php

namespace Modules\Accounting\Services;

use App\Models\User;
use Illuminate\Contracts\Pagination\LengthAwarePaginator;
use LogicException;
use Modules\Accounting\Models\OpenItem;

/**
 * Khung Service cho Sổ công nợ mở AR/AP (ACC-MF-02) — Tuần 2.
 * Hợp đồng phân bổ có khóa dòng (lockAndAllocate) phục vụ TV3 (ACC-MF-03) sẽ hoàn thiện ở Tuần 3.
 */
class OpenItemService
{
    public function __construct(
        private readonly AccountingAuthorizationService $auth,
        private readonly AuditLogService $audit,
    ) {}

    public function paginateForUser(User $user, array $filters = []): LengthAwarePaginator
    {
        $this->auth->authorizeOrFail($this->auth->canViewRecords($user));

        $entityId = ! empty($filters['entity_id']) ? (int) $filters['entity_id'] : null;
        $itemType = trim((string) ($filters['item_type'] ?? ''));
        $status = trim((string) ($filters['status'] ?? ''));
        $partner = trim((string) ($filters['partner_ref'] ?? ''));

        return OpenItem::query()
            ->with(['entity:id,code,name', 'invoicePosting:id,source_id,source_version', 'journalEntry:id,entry_number'])
            ->when($entityId, fn ($q) => $q->where('entity_id', $entityId))
            ->when($itemType !== '' && in_array($itemType, OpenItem::ALLOWED_TYPES, true), fn ($q) => $q->where('item_type', $itemType))
            ->when($status !== '' && in_array($status, OpenItem::ALLOWED_STATUSES, true), fn ($q) => $q->where('status', $status))
            ->when($partner !== '', fn ($q) => $q->where('partner_ref', 'like', "%{$partner}%"))
            ->orderBy('due_date')
            ->latest('id')
            ->paginate(20)
            ->withQueryString();
    }

    /**
     * @todo Tuần 3: Khóa dòng + kiểm tra version + trừ remaining_amount bằng bcsub (phục vụ TV3 ACC-MF-03).
     */
    public function lockAndAllocate(
        int $openItemId,
        int $expectedVersion,
        string $amountDecimal,
        int $actorId,
        ?string $reason = null,
    ): OpenItem {
        throw new LogicException('Hàm phân bổ công nợ sẽ được hoàn thiện chi tiết ở Tuần 3.');
    }
}
