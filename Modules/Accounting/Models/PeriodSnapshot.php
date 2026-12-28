<?php

namespace Modules\Accounting\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use LogicException;

class PeriodSnapshot extends Model
{
    public $timestamps = false;

    protected $table = 'acc_period_snapshots';

    protected $fillable = [
        'period_id',
        'snapshot_version',
        'summary_payload',
        'checksum_sha256',
        'created_by',
        'created_at',
    ];

    protected function casts(): array
    {
        return [
            'snapshot_version' => 'integer',
            'summary_payload' => 'array',
            'created_at' => 'datetime',
        ];
    }

    protected static function booted(): void
    {
        // Snapshot khóa kỳ là bất biến (ACC-MF-05 / ACC-AC-05)
        static::updating(static function (): void {
            throw new LogicException('PeriodSnapshot là bất biến, không được cập nhật.');
        });

        static::deleting(static function (): void {
            throw new LogicException('PeriodSnapshot là bất biến, không được xóa.');
        });
    }

    public function period(): BelongsTo
    {
        return $this->belongsTo(AccountingPeriod::class, 'period_id');
    }
}
