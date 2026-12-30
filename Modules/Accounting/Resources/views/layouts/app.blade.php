<!doctype html>
<html lang="vi">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>@yield('title', 'Phân hệ Kế toán') · ERP.Core</title>
    {{-- CSS nội bộ 100%, không phụ thuộc CDN ngoài để đảm bảo chạy ngoại tuyến (LOCAL-01..03) --}}
    <style>
        :root {
            --acc-navy: #1b365d;
            --acc-primary: #4f46e5;
            --acc-bg: #f8fafc;
            --acc-surface: #ffffff;
            --acc-border: #e2e8f0;
            --acc-text: #0f172a;
            --acc-muted: #64748b;
            --acc-success-bg: #ecfdf5;
            --acc-success-text: #065f46;
            --acc-warn-bg: #fffbeb;
            --acc-warn-text: #92400e;
            --acc-danger-bg: #fef2f2;
            --acc-danger-text: #991b1b;
        }
        * { box-sizing: border-box; }
        body {
            margin: 0;
            font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
            background: var(--acc-bg);
            color: var(--acc-text);
            line-height: 1.5;
        }
        a { color: var(--acc-primary); text-decoration: none; }
        a:hover { text-decoration: underline; }
        .acc-topbar {
            background: var(--acc-navy);
            color: #fff;
            padding: 12px 24px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
        }
        .acc-brand { font-weight: 700; font-size: 16px; color: #fff; }
        .acc-brand span { color: #93c5fd; }
        .acc-topbar-meta { display: flex; align-items: center; gap: 14px; font-size: 13px; flex-wrap: wrap; }
        .acc-pill {
            background: rgba(255,255,255,0.14);
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 12px;
        }
        .acc-logout-btn {
            background: transparent;
            border: 1px solid rgba(255,255,255,0.35);
            color: #fff;
            padding: 4px 10px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 12px;
        }
        .acc-logout-btn:hover { background: rgba(255,255,255,0.15); }
        .acc-shell {
            display: grid;
            grid-template-columns: 250px 1fr;
            min-height: calc(100vh - 52px);
        }
        .acc-sidebar {
            background: var(--acc-surface);
            border-right: 1px solid var(--acc-border);
            padding: 20px 14px;
        }
        .acc-nav-group {
            font-size: 11px;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--acc-muted);
            margin: 16px 8px 8px;
        }
        .acc-nav-group:first-child { margin-top: 0; }
        .acc-nav-link {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 8px 10px;
            border-radius: 8px;
            color: var(--acc-text);
            font-size: 13.5px;
            margin-bottom: 3px;
        }
        .acc-nav-link:hover { background: #f1f5f9; text-decoration: none; }
        .acc-nav-link.active { background: #eef2ff; color: var(--acc-primary); font-weight: 600; }
        .acc-nav-link.disabled { color: var(--acc-muted); cursor: default; }
        .acc-tag {
            font-size: 10.5px;
            padding: 2px 6px;
            border-radius: 4px;
            background: #f1f5f9;
            color: var(--acc-muted);
        }
        .acc-main { padding: 24px 28px; max-width: 1200px; width: 100%; }
        .acc-page-header { margin-bottom: 20px; }
        .acc-page-header h1 { margin: 0 0 4px; font-size: 22px; color: var(--acc-navy); }
        .acc-page-header p { margin: 0; color: var(--acc-muted); font-size: 13.5px; }
        .acc-alert {
            padding: 12px 14px;
            border-radius: 8px;
            margin-bottom: 16px;
            font-size: 13.5px;
            border: 1px solid transparent;
        }
        .acc-alert-success { background: var(--acc-success-bg); color: var(--acc-success-text); border-color: #a7f3d0; }
        .acc-alert-error { background: var(--acc-danger-bg); color: var(--acc-danger-text); border-color: #fecaca; }
        .acc-alert-warn { background: var(--acc-warn-bg); color: var(--acc-warn-text); border-color: #fde68a; }
        .acc-cards {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
            gap: 14px;
            margin-bottom: 22px;
        }
        .acc-card {
            background: var(--acc-surface);
            border: 1px solid var(--acc-border);
            border-radius: 10px;
            padding: 16px;
        }
        .acc-card-label { font-size: 12px; color: var(--acc-muted); margin-bottom: 6px; }
        .acc-card-value { font-size: 22px; font-weight: 700; color: var(--acc-navy); }
        .acc-card-sub { font-size: 12px; color: var(--acc-muted); margin-top: 4px; }
        .acc-panel {
            background: var(--acc-surface);
            border: 1px solid var(--acc-border);
            border-radius: 10px;
            padding: 18px;
            margin-bottom: 18px;
        }
        .acc-panel-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            margin-bottom: 12px;
            flex-wrap: wrap;
        }
        .acc-panel-header h2 { margin: 0; font-size: 16px; color: var(--acc-navy); }
        table.acc-table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
        table.acc-table th, table.acc-table td {
            padding: 9px 10px;
            border-bottom: 1px solid var(--acc-border);
            text-align: left;
        }
        table.acc-table th {
            background: #f8fafc;
            font-size: 12px;
            text-transform: uppercase;
            color: var(--acc-muted);
            font-weight: 600;
        }
        .acc-badge {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 999px;
            font-size: 11.5px;
            font-weight: 600;
        }
        .acc-badge-open { background: #dcfce7; color: #166534; }
        .acc-badge-closed { background: #e2e8f0; color: #334155; }
        .acc-badge-info { background: #dbeafe; color: #1e40af; }
        .acc-select {
            padding: 6px 10px;
            border: 1px solid var(--acc-border);
            border-radius: 6px;
            font-size: 13px;
            background: #fff;
        }
        @media (max-width: 820px) {
            .acc-shell { grid-template-columns: 1fr; }
            .acc-sidebar { border-right: none; border-bottom: 1px solid var(--acc-border); }
        }
    </style>
    @stack('styles')
</head>
<body>
<header class="acc-topbar">
    <div style="display:flex;align-items:center;gap:14px;">
        <a class="acc-brand" href="{{ route('modules.accounting.index') }}">ERP<span>.CORE</span> · Kế toán</a>
        <a href="/" style="color:#cbd5e1;font-size:13px;">← Ứng dụng</a>
    </div>
    <div class="acc-topbar-meta">
        <span class="acc-pill">{{ config('accounting_options.default_currency', 'VND') }} · {{ config('accounting_options.timezone', 'Asia/Ho_Chi_Minh') }}</span>
        @auth
            <span>{{ auth()->user()->name }}</span>
            <form method="post" action="{{ route('logout') }}" style="margin:0;">
                @csrf
                <button type="submit" class="acc-logout-btn">Đăng xuất</button>
            </form>
        @endauth
    </div>
</header>

<div class="acc-shell">
    <aside class="acc-sidebar" aria-label="Điều hướng phân hệ Kế toán">
        <div class="acc-nav-group">Nền tảng lõi (TV1)</div>
        <a class="acc-nav-link {{ request()->routeIs('modules.accounting.index') ? 'active' : '' }}"
           href="{{ route('modules.accounting.index') }}">
            <span>Tổng quan &amp; Danh mục</span>
            <span class="acc-tag">Lõi</span>
        </a>

        <div class="acc-nav-group">Nghiệp vụ kế toán</div>
        <span class="acc-nav-link disabled">
            <span>Bút toán thủ công</span>
            <span class="acc-tag">MF-01 · TV2</span>
        </span>
        <span class="acc-nav-link disabled">
            <span>Công nợ hóa đơn</span>
            <span class="acc-tag">MF-02 · TV2</span>
        </span>
        <span class="acc-nav-link disabled">
            <span>Chi trả nhà cung cấp</span>
            <span class="acc-tag">MF-03 · TV3</span>
        </span>
        <span class="acc-nav-link disabled">
            <span>Đối soát ngân hàng</span>
            <span class="acc-tag">MF-04 · TV3</span>
        </span>
        <span class="acc-nav-link disabled">
            <span>Khóa kỳ &amp; Báo cáo</span>
            <span class="acc-tag">MF-05 · TV1</span>
        </span>

        <div class="acc-nav-group">Trí tuệ nhân tạo nội bộ</div>
        <span class="acc-nav-link disabled">
            <span>Gợi ý đối soát</span>
            <span class="acc-tag">AI-01 · TV4</span>
        </span>
        <span class="acc-nav-link disabled">
            <span>Dự báo dòng tiền</span>
            <span class="acc-tag">AI-02 · TV5</span>
        </span>

        <div class="acc-nav-group">Tham khảo &amp; Thực hành</div>
        <a class="acc-nav-link" href="{{ url('/modules/accounting/examples') }}">
            <span>Vùng thực hành mẫu</span>
            <span class="acc-tag">Sandbox</span>
        </a>
    </aside>

    <main class="acc-main">
        @if(session('status'))
            <div class="acc-alert acc-alert-success" role="status">{{ session('status') }}</div>
        @endif

        @if(isset($errors) && $errors->any())
            <div class="acc-alert acc-alert-error" role="alert">
                <strong>Dữ liệu chưa hợp lệ:</strong>
                <ul style="margin:6px 0 0 18px;padding:0;">
                    @foreach($errors->all() as $error)
                        <li>{{ $error }}</li>
                    @endforeach
                </ul>
            </div>
        @endif

        @yield('content')
    </main>
</div>

@stack('scripts')
</body>
</html>
