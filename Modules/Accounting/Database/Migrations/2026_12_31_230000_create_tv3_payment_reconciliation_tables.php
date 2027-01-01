<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration {
    public function up(): void
    {
        Schema::create('acc_payment_requests', function (Blueprint $table) {
            $table->id();
            $table->foreignId('entity_id')->constrained('acc_entities', 'id', 'acc_tv3_f0_0');
            $table->string('request_no', 191);
            $table->string('vendor_ref', 191);
            $table->date('request_date');
            $table->string('currency_code', 3);
            $table->decimal('total_amount', 18, 2);
            $table->decimal('debt_payment_amount', 18, 2);
            $table->decimal('advance_amount', 18, 2);
            $table->string('beneficiary_account_ref', 191);
            $table->string('status', 30)->default('draft');
            $table->string('idempotency_key', 191)->unique('acc_tv3_u0_10');
            $table->unsignedInteger('version')->default(1);
            $table->foreignId('created_by')->constrained('users', 'id', 'acc_tv3_f0_12');
            $table->foreignId('approved_by')->nullable()->constrained('users', 'id', 'acc_tv3_f0_13');
            $table->timestamp('bank_confirmed_at')->nullable();
            $table->string('bank_evidence_ref', 191)->nullable();
            $table->unique(['entity_id', 'request_no'], 'acc_tv3_request_no');
            $table->timestamps();
        });
        Schema::create('acc_payment_allocations', function (Blueprint $table) {
            $table->id();
            $table->foreignId('payment_request_id')->constrained('acc_payment_requests', 'id', 'acc_tv3_f1_0');
            $table->foreignId('open_item_id')->constrained('acc_open_items', 'id', 'acc_tv3_f1_1');
            $table->decimal('allocated_amount', 18, 2);
            $table->string('currency_code', 3);
            $table->string('evidence_ref', 191)->nullable();
            $table->string('status', 30)->default('pending');
            $table->unsignedInteger('version')->default(1);
            $table->timestamps();
        });
        Schema::create('acc_bank_statements', function (Blueprint $table) {
            $table->id();
            $table->foreignId('entity_id')->constrained('acc_entities', 'id', 'acc_tv3_f2_0');
            $table->string('bank_account_ref', 191);
            $table->string('file_checksum', 64);
            $table->string('idempotency_key', 191)->unique('acc_tv3_u2_3');
            $table->timestamp('imported_at');
            $table->foreignId('imported_by')->constrained('users', 'id', 'acc_tv3_f2_5');
            $table->string('status', 30)->default('draft');
            $table->unsignedInteger('version')->default(1);
            $table->timestamps();
        });
        Schema::create('acc_bank_statement_lines', function (Blueprint $table) {
            $table->id();
            $table->foreignId('bank_statement_id')->constrained('acc_bank_statements', 'id', 'acc_tv3_f3_0');
            $table->date('transaction_date');
            $table->decimal('amount', 18, 2);
            $table->string('currency_code', 3);
            $table->string('direction', 3);
            $table->string('description', 191)->nullable();
            $table->string('reference_code', 191)->nullable();
            $table->string('external_transaction_id', 191)->nullable();
            $table->string('idempotency_key', 191)->unique('acc_tv3_u3_8');
            $table->string('status', 30)->default('unmatched');
            $table->unsignedInteger('version')->default(1);
            $table->timestamps();
        });
        Schema::create('acc_reconciliations', function (Blueprint $table) {
            $table->id();
            $table->foreignId('bank_statement_line_id')->constrained('acc_bank_statement_lines', 'id', 'acc_tv3_f4_0');
            $table->foreignId('journal_line_id')->constrained('acc_journal_lines', 'id', 'acc_tv3_f4_1');
            $table->string('match_group_ref', 191);
            $table->decimal('matched_amount', 18, 2);
            $table->decimal('fee_amount', 18, 2);
            $table->string('currency_code', 3);
            $table->string('status', 30)->default('proposed');
            $table->string('idempotency_key', 191)->unique('acc_tv3_u4_7');
            $table->unsignedInteger('version')->default(1);
            $table->foreignId('confirmed_by')->nullable()->constrained('users', 'id', 'acc_tv3_f4_9');
            $table->timestamp('confirmed_at')->nullable();
            $table->timestamps();
        });
    }
    public function down(): void
    {
        Schema::dropIfExists('acc_reconciliations');
        Schema::dropIfExists('acc_bank_statement_lines');
        Schema::dropIfExists('acc_bank_statements');
        Schema::dropIfExists('acc_payment_allocations');
        Schema::dropIfExists('acc_payment_requests');
    }
};
