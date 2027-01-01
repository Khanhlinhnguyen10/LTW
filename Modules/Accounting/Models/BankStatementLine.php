<?php

namespace Modules\Accounting\Models;

use Illuminate\Database\Eloquent\Model;

class BankStatementLine extends Model
{
    protected $table = 'acc_bank_statement_lines';
    protected $guarded = ['*'];
    protected $casts = ['transaction_date' => 'date', 'amount' => 'decimal:2', 'version' => 'integer'];

    public function statement()
    {
        return $this->belongsTo(BankStatement::class, 'bank_statement_id');
    }
    public function reconciliations()
    {
        return $this->hasMany(Reconciliation::class, 'bank_statement_line_id');
    }
}
