<?php

namespace Modules\Accounting\Models;

use App\Models\User;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;
use LogicException;

class JournalEntry extends Model
{
    public const STATUS_DRAFT = 'draft';
    public const STATUS_PENDING_APPROVAL = 'pending_approval';
    public const STATUS_POSTED = 'posted';
    public const STATUS_REJECTED = 'rejected';
    public const STATUS_CANCELLED = 'cancelled';

    public const ALLOWED_STATUSES = [
        self::STATUS_DRAFT,
        self::STATUS_PENDING_APPROVAL,
        self::STATUS_POSTED,
        self::STATUS_REJECTED,
        self::STATUS_CANCELLED,
    ];

    protected $table = 'acc_journal_entries';

    protected $fillable = [
        'entity_id',
        'period_id',
        'entry_number',
        'posting_date',
        'currency',
        'status',
        'source_module',
        'source_id',
        'source_version',
        'reversal_of_id',
        'description',
        'reject_reason',
        'idempotency_key',
        'version',
        'created_by',
        'approved_by',
        'approved_at',
    ];

    protected function casts(): array
    {
        return [
            'posting_date' => 'date',
            'source_version' => 'integer',
            'version' => 'integer',
            'approved_at' => 'datetime',
        ];
    }

    protected static function booted(): void
    {
        // Bút toán đã ghi sổ (posted) là bất biến: cấm sửa trực tiếp hoặc xóa cứng
        static::updating(static function (self $entry): void {
            if ($entry->getOriginal('status') === self::STATUS_POSTED) {
                throw new LogicException('Bút toán đã ghi sổ không được sửa trực tiếp; hãy lập bút toán điều chỉnh/đảo.');
            }
        });

        static::deleting(static function (self $entry): void {
            if ($entry->getOriginal('status') === self::STATUS_POSTED) {
                throw new LogicException('Bút toán đã ghi sổ không được xóa.');
            }
        });
    }

    public function entity(): BelongsTo
    {
        return $this->belongsTo(AccountingEntity::class, 'entity_id');
    }

    public function period(): BelongsTo
    {
        return $this->belongsTo(AccountingPeriod::class, 'period_id');
    }

    public function lines(): HasMany
    {
        return $this->hasMany(JournalLine::class, 'journal_entry_id')->orderBy('line_no');
    }

    public function reversalOf(): BelongsTo
    {
        return $this->belongsTo(self::class, 'reversal_of_id');
    }

    public function adjustments(): HasMany
    {
        return $this->hasMany(self::class, 'reversal_of_id');
    }

    public function creator(): BelongsTo
    {
        return $this->belongsTo(User::class, 'created_by');
    }

    public function approver(): BelongsTo
    {
        return $this->belongsTo(User::class, 'approved_by');
    }

    public function isDraft(): bool
    {
        return $this->status === self::STATUS_DRAFT;
    }

    public function isPendingApproval(): bool
    {
        return $this->status === self::STATUS_PENDING_APPROVAL;
    }

    public function isPosted(): bool
    {
        return $this->status === self::STATUS_POSTED;
    }

    public function totalDebit(): string
    {
        $scale = (int) config('accounting_options.money_precision', 2);
        $sum = '0.00';

        foreach ($this->lines as $line) {
            $sum = bcadd($sum, (string) $line->debit_amount, $scale);
        }

        return $sum;
    }

    public function totalCredit(): string
    {
        $scale = (int) config('accounting_options.money_precision', 2);
        $sum = '0.00';

        foreach ($this->lines as $line) {
            $sum = bcadd($sum, (string) $line->credit_amount, $scale);
        }

        return $sum;
    }
}
