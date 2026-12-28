<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('acc_accounts', function (Blueprint $table) {
            $table->id();
            $table->foreignId('entity_id')
                ->constrained('acc_entities', 'id', 'acc_accounts_entity_fk')
                ->restrictOnDelete();
            $table->string('code', 30);
            $table->string('name', 150);
            $table->string('account_type', 30); // asset, liability, equity, revenue, expense
            $table->unsignedBigInteger('parent_id')->nullable();
            $table->boolean('is_postable')->default(true);
            $table->boolean('is_active')->default(true);
            $table->timestamps();

            $table->unique(['entity_id', 'code'], 'acc_accounts_entity_code_uq');
            $table->index(['entity_id', 'account_type', 'is_active'], 'acc_accounts_type_idx');
            $table->index(['parent_id'], 'acc_accounts_parent_idx');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('acc_accounts');
    }
};
