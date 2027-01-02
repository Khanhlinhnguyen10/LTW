<?php

namespace Modules\Accounting\Providers;

use Illuminate\Support\Facades\Gate;
use Illuminate\Support\ServiceProvider;
use Modules\Accounting\Models\AccountingPeriod;
use Modules\Accounting\Models\AiPrediction;
use Modules\Accounting\Models\InvoicePosting;
use Modules\Accounting\Models\JournalEntry;
use Modules\Accounting\Models\OpenItem;
use Modules\Accounting\Policies\AccountingPeriodPolicy;
use Modules\Accounting\Policies\AiPredictionPolicy;
use Modules\Accounting\Policies\InvoicePostingPolicy;
use Modules\Accounting\Policies\JournalEntryPolicy;
use Modules\Accounting\Policies\OpenItemPolicy;

class ModuleServiceProvider extends ServiceProvider
{
    public function register(): void
    {
        $optionsPath = __DIR__.'/../Config/options.php';
        if (is_file($optionsPath)) {
            $this->mergeConfigFrom($optionsPath, 'accounting_options');
        }
    }

    public function boot(): void
    {
        $viewsPath = __DIR__.'/../Resources/views';
        if (is_dir($viewsPath)) {
            $this->loadViewsFrom($viewsPath, 'accounting');
        }

        $migrationsPath = __DIR__.'/../Database/Migrations';
        if (is_dir($migrationsPath)) {
            $this->loadMigrationsFrom($migrationsPath);
        }

        // Core policies (TV1)
        Gate::policy(AccountingPeriod::class, AccountingPeriodPolicy::class);
        Gate::policy(AiPrediction::class, AiPredictionPolicy::class);

        // Ledger & Open Items policies (TV2 - ACC-MF-01, ACC-MF-02)
        Gate::policy(JournalEntry::class, JournalEntryPolicy::class);
        Gate::policy(InvoicePosting::class, InvoicePostingPolicy::class);
        Gate::policy(OpenItem::class, OpenItemPolicy::class);
    }
}
