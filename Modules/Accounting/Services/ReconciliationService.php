<?php
namespace Modules\Accounting\Services;

use InvalidArgumentException;

// Preview only: does not confirm matches or mutate records.
final class ReconciliationService
{
    public function __construct(private ReconciliationValidator $money) {}

    public function preview(string $direction, string $amount, array $allocations, string $fee = '0.00'): string
    {
        return match ($direction) {
            'OUT' => $this->money->remainingOut($amount, $allocations, $fee),
            'IN' => $this->money->remainingIn($amount, $allocations, $fee),
            default => throw new InvalidArgumentException('Unknown direction'),
        };
    }
}
