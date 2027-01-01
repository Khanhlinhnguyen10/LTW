<?php

namespace Modules\Accounting\Models;

use Illuminate\Database\Eloquent\Model;

class PaymentRequest extends Model
{
    protected $table = 'acc_payment_requests';
    protected $guarded = ['*'];
    protected $casts = ['request_date' => 'date', 'total_amount' => 'decimal:2', 'debt_payment_amount' => 'decimal:2', 'advance_amount' => 'decimal:2', 'version' => 'integer', 'bank_confirmed_at' => 'datetime'];

    public function allocations()
    {
        return $this->hasMany(PaymentAllocation::class, 'payment_request_id');
    }
}
