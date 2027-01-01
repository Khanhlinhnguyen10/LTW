<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('acc_periods', function (Blueprint $table) {
            $table->id();
            $table->foreignId('entity_id')
                ->constrained('acc_entities', 'id', 'acc_periods_entity_fk')
                ->restrictOnDelete();
            $table->string('code', 20); // ví dụ: 2026-12
            $table->date('start_date');
            $table->date('end_date');
            $table->string('status', 20)->default('open'); // open, reconciling, closed
            $table->unsignedInteger('version')->default(1);
            $table->unsignedBigInteger('closed_by')->nullable();
            $table->timestamp('closed_at')->nullable();
            $table->string('reopen_reason', 255)->nullable();
            $table->timestamps();

            $table->unique(['entity_id', 'code'], 'acc_periods_entity_code_uq');
            $table->index(['entity_id', 'status'], 'acc_periods_status_idx');
            $table->index(['entity_id', 'start_date', 'end_date'], 'acc_periods_dates_idx');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('acc_periods');
    }
};
