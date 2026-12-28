<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('acc_ai_predictions', function (Blueprint $table) {
            $table->id();
            $table->foreignId('entity_id')
                ->constrained('acc_entities', 'id', 'acc_ai_pred_entity_fk')
                ->restrictOnDelete();
            $table->string('task_code', 20); // ACC-AI-01, ACC-AI-02
            $table->string('status', 20)->default('requested');
            // Vòng đời SYS-01: requested -> queued -> running -> proposed/abstained/failed -> accepted/rejected/expired
            $table->string('idempotency_key', 80)->unique('acc_ai_pred_idem_uq');
            $table->string('model_version', 60);
            $table->string('checkpoint_sha256', 64)->nullable();
            $table->string('schema_version', 20)->default('1.0');
            $table->date('cutoff_date');
            $table->json('input_snapshot');
            $table->json('output_payload')->nullable();
            $table->string('abstain_reason', 255)->nullable();
            $table->text('error_message')->nullable();
            $table->unsignedBigInteger('requested_by');
            $table->unsignedBigInteger('reviewed_by')->nullable();
            $table->string('review_decision', 20)->nullable(); // accepted, rejected
            $table->string('review_reason', 255)->nullable();
            $table->timestamp('reviewed_at')->nullable();
            $table->timestamp('expires_at')->nullable();
            $table->timestamps();

            $table->index(['entity_id', 'task_code', 'status'], 'acc_ai_pred_lookup_idx');
            $table->index(['requested_by', 'created_at'], 'acc_ai_pred_requester_idx');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('acc_ai_predictions');
    }
};
