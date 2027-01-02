<?php

namespace Modules\Accounting\Services;

use App\Models\User;
use Illuminate\Contracts\Pagination\LengthAwarePaginator;
use LogicException;
use Modules\Accounting\Models\InvoicePosting;

/**
 * Khung Service cho ACC-MF-02 (Ghi nhận công nợ từ hóa đơn) — Tuần 2.
 * Logic sâu về chống trùng nguồn-phiên bản, gán sơ đồ tài khoản và ghi sổ nguyên tử
 * tạo acc_journal_entries + acc_open_items sẽ hoàn thiện ở Tuần 3.
 */
class InvoicePostingService
{
    public function __construct(
        private readonly AccountingAuthorizationService $auth,
        private readonly AuditLogService $audit,
    ) {}

    public function paginateForUser(User $user, array $filters = []): LengthAwarePaginator
    {
        $this->auth->authorizeOrFail($this->auth->canViewRecords($user));

        $entityId = ! empty($filters['entity_id']) ? (int) $filters['entity_id'] : null;
        $invoiceType = trim((string) ($filters['invoice_type'] ?? ''));
        $status = trim((string) ($filters['status'] ?? ''));

        return InvoicePosting::query()
            ->with(['entity:id,code,name', 'period:id,code,status', 'journalEntry:id,entry_number', 'openItem:id,status,remaining_amount'])
            ->when($entityId, fn ($q) => $q->where('entity_id', $entityId))
            ->when($invoiceType !== '' && in_array($invoiceType, InvoicePosting::ALLOWED_TYPES, true), fn ($q) => $q->where('invoice_type', $invoiceType))
            ->when($status !== '' && in_array($status, InvoicePosting::ALLOWED_STATUSES, true), fn ($q) => $q->where('status', $status))
            ->latest('id')
            ->paginate(20)
            ->withQueryString();
    }

    /**
     * @todo Tuần 3: Hoàn thiện tiếp nhận hóa đơn chống trùng (ACC-AC-02) và treo pending_mapping khi thiếu tài khoản.
     */
    public function intake(User $user, array $data): InvoicePosting
    {
        $this->auth->authorizeOrFail($this->auth->canCreateOrEditDraft($user));

        throw new LogicException('Chức năng tiếp nhận hạch toán hóa đơn sẽ được hoàn thiện ở Tuần 3.');
    }

    /**
     * @todo Tuần 3: Hoàn thiện cập nhật sơ đồ tài khoản với optimistic locking.
     */
    public function updateMapping(User $user, InvoicePosting $posting, array $data): InvoicePosting
    {
        $this->auth->authorizeOrFail($this->auth->canCreateOrEditDraft($user));

        throw new LogicException('Chức năng gán tài khoản hóa đơn sẽ được hoàn thiện ở Tuần 3.');
    }

    /**
     * @todo Tuần 3: Hoàn thiện duyệt ghi sổ sinh bút toán và tạo khoản công nợ mở.
     */
    public function post(User $user, InvoicePosting $posting, int $expectedVersion): InvoicePosting
    {
        $this->auth->authorizeOrFail($this->auth->canApproveAndPost($user, (int) $posting->created_by));

        throw new LogicException('Chức năng duyệt ghi sổ công nợ hóa đơn sẽ được hoàn thiện ở Tuần 3.');
    }
}
