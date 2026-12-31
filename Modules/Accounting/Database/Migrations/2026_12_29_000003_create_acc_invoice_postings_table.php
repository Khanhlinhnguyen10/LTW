<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('acc_invoice_postings', function (Blueprint $table) {
            $table->id();
            $table->foreignId('entity_id')
                ->constrained('acc_entities', 'id', 'acc_ip_entity_fk')
                ->restrictOnDelete();
            $table->foreignId('period_id')
                ->constrained('acc_periods', 'id', 'acc_ip_period_fk')
                ->restrictOnDelete();
            $table->string('source_module', 40)->default('Invoicing');
            $table->string('source_id', 60);
            $table->unsignedInteger('source_version')->default(1);
            $table->string('origin_order_ref', 60)->nullable();
            $table->string('invoice_type', 30); // ar_invoice, ap_bill, credit_note
            $table->string('partner_ref', 60);
            $table->date('invoice_date');
            $table->date('due_date')->nullable();
            $table->string('currency', 10)->default('VND');
            $table->decimal('subtotal_amount', 18, 2);
            $table->decimal('tax_amount', 18, 2)->default(0);
            $table->decimal('total_amount', 18, 2);
            $table->unsignedBigInteger('control_account_id')->nullable();
            $table->unsignedBigInteger('counterpart_account_id')->nullable();
            $table->unsignedBigInteger('tax_account_id')->nullable();
            $table->unsignedBigInteger('journal_entry_id')->nullable();
            $table->string('status', 30)->default('pending_mapping'); // pending_mapping, ready_to_post, posted, rejected
            $table->string('callback_status', 30)->default('pending'); // pending, synced, failed
            $table->string('idempotency_key', 80)->unique('acc_ip_idem_uq');
            $table->string('payload_hash', 64)->nullable();
            $table->unsignedInteger('version')->default(1);
            $table->unsignedBigInteger('created_by');
            $table->timestamps();

            // Khóa duy nhất nguồn-phiên bản (cả 4 cột NOT NULL -> an toàn trên MySQL, PostgreSQL, SQL Server)
            $table->unique(
                ['entity_id', 'source_module', 'source_id', 'source_version'],
                'acc_ip_source_ver_uq'
            );
            $table->index(['entity_id', 'status'], 'acc_ip_entity_status_idx');
            $table->index(['entity_id', 'partner_ref'], 'acc_ip_entity_partner_idx');
            $table->index(['journal_entry_id'], 'acc_ip_je_idx');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('acc_invoice_postings');
    }
};
