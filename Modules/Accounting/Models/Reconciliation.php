<?php

namespace Modules\Accounting\Models;

use Illuminate\Database\Eloquent\Model;

class Reconciliation extends Model
{
    protected $table = 'acc_reconciliations';
    protected $guarded = ['*'];
    protected $casts = ['matched_amount' => 'decimal:2', 'fee_amount' => 'decimal:2', 'version' => 'integer', 'confirmed_at' => 'datetime'];

    public function bankStatementLine()
    {
        return $this->belongsTo(BankStatementLine::class, 'bank_statement_line_id');
    }
}
