<?php

namespace Modules\Accounting\Policies;

use App\Models\User;
use Modules\Accounting\Models\JournalEntry;
use Modules\Accounting\Services\AccountingAuthorizationService;

class JournalEntryPolicy
{
    public function __construct(
        private readonly AccountingAuthorizationService $auth
    ) {}

    public function viewAny(User $user): bool
    {
        return $this->auth->canViewRecords($user);
    }

    public function view(User $user, JournalEntry $journalEntry): bool
    {
        return $this->auth->canViewRecords($user);
    }

    public function create(User $user): bool
    {
        return $this->auth->canCreateOrEditDraft($user);
    }

    public function update(User $user, JournalEntry $journalEntry): bool
    {
        return $journalEntry->isDraft() && $this->auth->canCreateOrEditDraft($user);
    }

    public function submit(User $user, JournalEntry $journalEntry): bool
    {
        return $journalEntry->isDraft() && $this->auth->canCreateOrEditDraft($user);
    }

    public function approve(User $user, JournalEntry $journalEntry): bool
    {
        return $journalEntry->isPendingApproval()
            && $this->auth->canApproveAndPost($user, (int) $journalEntry->created_by);
    }

    public function reject(User $user, JournalEntry $journalEntry): bool
    {
        return $journalEntry->isPendingApproval()
            && $this->auth->canApproveAndPost($user, (int) $journalEntry->created_by);
    }

    public function adjust(User $user, JournalEntry $journalEntry): bool
    {
        return $journalEntry->isPosted() && $this->auth->canCreateOrEditDraft($user);
    }
}
