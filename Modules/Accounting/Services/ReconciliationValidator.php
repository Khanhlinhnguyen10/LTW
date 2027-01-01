<?php
namespace Modules\Accounting\Services;

use InvalidArgumentException;

// Kiểm tra số tiền thuần túy; chưa xác nhận hoặc ghi dữ liệu.
class ReconciliationValidator
{
    private function cents(string $value): int
    {
        if (!preg_match('/\A[0-9]{1,16}(?:\.[0-9]{1,2})?\z/', $value)) {
            throw new InvalidArgumentException('Invalid decimal amount');
        }
        [$whole, $fraction] = array_pad(explode('.', $value), 2, '');
        return (int) $whole * 100 + (int) str_pad($fraction, 2, '0');
    }

    public function remainingIn(string $amount, array $allocations, string $fee = '0.00'): string
    {
        // IN: gross receipts = net bank amount + fee + unmatched gross amount.
        // Fee policy remains pending G0; this is arithmetic only.
        $available = $this->cents($amount) + $this->cents($fee);
        foreach ($allocations as $part) {
            $available -= $this->cents($part);
            if ($available < 0) {
                throw new InvalidArgumentException('Allocation exceeds gross receipt');
            }
        }
        return sprintf('%d.%02d', intdiv($available, 100), $available % 100);
    }

    // OUT: sao kê = phân bổ + phí + phần chưa ghép.
    public function remainingOut(string $amount, array $allocations, string $fee = '0.00'): string
    {
        $remaining = $this->cents($amount);
        foreach ([...$allocations, $fee] as $part) {
            $remaining -= $this->cents($part);
            if ($remaining < 0) {
                throw new InvalidArgumentException('Allocation exceeds statement amount');
            }
        }
        return sprintf('%d.%02d', intdiv($remaining, 100), $remaining % 100);
    }
}
