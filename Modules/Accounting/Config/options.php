<?php

return [
    // Tham số chính sách đề xuất G0 (không hard-code trong code nghiệp vụ)
    'default_currency' => env('ACCOUNTING_DEFAULT_CURRENCY', 'VND'),
    'timezone' => env('ACCOUNTING_TIMEZONE', 'Asia/Ho_Chi_Minh'),
    'money_precision' => (int) env('ACCOUNTING_MONEY_PRECISION', 2),
    'rounding_mode' => env('ACCOUNTING_ROUNDING_MODE', 'half_up'),
    'balance_tolerance' => env('ACCOUNTING_BALANCE_TOLERANCE', '0.00'),

    // Thuế GTGT theo basis points (1000 bps = 10%, đồng bộ với Invoicing)
    'default_tax_rate_bps' => (int) env('ACCOUNTING_DEFAULT_TAX_BPS', 1000),
    'supported_tax_rates_bps' => [0, 500, 800, 1000],

    // Chính sách duyệt & hạn mức chi trả (Pending G0 xác nhận chính thức)
    'enforce_maker_checker' => (bool) env('ACCOUNTING_ENFORCE_MAKER_CHECKER', true),
    'payment_approval_limit' => env('ACCOUNTING_PAYMENT_APPROVAL_LIMIT', '100000000.00'),

    // Allowlist dịch vụ AI nội bộ (LOCAL-01..02)
    'ai_allowed_hosts' => array_filter(explode(',', env(
        'ACCOUNTING_AI_ALLOWED_HOSTS',
        'accounting-ai,ollama,qdrant,localhost,127.0.0.1'
    ))),
];
