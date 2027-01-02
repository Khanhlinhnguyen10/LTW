<?php

namespace Modules\Accounting\Http\Controllers;

use Illuminate\Http\JsonResponse;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;
use Modules\Accounting\Models\AccountingEntity;
use Modules\Accounting\Models\InvoicePosting;
use Modules\Accounting\Services\AccountingAuthorizationService;
use Modules\Accounting\Services\InvoicePostingService;

class InvoicePostingController
{
    public function __construct(
        private readonly AccountingAuthorizationService $auth,
        private readonly InvoicePostingService $service,
    ) {}

    public function index(Request $request): View|JsonResponse
    {
        $user = $request->user();
        $filters = [
            'entity_id' => $request->integer('entity_id') ?: null,
            'invoice_type' => $request->string('invoice_type')->trim()->toString(),
            'status' => $request->string('status')->trim()->toString(),
        ];

        $postings = $this->service->paginateForUser($user, $filters);

        if ($request->expectsJson()) {
            return response()->json(['data' => $postings]);
        }

        return view('accounting::invoice_postings.index', [
            'postings' => $postings,
            'entities' => AccountingEntity::query()->where('is_active', true)->orderBy('code')->get(),
            'filters' => $filters,
            'canCreate' => $this->auth->canCreateOrEditDraft($user),
        ]);
    }

    public function store(Request $request): RedirectResponse|JsonResponse
    {
        $this->auth->authorizeOrFail($this->auth->canCreateOrEditDraft($request->user()));

        return $this->pendingWeek3($request, 'Logic tiếp nhận hạch toán hóa đơn sẽ được hoàn thiện ở Tuần 3.');
    }

    public function show(Request $request, InvoicePosting $invoicePosting): RedirectResponse|JsonResponse
    {
        $this->auth->authorizeOrFail($this->auth->canViewRecords($request->user()));

        if ($request->expectsJson()) {
            return response()->json(['data' => $invoicePosting->load(['entity', 'period', 'journalEntry', 'openItem'])]);
        }

        return $this->pendingWeek3($request, 'Màn hình chi tiết và gán tài khoản hóa đơn sẽ được hoàn thiện ở Tuần 3.');
    }

    public function mapping(Request $request, InvoicePosting $invoicePosting): RedirectResponse|JsonResponse
    {
        $this->auth->authorizeOrFail($this->auth->canCreateOrEditDraft($request->user()));

        return $this->pendingWeek3($request, 'Logic gán tài khoản cho hóa đơn sẽ được hoàn thiện ở Tuần 3.');
    }

    public function post(Request $request, InvoicePosting $invoicePosting): RedirectResponse|JsonResponse
    {
        $this->auth->authorizeOrFail($this->auth->canApproveAndPost($request->user(), (int) $invoicePosting->created_by));

        return $this->pendingWeek3($request, 'Logic duyệt ghi sổ công nợ hóa đơn sẽ được hoàn thiện ở Tuần 3.');
    }

    private function pendingWeek3(Request $request, string $message): RedirectResponse|JsonResponse
    {
        if ($request->expectsJson()) {
            return response()->json(['status' => 'pending_week_3', 'message' => $message], 501);
        }

        return redirect()->route('modules.accounting.invoice-postings.index')->with('status', $message);
    }
}
