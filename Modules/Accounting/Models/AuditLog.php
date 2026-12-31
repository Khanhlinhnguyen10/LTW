<?php

namespace Modules\Accounting\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use LogicException;

class AuditLog extends Model
{
    public $timestamps = false;

    protected $table = 'acc_audit_logs';

    protected $fillable = [
        'entity_id',
        'auditable_type',
        'auditable_id',
        'action',
        'before_state',
        'after_state',
        'reason',
        'actor_id',
        'created_at',
    ];

    protected function casts(): array
    {
        return [
            'before_state' => 'array',
            'after_state' => 'array',
            'created_at' => 'datetime',
        ];
    }

    protected static function booted(): void
    {
        // Nhật ký kiểm toán chỉ được thêm mới (append-only)
        static::updating(static function (): void {
            throw new LogicException('AuditLog chỉ cho phép ghi mới, không được sửa.');
        });

        static::deleting(static function (): void {
            throw new LogicException('AuditLog chỉ cho phép ghi mới, không được xóa.');
        });
    }

    public function entity(): BelongsTo
    {
        return $this->belongsTo(AccountingEntity::class, 'entity_id');
    }
}
