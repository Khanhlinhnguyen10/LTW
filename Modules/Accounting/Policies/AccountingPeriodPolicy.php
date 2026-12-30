<?php

namespace Modules\Accounting\Policies;

use App\Models\User;
use Modules\Accounting\Models\AccountingPeriod;
use Modules\Accounting\Services\AccountingAuthorizationService;

class AccountingPeriodPolicy
{
    public function __construct(
        private readonly AccountingAuthorizationService $auth
    ) {}

    public function viewAny(User $user): bool
    {
        return $this->auth->canViewRecords($user);
    }

    public function view(User $user, AccountingPeriod $period): bool
    {
        return $this->auth->canViewRecords($user);
    }

    public function close(User $user, AccountingPeriod $period): bool
    {
        return ! $period->isClosed() && $this->auth->canCloseOrReopenPeriod($user);
    }

    public function reopen(User $user, AccountingPeriod $period): bool
    {
        return $period->isClosed() && $this->auth->canCloseOrReopenPeriod($user);
    }
}
