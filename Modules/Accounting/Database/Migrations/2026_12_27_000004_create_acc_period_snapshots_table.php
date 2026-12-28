<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('acc_period_snapshots', function (Blueprint $table) {
            $table->id();
            $table->foreignId('period_id')
                ->constrained('acc_periods', 'id', 'acc_snapshots_period_fk')
                ->restrictOnDelete();
            $table->unsignedInteger('snapshot_version');
            $table->json('summary_payload');
            $table->string('checksum_sha256', 64);
            $table->unsignedBigInteger('created_by');
            $table->timestamp('created_at')->useCurrent();

            $table->unique(['period_id', 'snapshot_version'], 'acc_snapshots_period_ver_uq');
            $table->index(['checksum_sha256'], 'acc_snapshots_checksum_idx');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('acc_period_snapshots');
    }
};
