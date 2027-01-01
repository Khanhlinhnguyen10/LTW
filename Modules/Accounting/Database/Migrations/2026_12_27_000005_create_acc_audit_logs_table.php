<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('acc_audit_logs', function (Blueprint $table) {
            $table->id();
            $table->foreignId('entity_id')
                ->constrained('acc_entities', 'id', 'acc_audit_entity_fk')
                ->restrictOnDelete();
            $table->string('auditable_type', 80);
            $table->unsignedBigInteger('auditable_id');
            $table->string('action', 40);
            $table->json('before_state')->nullable();
            $table->json('after_state')->nullable();
            $table->string('reason', 255)->nullable();
            $table->unsignedBigInteger('actor_id');
            $table->timestamp('created_at')->useCurrent();

            $table->index(['entity_id', 'auditable_type', 'auditable_id'], 'acc_audit_target_idx');
            $table->index(['entity_id', 'action', 'created_at'], 'acc_audit_action_time_idx');
            $table->index(['actor_id'], 'acc_audit_actor_idx');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('acc_audit_logs');
    }
};
