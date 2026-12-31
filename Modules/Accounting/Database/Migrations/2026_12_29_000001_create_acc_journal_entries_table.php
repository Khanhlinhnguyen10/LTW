<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('acc_journal_entries', function (Blueprint $table) {
            $table->id();
            $table->foreignId('entity_id')
                ->constrained('acc_entities', 'id', 'acc_je_entity_fk')
                ->restrictOnDelete();
            $table->foreignId('period_id')
                ->constrained('acc_periods', 'id', 'acc_je_period_fk')
                ->restrictOnDelete();
            // Nullable khi ở trạng thái nháp; cấp số duy nhất trong DB::transaction() khi ghi sổ (posted).
            // Không đặt unique trực tiếp trên cột nullable để tương thích SQL Server (SQL Server chỉ cho phép 1 NULL trong unique index).
            $table->string('entry_number', 40)->nullable();
            $table->date('posting_date');
            $table->string('currency', 10)->default('VND');
            $table->string('status', 30)->default('draft'); // draft, pending_approval, posted, rejected, cancelled
            $table->string('source_module', 40)->nullable();
            $table->string('source_id', 60)->nullable();
            $table->unsignedInteger('source_version')->nullable();
            $table->unsignedBigInteger('reversal_of_id')->nullable();
            $table->string('description', 255)->nullable();
            $table->string('reject_reason', 255)->nullable();
            $table->string('idempotency_key', 80)->unique('acc_je_idem_uq');
            $table->unsignedInteger('version')->default(1);
            $table->unsignedBigInteger('created_by');
            $table->unsignedBigInteger('approved_by')->nullable();
            $table->timestamp('approved_at')->nullable();
            $table->timestamps();

            $table->index(['entity_id', 'entry_number'], 'acc_je_entity_number_idx');
            $table->index(['entity_id', 'period_id', 'status'], 'acc_je_entity_period_st_idx');
            $table->index(['entity_id', 'posting_date'], 'acc_je_entity_postdate_idx');
            $table->index(['entity_id', 'source_module', 'source_id', 'source_version'], 'acc_je_source_ver_idx');
            $table->index(['reversal_of_id'], 'acc_je_reversal_idx');
            $table->index(['created_by'], 'acc_je_created_by_idx');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('acc_journal_entries');
    }
};
