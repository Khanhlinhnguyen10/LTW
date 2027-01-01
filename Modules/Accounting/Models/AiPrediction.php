<?php

namespace Modules\Accounting\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class AiPrediction extends Model
{
    public const TASK_BANK_RECON = 'ACC-AI-01';
    public const TASK_CASH_FORECAST = 'ACC-AI-02';

    // Vòng đời bắt buộc theo SYS-01
    public const STATUS_REQUESTED = 'requested';
    public const STATUS_QUEUED = 'queued';
    public const STATUS_RUNNING = 'running';
    public const STATUS_PROPOSED = 'proposed';
    public const STATUS_ABSTAINED = 'abstained';
    public const STATUS_FAILED = 'failed';
    public const STATUS_ACCEPTED = 'accepted';
    public const STATUS_REJECTED = 'rejected';
    public const STATUS_EXPIRED = 'expired';

    public const ALLOWED_STATUSES = [
        self::STATUS_REQUESTED,
        self::STATUS_QUEUED,
        self::STATUS_RUNNING,
        self::STATUS_PROPOSED,
        self::STATUS_ABSTAINED,
        self::STATUS_FAILED,
        self::STATUS_ACCEPTED,
        self::STATUS_REJECTED,
        self::STATUS_EXPIRED,
    ];

    protected $table = 'acc_ai_predictions';

    protected $fillable = [
        'entity_id',
        'task_code',
        'status',
        'idempotency_key',
        'model_version',
        'checkpoint_sha256',
        'schema_version',
        'cutoff_date',
        'input_snapshot',
        'output_payload',
        'abstain_reason',
        'error_message',
        'requested_by',
        'reviewed_by',
        'review_decision',
        'review_reason',
        'reviewed_at',
        'expires_at',
    ];

    protected function casts(): array
    {
        return [
            'cutoff_date' => 'date',
            'input_snapshot' => 'array',
            'output_payload' => 'array',
            'reviewed_at' => 'datetime',
            'expires_at' => 'datetime',
        ];
    }

    public function entity(): BelongsTo
    {
        return $this->belongsTo(AccountingEntity::class, 'entity_id');
    }

    public function markExpired(): void
    {
        $this->update([
            'status' => self::STATUS_EXPIRED,
            'expires_at' => now(),
        ]);
    }
}
