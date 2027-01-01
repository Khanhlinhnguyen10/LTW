<?php

namespace Modules\Accounting\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use LogicException;

class JournalLine extends Model
{
    protected $table = 'acc_journal_lines';

    protected $fillable = [
        'journal_entry_id',
        'line_no',
        'account_id',
        'partner_ref',
        'debit_amount',
        'credit_amount',
        'description',
    ];

    protected function casts(): array
    {
        return [
            'line_no' => 'integer',
            'debit_amount' => 'decimal:2',
            'credit_amount' => 'decimal:2',
        ];
    }

    protected static function booted(): void
    {
        static::updating(static function (self $line): void {
            if ($line->journalEntry?->isPosted()) {
                throw new LogicException('Không được sửa dòng định khoản của bút toán đã ghi sổ.');
            }
        });

        static::deleting(static function (self $line): void {
            if ($line->journalEntry?->isPosted()) {
                throw new LogicException('Không được xóa dòng định khoản của bút toán đã ghi sổ.');
            }
        });
    }

    public function journalEntry(): BelongsTo
    {
        return $this->belongsTo(JournalEntry::class, 'journal_entry_id');
    }

    public function account(): BelongsTo
    {
        return $this->belongsTo(Account::class, 'account_id');
    }
}
