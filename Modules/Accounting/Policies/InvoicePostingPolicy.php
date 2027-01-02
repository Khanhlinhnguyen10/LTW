<?php

namespace Modules\Accounting\Policies;

use App\Models\User;
use Modules\Accounting\Models\InvoicePosting;
use Modules\Accounting\Services\AccountingAuthorizationService;

class InvoicePostingPolicy
{
    public function __construct(
        private readonly AccountingAuthorizationService $auth
    ) {}

    public function viewAny(User $user): bool
    {
        return $this->auth->canViewRecords($user);
    }

    public function view(User $user, InvoicePosting $invoicePosting): bool
    {
        return $this->auth->canViewRecords($user);
    }

    public function create(User $user): bool
    {
        return $this->auth->canCreateOrEditDraft($user);
    }

    public function mapAccounts(User $user, InvoicePosting $invoicePosting): bool
    {
        return ! $invoicePosting->isPosted() && $this->auth->canCreateOrEditDraft($user);
    }

    public function post(User $user, InvoicePosting $invoicePosting): bool
    {
        return $invoicePosting->status === InvoicePosting::STATUS_READY_TO_POST
            && $this->auth->canApproveAndPost($user, (int) $invoicePosting->created_by);
    }
}
