<?php

namespace Modules\Accounting\Models;

use Illuminate\Database\Eloquent\Model;

class BankStatement extends Model
{
    protected $table = 'acc_bank_statements';
    protected $guarded = ['*'];
    protected $casts = ['imported_at' => 'datetime', 'version' => 'integer'];

    public function lines()
    {
        return $this->hasMany(BankStatementLine::class, 'bank_statement_id');
    }
}
