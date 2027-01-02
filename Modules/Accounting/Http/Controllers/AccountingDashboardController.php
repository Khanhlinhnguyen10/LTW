<?php

namespace Modules\Accounting\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\View\View;
use Modules\Accounting\Models\Account;
use Modules\Accounting\Models\AccountingEntity;
use Modules\Accounting\Models\AccountingPeriod;
use Modules\Accounting\Models\AuditLog;
use Modules\Accounting\Services\AccountingAuthorizationService;

class AccountingDashboardController
{
    public function __construct(
        private readonly AccountingAuthorizationService $auth
    ) {}

    public function index(Request $request): View
    {
        $user = $request->user();
        $this->auth->authorizeOrFail(
            $this->auth->canViewRecords($user),
            'Tài khoản của bạn chưa được gán vai trò hợp lệ trong phân hệ Kế toán.'
        );

        $selectedEntityId = $request->integer('entity_id') ?: null;

        $entities = AccountingEntity::query()
            ->orderBy('code')
            ->get();

        $filteredEntities = $selectedEntityId
            ? $entities->where('id', $selectedEntityId)->values()
            : $entities;

        $accounts = Account::query()
            ->with('entity:id,code')
            ->when($selectedEntityId, fn ($q) => $q->where('entity_id', $selectedEntityId))
            ->orderBy('entity_id')
            ->orderBy('code')
            ->get();

        $periods = AccountingPeriod::query()
            ->with('entity:id,code')
            ->when($selectedEntityId, fn ($q) => $q->where('entity_id', $selectedEntityId))
            ->orderByDesc('start_date')
            ->get();

        $auditQuery = AuditLog::query()
            ->with('entity:id,code')
            ->when($selectedEntityId, fn ($q) => $q->where('entity_id', $selectedEntityId));

        $auditCount = (clone $auditQuery)->count();
        $recentAudits = $auditQuery->latest('created_at')->limit(10)->get();

        return view('accounting::dashboard.index', [
            'entities' => $entities,
            'filteredEntities' => $filteredEntities,
            'accounts' => $accounts,
            'periods' => $periods,
            'auditCount' => $auditCount,
            'recentAudits' => $recentAudits,
            'selectedEntityId' => $selectedEntityId,
            'userRoles' => $user->roles()->whereIn('name', AccountingAuthorizationService::ALL_ROLES)->pluck('name')->all(),
            'canWriteDraft' => $this->auth->canCreateOrEditDraft($user),
            'canClosePeriod' => $this->auth->canCloseOrReopenPeriod($user),
            'canManageMasterData' => $this->auth->canManageMasterData($user),
            'accountTypes' => Account::ALLOWED_TYPES,
            'policy' => config('accounting_options', []),
        ]);
    }
}
