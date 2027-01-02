@extends('accounting::layouts.app')

@section('title', 'Tổng quan & Danh mục lõi')

@section('content')
    @php
        $accountTypeLabels = [
            'asset' => 'Tài sản',
            'liability' => 'Nợ phải trả',
            'equity' => 'Vốn chủ sở hữu',
            'revenue' => 'Doanh thu',
            'expense' => 'Chi phí',
        ];
        $periodStatusLabels = [
            'open' => 'Đang mở',
            'closing' => 'Đang đối soát',
            'closed' => 'Đã khóa',
        ];
        $auditModelLabels = [
            'AccountingEntity' => 'Đơn vị kế toán',
            'AccountingPeriod' => 'Kỳ kế toán',
            'Account' => 'Tài khoản',
            'PeriodSnapshot' => 'Báo cáo chốt kỳ',
            'JournalEntry' => 'Bút toán',
            'InvoicePosting' => 'Hạch toán hóa đơn',
            'OpenItem' => 'Công nợ mở',
        ];
        $auditActionLabels = [
            'entity.created' => 'Tạo đơn vị kế toán',
            'account.created' => 'Thêm tài khoản',
            'period.created' => 'Mở kỳ kế toán',
            'period.closed' => 'Khóa kỳ kế toán',
            'period.reopened' => 'Mở lại kỳ kế toán',
        ];
    @endphp
    <div class="acc-page-header">
        <h1>Phân hệ Kế toán — Tổng quan &amp; Dữ liệu lõi</h1>
        <p>
            Vai trò hiện tại:
            <strong>{{ $userRoles !== [] ? implode(', ', $userRoles) : (auth()->user()->is_super_admin ? 'Quản trị viên hệ thống' : 'Chưa gán vai trò kế toán') }}</strong>
            · Chế độ: <strong>{{ $canWriteDraft ? 'Được lập chứng từ' : 'Chỉ đọc' }}</strong>
            · Quyền khóa kỳ: <strong>{{ $canClosePeriod ? 'Có' : 'Không' }}</strong>
        </p>
    </div>

    <div class="acc-alert acc-alert-warn">
        <strong>Trạng thái G0:</strong> Các tham số bên dưới đang đọc từ <code>Modules/Accounting/Config/options.php</code> (đề xuất trình duyệt G0: tiền tệ {{ $policy['default_currency'] }}, độ chính xác {{ $policy['money_precision'] }} số lẻ, sai số {{ $policy['balance_tolerance'] }}, thuế mặc định {{ $policy['default_tax_rate_bps'] / 100 }}%, hạn mức chi {{ number_format((float) $policy['payment_approval_limit'], 0, ',', '.') }} {{ $policy['default_currency'] }}).
    </div>

    <section class="acc-cards">
        <div class="acc-card">
            <div class="acc-card-label">Đơn vị kế toán</div>
            <div class="acc-card-value">{{ $filteredEntities->count() }}</div>
            <div class="acc-card-sub">
                @if($selectedEntityId)
                    Đang lọc (tổng {{ $entities->count() }} đơn vị)
                @else
                    Bảng <code>acc_entities</code>
                @endif
            </div>
        </div>
        <div class="acc-card">
            <div class="acc-card-label">Tài khoản TT200</div>
            <div class="acc-card-value">{{ $accounts->count() }}</div>
            <div class="acc-card-sub">Đơn vị đang lọc</div>
        </div>
        <div class="acc-card">
            <div class="acc-card-label">Kỳ kế toán</div>
            <div class="acc-card-value">{{ $periods->count() }}</div>
            <div class="acc-card-sub">Mở: {{ $periods->where('status', 'open')->count() }} · Đã khóa: {{ $periods->where('status', 'closed')->count() }}</div>
        </div>
        <div class="acc-card">
            <div class="acc-card-label">Nhật ký kiểm toán</div>
            <div class="acc-card-value">{{ $auditCount }}</div>
            <div class="acc-card-sub">Chỉ ghi mới (<code>acc_audit_logs</code>)</div>
        </div>
    </section>

    <section class="acc-panel">
        <div class="acc-panel-header">
            <h2>1. Đơn vị kế toán (<code>acc_entities</code>)</h2>
            <form method="get" action="{{ route('modules.accounting.index') }}" style="display:flex;align-items:center;gap:8px;">
                <label for="entity_id" style="font-size:13px;color:var(--acc-muted);">Lọc theo đơn vị:</label>
                <select id="entity_id" name="entity_id" class="acc-select" onchange="this.form.submit()">
                    <option value="">Tất cả đơn vị</option>
                    @foreach($entities as $entity)
                        <option value="{{ $entity->id }}" @selected((int) $selectedEntityId === (int) $entity->id)>
                            {{ $entity->code }} — {{ $entity->name }}
                        </option>
                    @endforeach
                </select>
            </form>
        </div>
        @if($canManageMasterData)
            <details style="margin-bottom:12px;">
                <summary style="cursor:pointer;font-size:13px;font-weight:600;color:var(--acc-primary);">+ Thêm đơn vị kế toán mới</summary>
                <form method="post" action="{{ route('modules.accounting.entities.store') }}" style="display:flex;gap:8px;flex-wrap:wrap;margin-top:10px;">
                    @csrf
                    <input name="code" placeholder="Mã (VD: BRANCH-HCM)" required class="acc-select" style="width:170px;">
                    <input name="name" placeholder="Tên đơn vị kế toán" required class="acc-select" style="width:240px;">
                    <input name="base_currency" value="{{ $policy['default_currency'] ?? 'VND' }}" class="acc-select" style="width:90px;">
                    <button type="submit" style="background:var(--acc-primary);color:#fff;border:none;padding:6px 14px;border-radius:6px;cursor:pointer;font-size:13px;">Lưu đơn vị</button>
                </form>
            </details>
        @endif
        <table class="acc-table">
            <thead>
                <tr>
                    <th>Mã đơn vị</th>
                    <th>Tên đơn vị</th>
                    <th>Tiền tệ</th>
                    <th>Múi giờ</th>
                    <th>Trạng thái</th>
                </tr>
            </thead>
            <tbody>
                @forelse($filteredEntities as $entity)
                    <tr>
                        <td><strong>{{ $entity->code }}</strong></td>
                        <td>{{ $entity->name }}</td>
                        <td>{{ $entity->base_currency }}</td>
                        <td>{{ $entity->timezone }}</td>
                        <td>
                            <span class="acc-badge {{ $entity->is_active ? 'acc-badge-open' : 'acc-badge-closed' }}">
                                {{ $entity->is_active ? 'Hoạt động' : 'Tạm ngưng' }}
                            </span>
                        </td>
                    </tr>
                @empty
                    <tr><td colspan="5">Chưa có dữ liệu đơn vị. Hãy chạy <code>AccountingCoreSeeder</code>.</td></tr>
                @endforelse
            </tbody>
        </table>
    </section>

    <section class="acc-panel">
        <div class="acc-panel-header">
            <h2>2. Kỳ kế toán (<code>acc_periods</code>)</h2>
        </div>
        @if($canManageMasterData && $entities->isNotEmpty())
            <details style="margin-bottom:12px;">
                <summary style="cursor:pointer;font-size:13px;font-weight:600;color:var(--acc-primary);">+ Mở kỳ kế toán mới</summary>
                <form method="post" action="{{ route('modules.accounting.periods.store') }}" style="display:flex;gap:8px;flex-wrap:wrap;margin-top:10px;">
                    @csrf
                    <select name="entity_id" required class="acc-select">
                        @foreach($entities as $entity)
                            <option value="{{ $entity->id }}" @selected((int) $selectedEntityId === (int) $entity->id)>{{ $entity->code }}</option>
                        @endforeach
                    </select>
                    <input name="code" placeholder="Mã kỳ (VD: 2027-01)" required class="acc-select" style="width:150px;">
                    <input name="start_date" type="date" required class="acc-select">
                    <input name="end_date" type="date" required class="acc-select">
                    <button type="submit" style="background:var(--acc-primary);color:#fff;border:none;padding:6px 14px;border-radius:6px;cursor:pointer;font-size:13px;">Tạo kỳ</button>
                </form>
            </details>
        @endif
        <table class="acc-table">
            <thead>
                <tr>
                    <th>Đơn vị</th>
                    <th>Mã kỳ</th>
                    <th>Từ ngày</th>
                    <th>Đến ngày</th>
                    <th>Phiên bản</th>
                    <th>Trạng thái</th>
                </tr>
            </thead>
            <tbody>
                @forelse($periods as $period)
                    <tr>
                        <td>{{ $period->entity?->code }}</td>
                        <td><strong>{{ $period->code }}</strong></td>
                        <td>{{ $period->start_date?->format('d/m/Y') }}</td>
                        <td>{{ $period->end_date?->format('d/m/Y') }}</td>
                        <td>v{{ $period->version }}</td>
                        <td>
                            <span class="acc-badge {{ $period->isClosed() ? 'acc-badge-closed' : 'acc-badge-open' }}">
                                {{ $periodStatusLabels[$period->status] ?? $period->status }}
                            </span>
                        </td>
                    </tr>
                @empty
                    <tr><td colspan="6">Chưa có kỳ kế toán nào.</td></tr>
                @endforelse
            </tbody>
        </table>
    </section>

    <section class="acc-panel">
        <div class="acc-panel-header">
            <h2>3. Danh mục tài khoản TT200 (<code>acc_accounts</code>)</h2>
        </div>
        @if($canManageMasterData && $entities->isNotEmpty())
            <details style="margin-bottom:12px;">
                <summary style="cursor:pointer;font-size:13px;font-weight:600;color:var(--acc-primary);">+ Thêm tài khoản kế toán</summary>
                <form method="post" action="{{ route('modules.accounting.accounts.store') }}" style="display:flex;gap:8px;flex-wrap:wrap;margin-top:10px;">
                    @csrf
                    <select name="entity_id" required class="acc-select">
                        @foreach($entities as $entity)
                            <option value="{{ $entity->id }}" @selected((int) $selectedEntityId === (int) $entity->id)>{{ $entity->code }}</option>
                        @endforeach
                    </select>
                    <input name="code" placeholder="Số hiệu (VD: 156)" required class="acc-select" style="width:130px;">
                    <input name="name" placeholder="Tên tài khoản" required class="acc-select" style="width:220px;">
                    <select name="account_type" required class="acc-select">
                        @foreach($accountTypes as $type)
                            <option value="{{ $type }}">{{ $accountTypeLabels[$type] ?? $type }}</option>
                        @endforeach
                    </select>
                    <button type="submit" style="background:var(--acc-primary);color:#fff;border:none;padding:6px 14px;border-radius:6px;cursor:pointer;font-size:13px;">Lưu tài khoản</button>
                </form>
            </details>
        @endif
        <table class="acc-table">
            <thead>
                <tr>
                    <th>Đơn vị</th>
                    <th>Số hiệu TK</th>
                    <th>Tên tài khoản</th>
                    <th>Loại</th>
                    <th>Hạch toán</th>
                </tr>
            </thead>
            <tbody>
                @forelse($accounts as $account)
                    <tr>
                        <td>{{ $account->entity?->code }}</td>
                        <td><strong>{{ $account->code }}</strong></td>
                        <td>{{ $account->name }}</td>
                        <td><span class="acc-badge acc-badge-info">{{ $accountTypeLabels[$account->account_type] ?? $account->account_type }}</span></td>
                        <td>{{ $account->is_postable ? 'Cho phép' : 'Tài khoản tổng hợp' }}</td>
                    </tr>
                @empty
                    <tr><td colspan="5">Chưa có tài khoản kế toán nào.</td></tr>
                @endforelse
            </tbody>
        </table>
    </section>

    <section class="acc-panel">
        <div class="acc-panel-header">
            <h2>4. Nhật ký kiểm toán gần nhất (<code>acc_audit_logs</code>)</h2>
        </div>
        <table class="acc-table">
            <thead>
                <tr>
                    <th>Thời điểm</th>
                    <th>Đơn vị</th>
                    <th>Đối tượng</th>
                    <th>Hành động</th>
                    <th>Lý do</th>
                </tr>
            </thead>
            <tbody>
                @forelse($recentAudits as $log)
                    <tr>
                        <td>{{ $log->created_at?->format('d/m/Y H:i:s') }}</td>
                        <td>{{ $log->entity?->code }}</td>
                        <td>{{ $auditModelLabels[class_basename($log->auditable_type)] ?? class_basename($log->auditable_type) }} #{{ $log->auditable_id }}</td>
                        <td><strong>{{ $auditActionLabels[$log->action] ?? $log->action }}</strong></td>
                        <td>{{ $log->reason ?? '—' }}</td>
                    </tr>
                @empty
                    <tr><td colspan="5">Chưa có bản ghi nhật ký kiểm toán nào.</td></tr>
                @endforelse
            </tbody>
        </table>
    </section>
@endsection
