<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('acc_open_items', function (Blueprint $table) {
            $table->id();
            $table->foreignId('entity_id')
                ->constrained('acc_entities', 'id', 'acc_oi_entity_fk')
                ->restrictOnDelete();
            $table->foreignId('invoice_posting_id')
                ->constrained('acc_invoice_postings', 'id', 'acc_oi_invoice_fk')
                ->restrictOnDelete();
            $table->foreignId('journal_entry_id')
                ->constrained('acc_journal_entries', 'id', 'acc_oi_je_fk')
                ->restrictOnDelete();
            $table->string('item_type', 30); // receivable, payable
            $table->string('partner_ref', 60);
            $table->string('currency', 10)->default('VND');
            $table->decimal('original_amount', 18, 2);
            $table->decimal('remaining_amount', 18, 2);
            $table->date('due_date')->nullable();
            $table->string('status', 30)->default('open'); // open, partially_paid, paid, cancelled
            $table->unsignedInteger('version')->default(1);
            $table->timestamps();

            // 1 hồ sơ hóa đơn chỉ tạo đúng 1 khoản công nợ (ACC-AC-02)
            $table->unique(['invoice_posting_id'], 'acc_oi_invoice_posting_uq');
            $table->index(['entity_id', 'item_type', 'status', 'due_date'], 'acc_oi_type_status_due_idx');
            $table->index(['entity_id', 'partner_ref', 'status'], 'acc_oi_partner_status_idx');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('acc_open_items');
    }
};
