<?php

namespace Modules\Accounting\Http\Controllers;

use Illuminate\Http\JsonResponse;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;
use Modules\Accounting\Models\AccountingEntity;
use Modules\Accounting\Models\OpenItem;
use Modules\Accounting\Services\AccountingAuthorizationService;
use Modules\Accounting\Services\OpenItemService;

class OpenItemController
{
    public function __construct(
        private readonly AccountingAuthorizationService $auth,
        private readonly OpenItemService $service,
    ) {}

    public function index(Request $request): View|JsonResponse
    {
        $user = $request->user();
        $filters = [
            'entity_id' => $request->integer('entity_id') ?: null,
            'item_type' => $request->string('item_type')->trim()->toString(),
            'status' => $request->string('status')->trim()->toString(),
            'partner_ref' => $request->string('partner_ref')->trim()->toString(),
        ];

        $openItems = $this->service->paginateForUser($user, $filters);

        if ($request->expectsJson()) {
            return response()->json(['data' => $openItems]);
        }

        return view('accounting::open_items.index', [
            'openItems' => $openItems,
            'entities' => AccountingEntity::query()->orderBy('code')->get(),
            'filters' => $filters,
        ]);
    }

    public function show(Request $request, OpenItem $openItem): RedirectResponse|JsonResponse
    {
        $this->auth->authorizeOrFail($this->auth->canViewRecords($request->user()));

        if ($request->expectsJson()) {
            return response()->json(['data' => $openItem->load(['entity', 'invoicePosting', 'journalEntry'])]);
        }

        return redirect()
            ->route('modules.accounting.open-items.index')
            ->with('status', 'Màn hình chi tiết công nợ mở sẽ được hoàn thiện ở Tuần 3.');
    }
}
