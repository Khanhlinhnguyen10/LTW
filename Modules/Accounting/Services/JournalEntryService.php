<?php

namespace Modules\Accounting\Services;

use App\Models\User;
use Illuminate\Contracts\Pagination\LengthAwarePaginator;
use LogicException;
use Modules\Accounting\Models\JournalEntry;

/**
 * Khung Service cho ACC-MF-01 (Bút toán thủ công và phê duyệt) — Tuần 2.
 * Logic sâu về DB::transaction(), optimistic locking (version), idempotency_key
 * và kiểm tra cân đối Nợ/Có theo tolerance sẽ hoàn thiện ở Tuần 3.
 */
class JournalEntryService
{
    public function __construct(
        private readonly AccountingAuthorizationService $auth,
        private readonly AuditLogService $audit,
    ) {}

    public function paginateForUser(User $user, array $filters = []): LengthAwarePaginator
    {
        $this->auth->authorizeOrFail($this->auth->canViewRecords($user));

        $entityId = ! empty($filters['entity_id']) ? (int) $filters['entity_id'] : null;
        $periodId = ! empty($filters['period_id']) ? (int) $filters['period_id'] : null;
        $status = trim((string) ($filters['status'] ?? ''));
        $search = trim((string) ($filters['q'] ?? ''));

        return JournalEntry::query()
            ->with(['entity:id,code,name', 'period:id,code,status', 'lines'])
            ->when($entityId, fn ($q) => $q->where('entity_id', $entityId))
            ->when($periodId, fn ($q) => $q->where('period_id', $periodId))
            ->when($status !== '' && in_array($status, JournalEntry::ALLOWED_STATUSES, true), fn ($q) => $q->where('status', $status))
            ->when($search !== '', fn ($q) => $q->where(function ($sub) use ($search) {
                $sub->where('entry_number', 'like', "%{$search}%")
                    ->orWhere('source_id', 'like', "%{$search}%")
                    ->orWhere('description', 'like', "%{$search}%");
            }))
            ->latest('id')
            ->paginate(20)
            ->withQueryString();
    }

    /**
     * @todo Tuần 3: Hoàn thiện tạo nháp idempotent và ghi acc_audit_logs.
     */
    public function createDraft(User $user, array $data): JournalEntry
    {
        $this->auth->authorizeOrFail($this->auth->canCreateOrEditDraft($user));

        throw new LogicException('Chức năng lập bút toán nháp sẽ được hoàn thiện logic chi tiết ở Tuần 3.');
    }

    /**
     * @todo Tuần 3: Hoàn thiện kiểm tra cân đối Nợ/Có và gửi duyệt.
     */
    public function submit(User $user, JournalEntry $entry, int $expectedVersion): JournalEntry
    {
        $this->auth->authorizeOrFail($this->auth->canCreateOrEditDraft($user));

        throw new LogicException('Chức năng gửi duyệt bút toán sẽ được hoàn thiện ở Tuần 3.');
    }

    /**
     * @todo Tuần 3: Hoàn thiện duyệt ghi sổ trong DB::transaction(), tách lập-duyệt và cấp entry_number.
     */
    public function approve(User $user, JournalEntry $entry, int $expectedVersion): JournalEntry
    {
        $this->auth->authorizeOrFail($this->auth->canApproveAndPost($user, (int) $entry->created_by));

        throw new LogicException('Chức năng duyệt ghi sổ bút toán sẽ được hoàn thiện ở Tuần 3.');
    }
}
