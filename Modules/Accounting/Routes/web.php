<?php

use App\Training\Routes as ExampleRoutes;
use Illuminate\Support\Facades\Route;
use Modules\Accounting\Http\Controllers\AccountingDashboardController;
use Modules\Accounting\Http\Controllers\MasterDataController;

// Scanner lõi đã bọc web + module.active:Accounting; luôn yêu cầu auth + can:access Accounting.
Route::prefix('modules/accounting')
    ->name('modules.accounting.')
    ->middleware(['auth', 'can:access Accounting'])
    ->group(function () {
        Route::get('/', [AccountingDashboardController::class, 'index'])->name('index');
        Route::post('/entities', [MasterDataController::class, 'storeEntity'])->name('entities.store');
        Route::post('/accounts', [MasterDataController::class, 'storeAccount'])->name('accounts.store');
        Route::post('/periods', [MasterDataController::class, 'storePeriod'])->name('periods.store');
    });

// Giữ nguyên vùng thực hành mẫu tại /modules/accounting/examples để không ảnh hưởng bài kiểm tra mẫu.
ExampleRoutes::register('Accounting', 'accounting');
