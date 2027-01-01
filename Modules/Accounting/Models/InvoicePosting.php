<?php

namespace Modules\Accounting\Models;

use App\Models\User;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasOne;

class InvoicePosting extends Model
{
    public const TYPE_AR_INVOICE = 'ar_invoice';
    public const TYPE_AP_BILL = 'ap_bill';
    public const TYPE_CREDIT_NOTE = 'credit_note';

    public const ALLOWED_TYPES = [
        self::TYPE_AR_INVOICE,
        self::TYPE_AP_BILL,
        self::TYPE_CREDIT_NOTE,
    ];

    public const STATUS_PENDING_MAPPING = 'pending_mapping';
    public const STATUS_READY_TO_POST = 'ready_to_post';
    public const STATUS_POSTED = 'posted';
    public const STATUS_REJECTED = 'rejected';

    public const ALLOWED_STATUSES = [
        self::STATUS_PENDING_MAPPING,
        self::STATUS_READY_TO_POST,
        self::STATUS_POSTED,
        self::STATUS_REJECTED,
    ];

    public const CALLBACK_PENDING = 'pending';
    public const CALLBACK_SYNCED = 'synced';
    public const CALLBACK_FAILED = 'failed';

    protected $table = 'acc_invoice_postings';

    protected $fillable = [
        'entity_id',
        'period_id',
        'source_module',
        'source_id',
        'source_version',
        'origin_order_ref',
        'invoice_type',
        'partner_ref',
        'invoice_date',
        'due_date',
        'currency',
        'subtotal_amount',
        'tax_amount',
        'total_amount',
        'control_account_id',
        'counterpart_account_id',
        'tax_account_id',
        'journal_entry_id',
        'status',
        'callback_status',
        'idempotency_key',
        'payload_hash',
        'version',
        'created_by',
    ];

    protected function casts(): array
    {
        return [
            'source_version' => 'integer',
            'invoice_date' => 'date',
            'due_date' => 'date',
            'subtotal_amount' => 'decimal:2',
            'tax_amount' => 'decimal:2',
            'total_amount' => 'decimal:2',
            'version' => 'integer',
        ];
    }

    public function entity(): BelongsTo
    {
        return $this->belongsTo(AccountingEntity::class, 'entity_id');
    }

    public function period(): BelongsTo
    {
        return $this->belongsTo(AccountingPeriod::class, 'period_id');
    }

    public function controlAccount(): BelongsTo
    {
        return $this->belongsTo(Account::class, 'control_account_id');
    }

    public function counterpartAccount(): BelongsTo
    {
        return $this->belongsTo(Account::class, 'counterpart_account_id');
    }

    public function taxAccount(): BelongsTo
    {
        return $this->belongsTo(Account::class, 'tax_account_id');
    }

    public function journalEntry(): BelongsTo
    {
        return $this->belongsTo(JournalEntry::class, 'journal_entry_id');
    }

    public function openItem(): HasOne
    {
        return $this->hasOne(OpenItem::class, 'invoice_posting_id');
    }

    public function creator(): BelongsTo
    {
        return $this->belongsTo(User::class, 'created_by');
    }

    public function hasCompleteAccounts(): bool
    {
        $scale = (int) config('accounting_options.money_precision', 2);
        $needsTaxAccount = bccomp((string) $this->tax_amount, '0.00', $scale) > 0;

        if ($this->control_account_id === null || $this->counterpart_account_id === null) {
            return false;
        }

        return ! $needsTaxAccount || $this->tax_account_id !== null;
    }

    public function isPosted(): bool
    {
        return $this->status === self::STATUS_POSTED;
    }
}
