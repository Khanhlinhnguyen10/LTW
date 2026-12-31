<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('acc_journal_lines', function (Blueprint $table) {
            $table->id();
            $table->foreignId('journal_entry_id')
                ->constrained('acc_journal_entries', 'id', 'acc_jl_entry_fk')
                ->restrictOnDelete();
            $table->unsignedSmallInteger('line_no');
            $table->foreignId('account_id')
                ->constrained('acc_accounts', 'id', 'acc_jl_account_fk')
                ->restrictOnDelete();
            $table->string('partner_ref', 60)->nullable();
            $table->decimal('debit_amount', 18, 2)->default(0);
            $table->decimal('credit_amount', 18, 2)->default(0);
            $table->string('description', 255)->nullable();
            $table->timestamps();

            $table->unique(['journal_entry_id', 'line_no'], 'acc_jl_entry_lineno_uq');
            $table->index(['account_id'], 'acc_jl_account_idx');
            $table->index(['partner_ref'], 'acc_jl_partner_idx');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('acc_journal_lines');
    }
};
