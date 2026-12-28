<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('acc_entities', function (Blueprint $table) {
            $table->id();
            $table->string('code', 30)->unique('acc_entities_code_uq');
            $table->string('name', 150);
            $table->string('base_currency', 10)->default('VND');
            $table->string('timezone', 50)->default('Asia/Ho_Chi_Minh');
            $table->boolean('is_active')->default(true);
            $table->timestamps();

            $table->index(['is_active'], 'acc_entities_active_idx');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('acc_entities');
    }
};
