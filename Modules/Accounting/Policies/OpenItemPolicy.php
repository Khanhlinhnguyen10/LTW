<?php

namespace Modules\Accounting\Policies;

use App\Models\User;
use Modules\Accounting\Models\OpenItem;
use Modules\Accounting\Services\AccountingAuthorizationService;

class OpenItemPolicy
{
    public function __construct(
        private readonly AccountingAuthorizationService $auth
    ) {}

    public function viewAny(User $user): bool
    {
        return $this->auth->canViewRecords($user);
    }

    public function view(User $user, OpenItem $openItem): bool
    {
        return $this->auth->canViewRecords($user);
    }
}
