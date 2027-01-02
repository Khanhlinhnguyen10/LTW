<?php

namespace Modules\Accounting\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class OpenItem extends Model
{
    public const TYPE_RECEIVABLE = 'receivable';
    public const TYPE_PAYABLE = 'payable';

    public const ALLOWED_TYPES = [
        self::TYPE_RECEIVABLE,
        self::TYPE_PAYABLE,
    ];

    public const STATUS_OPEN = 'open';
    public const STATUS_PARTIALLY_PAID = 'partially_paid';
    public const STATUS_PAID = 'paid';
    public const STATUS_CANCELLED = 'cancelled';

    public const ALLOWED_STATUSES = [
        self::STATUS_OPEN,
        self::STATUS_PARTIALLY_PAID,
        self::STATUS_PAID,
        self::STATUS_CANCELLED,
    ];

    protected $table = 'acc_open_items';

    protected $fillable = [
        'entity_id',
        'invoice_posting_id',
        'journal_entry_id',
        'item_type',
        'partner_ref',
        'currency',
        'original_amount',
        'remaining_amount',
        'due_date',
        'status',
        'version',
    ];

    protected function casts(): array
    {
        return [
            'original_amount' => 'decimal:2',
            'remaining_amount' => 'decimal:2',
            'due_date' => 'date',
            'version' => 'integer',
        ];
    }

    public function entity(): BelongsTo
    {
        return $this->belongsTo(AccountingEntity::class, 'entity_id');
    }

    public function invoicePosting(): BelongsTo
    {
        return $this->belongsTo(InvoicePosting::class, 'invoice_posting_id');
    }

    public function journalEntry(): BelongsTo
    {
        return $this->belongsTo(JournalEntry::class, 'journal_entry_id');
    }

    public function isOpen(): bool
    {
        return in_array($this->status, [self::STATUS_OPEN, self::STATUS_PARTIALLY_PAID], true);
    }
}
