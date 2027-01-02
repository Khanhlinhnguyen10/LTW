<?php

use App\Training\Routes as ExampleRoutes;
use Illuminate\Support\Facades\Route;
use Modules\Accounting\Http\Controllers\AccountingDashboardController;
use Modules\Accounting\Http\Controllers\InvoicePostingController;
use Modules\Accounting\Http\Controllers\JournalEntryController;
use Modules\Accounting\Http\Controllers\OpenItemController;

// Scanner lõi đã bọc web + module.active:Accounting; luôn yêu cầu auth + can:access Accounting.
Route::prefix('modules/accounting')
    ->name('modules.accounting.')
    ->middleware(['auth', 'can:access Accounting'])
    ->group(function () {
        // Nền tảng lõi (TV1)
        Route::get('/', [AccountingDashboardController::class, 'index'])->name('index');

        // ACC-MF-01: Bút toán thủ công và phê duyệt (TV2)
        Route::prefix('journals')->name('journals.')->group(function () {
            Route::get('/', [JournalEntryController::class, 'index'])->name('index');
            Route::get('/create', [JournalEntryController::class, 'create'])->name('create');
            Route::post('/', [JournalEntryController::class, 'store'])->name('store');
            Route::get('/{journal}', [JournalEntryController::class, 'show'])->name('show');
            Route::put('/{journal}', [JournalEntryController::class, 'update'])->name('update');
            Route::post('/{journal}/submit', [JournalEntryController::class, 'submit'])->name('submit');
            Route::post('/{journal}/approve', [JournalEntryController::class, 'approve'])->name('approve');
            Route::post('/{journal}/reject', [JournalEntryController::class, 'reject'])->name('reject');
            Route::post('/{journal}/adjust', [JournalEntryController::class, 'adjust'])->name('adjust');
        });

        // ACC-MF-02: Ghi nhận công nợ từ hóa đơn & Sổ công nợ mở (TV2)
        Route::prefix('invoice-postings')->name('invoice-postings.')->group(function () {
            Route::get('/', [InvoicePostingController::class, 'index'])->name('index');
            Route::post('/', [InvoicePostingController::class, 'store'])->name('store');
            Route::get('/{invoicePosting}', [InvoicePostingController::class, 'show'])->name('show');
            Route::put('/{invoicePosting}/mapping', [InvoicePostingController::class, 'mapping'])->name('mapping');
            Route::post('/{invoicePosting}/post', [InvoicePostingController::class, 'post'])->name('post');
        });

        Route::prefix('open-items')->name('open-items.')->group(function () {
            Route::get('/', [OpenItemController::class, 'index'])->name('index');
            Route::get('/{openItem}', [OpenItemController::class, 'show'])->name('show');
        });
    });

// Giữ nguyên vùng thực hành mẫu tại /modules/accounting/examples để không ảnh hưởng bài kiểm tra mẫu.
ExampleRoutes::register('Accounting', 'accounting');
