<?php

namespace Modules\Accounting\Models;

use Illuminate\Database\Eloquent\Model;

class PaymentAllocation extends Model
{
    protected $table = 'acc_payment_allocations';
    protected $guarded = ['*'];
    protected $casts = ['allocated_amount' => 'decimal:2', 'version' => 'integer'];

    public function paymentRequest()
    {
        return $this->belongsTo(PaymentRequest::class, 'payment_request_id');
    }
}
