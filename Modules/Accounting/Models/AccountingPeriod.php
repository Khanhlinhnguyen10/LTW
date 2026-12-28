<?php

namespace Modules\Accounting\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;

class AccountingPeriod extends Model
{
    public const STATUS_OPEN = 'open';
    public const STATUS_RECONCILING = 'reconciling';
    public const STATUS_CLOSED = 'closed';

    public const ALLOWED_STATUSES = [
        self::STATUS_OPEN,
        self::STATUS_RECONCILING,
        self::STATUS_CLOSED,
    ];

    protected $table = 'acc_periods';

    protected $fillable = [
        'entity_id',
        'code',
        'start_date',
        'end_date',
        'status',
        'version',
        'closed_by',
        'closed_at',
        'reopen_reason',
    ];

    protected function casts(): array
    {
        return [
            'start_date' => 'date',
            'end_date' => 'date',
            'version' => 'integer',
            'closed_at' => 'datetime',
        ];
    }

    public function entity(): BelongsTo
    {
        return $this->belongsTo(AccountingEntity::class, 'entity_id');
    }

    public function snapshots(): HasMany
    {
        return $this->hasMany(PeriodSnapshot::class, 'period_id');
    }

    public function isOpen(): bool
    {
        return $this->status === self::STATUS_OPEN;
    }

    public function isClosed(): bool
    {
        return $this->status === self::STATUS_CLOSED;
    }
}
