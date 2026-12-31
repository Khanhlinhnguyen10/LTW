<?php

namespace Modules\Accounting\Database\Seeders;

use Illuminate\Database\Seeder;
use Modules\Accounting\Models\Account;
use Modules\Accounting\Models\AccountingEntity;
use Modules\Accounting\Models\AccountingPeriod;

class AccountingCoreSeeder extends Seeder
{
    public function run(): void
    {
        $entities = [
            [
                'code' => 'HQ-VN',
                'name' => 'Trụ sở chính Việt Nam',
                'base_currency' => config('accounting_options.default_currency', 'VND'),
                'timezone' => config('accounting_options.timezone', 'Asia/Ho_Chi_Minh'),
                'is_active' => true,
            ],
            [
                'code' => 'BRANCH-HN',
                'name' => 'Chi nhánh Hà Nội',
                'base_currency' => config('accounting_options.default_currency', 'VND'),
                'timezone' => config('accounting_options.timezone', 'Asia/Ho_Chi_Minh'),
                'is_active' => true,
            ],
        ];

        // 11 tài khoản cốt lõi theo Thông tư 200 (đề xuất G0)
        $tt200Accounts = [
            ['code' => '111',  'name' => 'Tiền mặt',                    'type' => Account::TYPE_ASSET],
            ['code' => '112',  'name' => 'Tiền gửi ngân hàng',          'type' => Account::TYPE_ASSET],
            ['code' => '131',  'name' => 'Phải thu của khách hàng',     'type' => Account::TYPE_ASSET],
            ['code' => '133',  'name' => 'Thuế GTGT được khấu trừ',     'type' => Account::TYPE_ASSET],
            ['code' => '331',  'name' => 'Phải trả cho người bán',      'type' => Account::TYPE_LIABILITY],
            ['code' => '3331', 'name' => 'Thuế GTGT phải nộp',          'type' => Account::TYPE_LIABILITY],
            ['code' => '511',  'name' => 'Doanh thu bán hàng và CCDV',  'type' => Account::TYPE_REVENUE],
            ['code' => '632',  'name' => 'Giá vốn hàng bán',            'type' => Account::TYPE_EXPENSE],
            ['code' => '635',  'name' => 'Chi phí tài chính / Phí NH',  'type' => Account::TYPE_EXPENSE],
            ['code' => '641',  'name' => 'Chi phí bán hàng',            'type' => Account::TYPE_EXPENSE],
            ['code' => '642',  'name' => 'Chi phí quản lý doanh nghiệp', 'type' => Account::TYPE_EXPENSE],
        ];

        $periods = [
            ['code' => '2026-11', 'start_date' => '2026-11-01', 'end_date' => '2026-11-30', 'status' => AccountingPeriod::STATUS_OPEN],
            ['code' => '2026-12', 'start_date' => '2026-12-01', 'end_date' => '2026-12-31', 'status' => AccountingPeriod::STATUS_OPEN],
        ];

        foreach ($entities as $entityData) {
            $entity = AccountingEntity::firstOrCreate(
                ['code' => $entityData['code']],
                $entityData
            );

            foreach ($tt200Accounts as $acc) {
                Account::firstOrCreate(
                    ['entity_id' => $entity->id, 'code' => $acc['code']],
                    [
                        'name' => $acc['name'],
                        'account_type' => $acc['type'],
                        'is_postable' => true,
                        'is_active' => true,
                    ]
                );
            }

            foreach ($periods as $period) {
                AccountingPeriod::firstOrCreate(
                    ['entity_id' => $entity->id, 'code' => $period['code']],
                    [
                        'start_date' => $period['start_date'],
                        'end_date' => $period['end_date'],
                        'status' => $period['status'],
                        'version' => 1,
                    ]
                );
            }
        }
    }
}
