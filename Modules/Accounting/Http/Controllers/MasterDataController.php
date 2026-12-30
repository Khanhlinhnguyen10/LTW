<?php

namespace Modules\Accounting\Http\Controllers;

use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Validation\Rule;
use Modules\Accounting\Models\Account;
use Modules\Accounting\Services\MasterDataService;

class MasterDataController
{
    public function __construct(
        private readonly MasterDataService $masterData
    ) {}

    public function storeEntity(Request $request): RedirectResponse
    {
        $validated = $request->validate([
            'code' => ['required', 'string', 'max:30', 'regex:/^[A-Za-z0-9_-]+$/', 'unique:acc_entities,code'],
            'name' => ['required', 'string', 'max:150'],
            'base_currency' => ['nullable', 'string', 'max:10'],
            'timezone' => ['nullable', 'string', 'max:50'],
        ]);

        $entity = $this->masterData->createEntity($validated, $request->user());

        return redirect()
            ->route('modules.accounting.index', ['entity_id' => $entity->id])
            ->with('status', 'Đã tạo đơn vị kế toán '.$entity->code.' và ghi nhận nhật ký kiểm toán.');
    }

    public function storeAccount(Request $request): RedirectResponse
    {
        $validated = $request->validate([
            'entity_id' => ['required', 'integer', 'exists:acc_entities,id'],
            'code' => [
                'required',
                'string',
                'max:30',
                'regex:/^[A-Za-z0-9._-]+$/',
                Rule::unique('acc_accounts', 'code')->where('entity_id', $request->integer('entity_id')),
            ],
            'name' => ['required', 'string', 'max:150'],
            'account_type' => ['required', 'string', Rule::in(Account::ALLOWED_TYPES)],
            'is_postable' => ['nullable', 'boolean'],
        ]);

        $account = $this->masterData->createAccount($validated, $request->user());

        return redirect()
            ->route('modules.accounting.index', ['entity_id' => $account->entity_id])
            ->with('status', 'Đã thêm tài khoản '.$account->code.' — '.$account->name.'.');
    }

    public function storePeriod(Request $request): RedirectResponse
    {
        $validated = $request->validate([
            'entity_id' => ['required', 'integer', 'exists:acc_entities,id'],
            'code' => [
                'required',
                'string',
                'max:20',
                'regex:/^[A-Za-z0-9_-]+$/',
                Rule::unique('acc_periods', 'code')->where('entity_id', $request->integer('entity_id')),
            ],
            'start_date' => ['required', 'date'],
            'end_date' => ['required', 'date', 'after_or_equal:start_date'],
        ]);

        $period = $this->masterData->createPeriod($validated, $request->user());

        return redirect()
            ->route('modules.accounting.index', ['entity_id' => $period->entity_id])
            ->with('status', 'Đã tạo kỳ kế toán '.$period->code.' (trạng thái mở).');
    }
}
