<?php
namespace Modules\Accounting\Services;

use InvalidArgumentException;

// Pure draft validation; no approval, reservation or database writes.
final class PaymentRequestService
{
    public function __construct(private ReconciliationValidator $money) {}

    public function validateDraft(string $total, array $allocations, string $advance): void
    {
        if ($this->money->remainingOut($total, $allocations, $advance) !== '0.00') {
            throw new InvalidArgumentException('Payment breakdown does not balance');
        }
    }
}
