<?php

namespace Modules\Accounting\Http\Controllers;

use Illuminate\Http\JsonResponse;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;
use Modules\Accounting\Models\AccountingEntity;
use Modules\Accounting\Models\AccountingPeriod;
use Modules\Accounting\Models\JournalEntry;
use Modules\Accounting\Services\AccountingAuthorizationService;
use Modules\Accounting\Services\JournalEntryService;

class JournalEntryController
{
    public function __construct(
        private readonly AccountingAuthorizationService $auth,
        private readonly JournalEntryService $service,
    ) {}

    public function index(Request $request): View|JsonResponse
    {
        $user = $request->user();
        $filters = [
            'entity_id' => $request->integer('entity_id') ?: null,
            'period_id' => $request->integer('period_id') ?: null,
            'status' => $request->string('status')->trim()->toString(),
            'q' => $request->string('q')->trim()->toString(),
        ];

        $journals = $this->service->paginateForUser($user, $filters);

        if ($request->expectsJson()) {
            return response()->json(['data' => $journals]);
        }

        return view('accounting::journals.index', [
            'journals' => $journals,
            'entities' => AccountingEntity::query()->orderBy('code')->get(),
            'periods' => AccountingPeriod::query()->orderByDesc('start_date')->get(),
            'filters' => $filters,
            'canCreate' => $this->auth->canCreateOrEditDraft($user),
        ]);
    }

    public function create(Request $request): RedirectResponse|JsonResponse
    {
        $this->auth->authorizeOrFail($this->auth->canCreateOrEditDraft($request->user()));

        return $this->pendingWeek3($request, 'Form lập bút toán thủ công đang ở phạm vi triển khai Tuần 3.');
    }

    public function store(Request $request): RedirectResponse|JsonResponse
    {
        $this->auth->authorizeOrFail($this->auth->canCreateOrEditDraft($request->user()));

        return $this->pendingWeek3($request, 'Logic lưu bút toán nháp sẽ được hoàn thiện ở Tuần 3.');
    }

    public function show(Request $request, JournalEntry $journal): RedirectResponse|JsonResponse
    {
        $this->auth->authorizeOrFail($this->auth->canViewRecords($request->user()));

        if ($request->expectsJson()) {
            return response()->json(['data' => $journal->load(['entity', 'period', 'lines.account'])]);
        }

        return $this->pendingWeek3($request, 'Màn hình chi tiết và duyệt bút toán sẽ được hoàn thiện ở Tuần 3.');
    }

    public function update(Request $request, JournalEntry $journal): RedirectResponse|JsonResponse
    {
        $this->auth->authorizeOrFail($this->auth->canCreateOrEditDraft($request->user()));

        return $this->pendingWeek3($request, 'Logic cập nhật bút toán nháp sẽ được hoàn thiện ở Tuần 3.');
    }

    public function submit(Request $request, JournalEntry $journal): RedirectResponse|JsonResponse
    {
        $this->auth->authorizeOrFail($this->auth->canCreateOrEditDraft($request->user()));

        return $this->pendingWeek3($request, 'Logic gửi duyệt bút toán sẽ được hoàn thiện ở Tuần 3.');
    }

    public function approve(Request $request, JournalEntry $journal): RedirectResponse|JsonResponse
    {
        $this->auth->authorizeOrFail($this->auth->canApproveAndPost($request->user(), (int) $journal->created_by));

        return $this->pendingWeek3($request, 'Logic duyệt ghi sổ bút toán sẽ được hoàn thiện ở Tuần 3.');
    }

    public function reject(Request $request, JournalEntry $journal): RedirectResponse|JsonResponse
    {
        $this->auth->authorizeOrFail($this->auth->canApproveAndPost($request->user(), (int) $journal->created_by));

        return $this->pendingWeek3($request, 'Logic từ chối bút toán sẽ được hoàn thiện ở Tuần 3.');
    }

    public function adjust(Request $request, JournalEntry $journal): RedirectResponse|JsonResponse
    {
        $this->auth->authorizeOrFail($this->auth->canCreateOrEditDraft($request->user()));

        return $this->pendingWeek3($request, 'Logic lập bút toán điều chỉnh/đảo sẽ được hoàn thiện ở Tuần 3.');
    }

    private function pendingWeek3(Request $request, string $message): RedirectResponse|JsonResponse
    {
        if ($request->expectsJson()) {
            return response()->json(['status' => 'pending_week_3', 'message' => $message], 501);
        }

        return redirect()->route('modules.accounting.journals.index')->with('status', $message);
    }
}
