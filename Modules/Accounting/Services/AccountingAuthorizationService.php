<?php

namespace Modules\Accounting\Services;

use App\Models\User;
use Illuminate\Auth\Access\AuthorizationException;
use Modules\Accounting\Models\AiPrediction;

/**
 * Dịch vụ kiểm tra phân quyền tập trung phía máy chủ cho phân hệ Accounting.
 * Áp dụng cho cả 3 vai trò: Kế toán viên, Kế toán trưởng, Kiểm soát viên.
 * Tham số chính sách (tách lập-duyệt, hạn mức duyệt chi) đọc từ Config/options.php.
 */
class AccountingAuthorizationService
{
    public const ROLE_ACCOUNTANT = 'Kế toán viên';
    public const ROLE_CHIEF_ACCOUNTANT = 'Kế toán trưởng';
    public const ROLE_CONTROLLER = 'Kiểm soát viên';

    public const ALL_ROLES = [
        self::ROLE_ACCOUNTANT,
        self::ROLE_CHIEF_ACCOUNTANT,
        self::ROLE_CONTROLLER,
    ];

    public function canAccessModule(User $user): bool
    {
        return $user->can('access Accounting');
    }

    public function canViewRecords(User $user): bool
    {
        if (! $this->canAccessModule($user)) {
            return false;
        }

        return $user->hasAnyRole(self::ALL_ROLES) || (bool) $user->is_super_admin;
    }

    public function canCreateOrEditDraft(User $user): bool
    {
        if (! $this->canAccessModule($user)) {
            return false;
        }

        if ($this->isReadOnlyController($user)) {
            return false;
        }

        return $user->hasAnyRole([self::ROLE_ACCOUNTANT, self::ROLE_CHIEF_ACCOUNTANT])
            || (bool) $user->is_super_admin;
    }

    public function canApproveAndPost(User $user, ?int $createdByUserId = null): bool
    {
        if (! $this->canAccessModule($user) || $this->isReadOnlyController($user)) {
            return false;
        }

        if ($this->violatesMakerChecker($user, $createdByUserId)) {
            return false;
        }

        return $user->hasRole(self::ROLE_CHIEF_ACCOUNTANT) || (bool) $user->is_super_admin;
    }

    public function canApprovePayment(User $user, string $amountDecimal, ?int $createdByUserId = null): bool
    {
        if (! $this->canApproveAndPost($user, $createdByUserId)) {
            return false;
        }

        $limit = (string) config('accounting_options.payment_approval_limit', '100000000.00');
        $precision = (int) config('accounting_options.money_precision', 2);

        // Dùng bccomp để so sánh tiền tệ chính xác (không dùng float)
        return bccomp($amountDecimal, $limit, $precision) <= 0;
    }

    public function canReconcileBank(User $user): bool
    {
        return $this->canCreateOrEditDraft($user);
    }

    public function canCloseOrReopenPeriod(User $user): bool
    {
        if (! $this->canAccessModule($user) || $this->isReadOnlyController($user)) {
            return false;
        }

        return $user->hasRole(self::ROLE_CHIEF_ACCOUNTANT) || (bool) $user->is_super_admin;
    }

    public function canManageMasterData(User $user): bool
    {
        return $this->canCloseOrReopenPeriod($user);
    }

    public function canRequestAiPrediction(User $user, string $taskCode): bool
    {
        if (! $this->canAccessModule($user) || $this->isReadOnlyController($user)) {
            return false;
        }

        if (! in_array($taskCode, [AiPrediction::TASK_BANK_RECON, AiPrediction::TASK_CASH_FORECAST], true)) {
            return false;
        }

        return $user->hasAnyRole([self::ROLE_ACCOUNTANT, self::ROLE_CHIEF_ACCOUNTANT])
            || (bool) $user->is_super_admin;
    }

    public function canReviewAiPrediction(User $user, string $taskCode): bool
    {
        if (! $this->canAccessModule($user) || $this->isReadOnlyController($user)) {
            return false;
        }

        if ($taskCode === AiPrediction::TASK_CASH_FORECAST) {
            return $user->hasRole(self::ROLE_CHIEF_ACCOUNTANT) || (bool) $user->is_super_admin;
        }

        if ($taskCode === AiPrediction::TASK_BANK_RECON) {
            return $user->hasAnyRole([self::ROLE_ACCOUNTANT, self::ROLE_CHIEF_ACCOUNTANT])
                || (bool) $user->is_super_admin;
        }

        return false;
    }

    public function isReadOnlyController(User $user): bool
    {
        return $user->hasRole(self::ROLE_CONTROLLER)
            && ! $user->hasAnyRole([self::ROLE_ACCOUNTANT, self::ROLE_CHIEF_ACCOUNTANT])
            && ! (bool) $user->is_super_admin;
    }

    public function violatesMakerChecker(User $user, ?int $createdByUserId): bool
    {
        $enforce = (bool) config('accounting_options.enforce_maker_checker', true);

        return $enforce && $createdByUserId !== null && $createdByUserId === (int) $user->id;
    }

    /**
     * @throws AuthorizationException
     */
    public function authorizeOrFail(bool $allowed, string $message = 'Bạn không có quyền thực hiện thao tác kế toán này.'): void
    {
        if (! $allowed) {
            throw new AuthorizationException($message);
        }
    }
}
