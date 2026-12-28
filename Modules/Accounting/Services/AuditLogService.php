<?php

namespace Modules\Accounting\Services;

use Illuminate\Database\Eloquent\Model;
use Modules\Accounting\Models\AuditLog;

class AuditLogService
{
    public function record(
        int $entityId,
        Model|string $auditable,
        int $auditableId,
        string $action,
        ?array $beforeState,
        ?array $afterState,
        int $actorId,
        ?string $reason = null,
    ): AuditLog {
        $type = $auditable instanceof Model ? $auditable->getMorphClass() : $auditable;

        return AuditLog::create([
            'entity_id' => $entityId,
            'auditable_type' => $type,
            'auditable_id' => $auditableId,
            'action' => $action,
            'before_state' => $beforeState,
            'after_state' => $afterState,
            'reason' => $reason,
            'actor_id' => $actorId,
            'created_at' => now(),
        ]);
    }
}
