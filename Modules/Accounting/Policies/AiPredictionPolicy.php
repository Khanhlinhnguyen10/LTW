<?php

namespace Modules\Accounting\Policies;

use App\Models\User;
use Modules\Accounting\Models\AiPrediction;
use Modules\Accounting\Services\AccountingAuthorizationService;

class AiPredictionPolicy
{
    public function __construct(
        private readonly AccountingAuthorizationService $auth
    ) {}

    public function view(User $user, AiPrediction $prediction): bool
    {
        return $this->auth->canViewRecords($user);
    }

    public function create(User $user, string $taskCode): bool
    {
        return $this->auth->canRequestAiPrediction($user, $taskCode);
    }

    public function review(User $user, AiPrediction $prediction): bool
    {
        if ($prediction->status !== AiPrediction::STATUS_PROPOSED) {
            return false;
        }

        return $this->auth->canReviewAiPrediction($user, $prediction->task_code);
    }
}
