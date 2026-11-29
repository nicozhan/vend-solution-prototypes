#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成「现制商品 v2」两个静态原型页（不覆盖 v1）：
  recipe2-list.html    -> 现制商品列表（显示适配机型数）
  recipe2-detail.html  -> 现制商品详情抽屉（机型维度参数）

与 v1 的差别：
  1. 机型 = 品牌单选 + 同品牌型号多选（跨品牌不支持）
  2. 商品级字段（图片/名称/价格/分类）只有一份，机型级字段（杯型/温度/工序）每台一套
  3. 参数字段集由机型 BOM 决定，不是一个固定列模板
  4. 杯型与温度支持机型级裁剪

母版沿用 build_recipe_pages.py 已提取的 HEAD / ASIDE / EXTRA_CSS（同一份线上快照）。
"""
import json
from pathlib import Path

from build_recipe_pages import (HEAD, ASIDE, EXTRA_CSS, V_SHELL, V_PAGE,
                                V_DRAWER, V_PAGER, V_OPS, CAT_LABEL, STATUS_LABEL)

ROOT = Path(__file__).resolve().parent

# ---------- 机型库（与物模型 02 机型 / 05 BOM 对应） ----------
COMP_NAME = {
    'C-GRD-01': '研磨器', 'C-BRW-01': '咖啡冲煮', 'C-MLK-01': '蒸汽奶路',
    'C-MIX-01': '粉料搅拌', 'C-MIX-02': '腔内搅拌', 'C-WTR-01': '水路',
    'C-SYR-01': '糖浆泵', 'C-LFT-01': '升降机构',
}

MODELS = [
    dict(id='MDL-WSD-1008', brand='WSD', name='WSD 1008',
         comps=['C-GRD-01', 'C-BRW-01', 'C-MIX-01', 'C-MLK-01', 'C-WTR-01'],
         cap='粉料 + 研磨 + 蒸汽奶路'),
    dict(id='MDL-WSD-1008P', brand='WSD', name='WSD 1008 Pro',
         comps=['C-GRD-01', 'C-BRW-01', 'C-MIX-01', 'C-MLK-01', 'C-WTR-01', 'C-SYR-01'],
         cap='粉料 + 研磨 + 蒸汽奶路 + 糖浆泵'),
    dict(id='MDL-TCN-S3', brand='TCN', name='TCN S3',
         comps=['C-GRD-01', 'C-BRW-01', 'C-MLK-01', 'C-WTR-01'],
         cap='研磨 + 蒸汽奶路（无粉料搅拌）'),
    dict(id='MDL-TCN-S5', brand='TCN', name='TCN S5',
         comps=['C-GRD-01', 'C-BRW-01', 'C-MIX-01', 'C-MLK-01', 'C-WTR-01'],
         cap='研磨 + 蒸汽奶路 + 粉料搅拌'),
    dict(id='MDL-SMD-001', brand='Smooder', name='Smooder 001',
         comps=['C-MIX-02', 'C-WTR-01', 'C-LFT-01', 'C-CLN-03'],
         cap='腔内搅拌（无研磨 / 无蒸汽）'),
]
MODEL_MAP = {m['id']: m for m in MODELS}
BRANDS = ['WSD', 'TCN', 'Smooder']

CUPS = [('tall', 'Tall', 355), ('grande', 'Grande', 473), ('venti', 'Venti', 591)]
CUP_NAME = {c[0]: c[1] for c in CUPS}
TEMP_LABEL = {'HOT': '热', 'ICE': '冰'}


# ---------- 字段集：由机型 BOM 决定，不是一个固定模板 ----------
F_GPS = [dict(k='gps', l='出料速度 (g/s)'), dict(k='gap', l='出水间隔 (s)')]
F_PUMP = [dict(k='pump', l='泵速 (%)'), dict(k='gap', l='出水间隔 (s)')]
F_MIX = [dict(k='pulse', l='搅拌脉冲 (次)'), dict(k='lift', l='升降档位')]


def st(name, code, amount, unit, hot=0, cold=0, gps=None, pump=None, gap=None,
       pulse=None, lift=None, kind='material', water=False):
    return dict(name=name, code=code, amount=amount, unit=unit, hot=hot, cold=cold,
                gps=gps, pump=pump, gap=gap, pulse=pulse, lift=lift, kind=kind,
                water=water)


def scale(step, f):
    c = dict(step)
    if step['kind'] == 'action':
        return c
    if not step.get('water'):
        c['amount'] = round(step['amount'] * f, 1)
    if step.get('hot'):
        c['hot'] = int(round(step['hot'] * f / 5.0) * 5)
    if step.get('cold'):
        c['cold'] = int(round(step['cold'] * f / 5.0) * 5)
    return c


def variant(model, cups, temps, fields, hot_steps, ice_steps, pers=None, addons=None):
    """一个变体 = 商品 × 机型。内部仍按 杯型 × 温度 拆工序。"""
    steps = {}
    for cid, _cn, ml in CUPS:
        if cid not in cups:
            continue
        f = ml / 355.0
        for tk in temps:
            base = hot_steps if tk == 'HOT' else ice_steps
            if not base:
                continue
            steps['%s|%s' % (cid, tk)] = [scale(x, f) for x in base]
    return dict(model=model, cups=cups, temps=temps, fields=fields,
                steps=steps, pers=pers or {}, addons=addons or [])


# ---------- 商品库 ----------
PRODUCTS = {
    'RCP-015': dict(
        name='抹茶拿铁', cat='TEA', price=18.0, status='ACTIVE', scope='全局',
        updated='2026/11/24', need=['C-WTR-01'],
        variants=[
            variant('MDL-WSD-1008', ['tall', 'grande', 'venti'], ['HOT', 'ICE'], F_GPS,
                    [st('抹茶粉', 'TEA-02', 6, 'g', gps=6),
                     st('热水', 'WTR-01', 0, 'ml', hot=60, gap=6, water=True),
                     st('蒸汽牛奶', 'MLK-01', 200, 'ml', gps=18)],
                    [st('抹茶粉', 'TEA-02', 6, 'g', gps=6),
                     st('冷水', 'WTR-01', 0, 'ml', cold=50, gap=6, water=True),
                     st('冷牛奶', 'MLK-01', 180, 'ml', gps=18)],
                    pers={'tall|HOT': [
                        dict(title='抹茶粉', options=[dict(label='浓郁', delta='+2', unit='g'),
                                                  dict(label='清淡', delta='-2', unit='g')]),
                        dict(title='蒸汽牛奶', options=[dict(label='多加奶', delta='+30', unit='ml'),
                                                   dict(label='少奶', delta='-30', unit='ml')]),
                    ]},
                    addons=[dict(name='燕麦奶', code='MLK-04', amount=150, unit='ml', price=4.0),
                            dict(name='浓缩咖啡', code='ESP-01', amount=30, unit='ml', price=3.0)]),
            variant('MDL-TCN-S3', ['tall', 'grande', 'venti'], ['HOT', 'ICE'], F_PUMP,
                    [st('抹茶液', 'TEA-06', 40, 'ml', pump=45),
                     st('热水', 'WTR-01', 0, 'ml', hot=60, gap=6, water=True),
                     st('蒸汽牛奶', 'MLK-01', 200, 'ml', pump=40)],
                    [st('抹茶液', 'TEA-06', 40, 'ml', pump=45),
                     st('冷水', 'WTR-01', 0, 'ml', cold=50, gap=6, water=True),
                     st('冷牛奶', 'MLK-01', 180, 'ml', pump=40)],
                    addons=[dict(name='燕麦奶', code='MLK-04', amount=150, unit='ml', price=4.0)]),
            variant('MDL-SMD-001', ['tall', 'grande'], ['ICE'], F_MIX,
                    None,
                    [st('抹茶粉', 'TEA-02', 6, 'g'),
                     st('冷水', 'WTR-01', 0, 'ml', cold=200, water=True),
                     st('腔内搅拌 · 合罩 → 搅拌 → 升罩', 'ACT-MIX', 0, '', pulse=12, lift=3, kind='action')],
                    addons=[]),
        ]),
    'RCP-011': dict(
        name='香浓巧克力', cat='COFFEE', price=18.0, status='ACTIVE', scope='全局',
        updated='2026/11/24', need=['C-BRW-01', 'C-MLK-01'],
        variants=[
            variant('MDL-WSD-1008', ['tall', 'grande', 'venti'], ['HOT', 'ICE'], F_GPS,
                    [st('巧克力粉', 'CHC-01', 25, 'g', gps=12),
                     st('浓缩咖啡', 'ESP-01', 30, 'ml', gps=8),
                     st('热水', 'WTR-01', 0, 'ml', hot=180, gap=8, water=True),
                     st('全脂牛奶', 'MLK-01', 150, 'ml', gps=18),
                     st('香草糖浆', 'SYR-02', 8, 'g', gps=10)],
                    [st('巧克力粉', 'CHC-01', 25, 'g', gps=12),
                     st('浓缩咖啡', 'ESP-01', 30, 'ml', gps=8),
                     st('冷水', 'WTR-01', 0, 'ml', cold=140, gap=8, water=True),
                     st('全脂牛奶', 'MLK-01', 90, 'ml', gps=18),
                     st('香草糖浆', 'SYR-02', 8, 'g', gps=10)],
                    pers={'tall|HOT': [
                        dict(title='巧克力粉', options=[dict(label='浓郁', delta='+5', unit='g'),
                                                  dict(label='清爽', delta='-5', unit='g')]),
                    ]},
                    addons=[dict(name='浓缩咖啡', code='ESP-01', amount=30, unit='ml', price=3.0),
                            dict(name='燕麦奶', code='MLK-04', amount=150, unit='ml', price=4.0)]),
            variant('MDL-TCN-S3', ['tall', 'grande', 'venti'], ['HOT', 'ICE'], F_PUMP,
                    [st('巧克力粉', 'CHC-01', 25, 'g', pump=30),
                     st('浓缩咖啡', 'ESP-01', 30, 'ml', pump=35),
                     st('热水', 'WTR-01', 0, 'ml', hot=180, gap=8, water=True),
                     st('全脂牛奶', 'MLK-01', 150, 'ml', pump=40),
                     st('香草糖浆', 'SYR-02', 8, 'g', pump=25)],
                    [st('巧克力粉', 'CHC-01', 25, 'g', pump=30),
                     st('浓缩咖啡', 'ESP-01', 30, 'ml', pump=35),
                     st('冷水', 'WTR-01', 0, 'ml', cold=140, gap=8, water=True),
                     st('全脂牛奶', 'MLK-01', 90, 'ml', pump=40),
                     st('香草糖浆', 'SYR-02', 8, 'g', pump=25)],
                    addons=[dict(name='浓缩咖啡', code='ESP-01', amount=30, unit='ml', price=3.0)]),
        ]),
    'RCP-004': dict(
        name='拿铁', cat='COFFEE', price=16.0, status='ACTIVE', scope='全局',
        updated='2026/11/20', need=['C-BRW-01', 'C-MLK-01'],
        variants=[
            variant('MDL-WSD-1008', ['tall', 'grande', 'venti'], ['HOT'], F_GPS,
                    [st('浓缩咖啡', 'ESP-01', 30, 'ml', gps=8),
                     st('蒸汽牛奶', 'MLK-01', 180, 'ml', gps=18),
                     st('奶泡', 'MLK-01', 40, 'ml', gps=12)],
                    None),
            variant('MDL-TCN-S3', ['tall', 'grande'], ['HOT'], F_PUMP,
                    [st('浓缩咖啡', 'ESP-01', 30, 'ml', pump=35),
                     st('蒸汽牛奶', 'MLK-01', 180, 'ml', pump=40),
                     st('奶泡', 'MLK-01', 40, 'ml', pump=30)],
                    None),
        ]),
    'RCP-018': dict(
        name='茉莉绿茶', cat='TEA', price=11.0, status='ACTIVE', scope='全局',
        updated='2026/11/05', need=['C-WTR-01'],
        variants=[
            variant('MDL-WSD-1008', ['tall', 'grande', 'venti'], ['HOT'], F_GPS,
                    [st('茉莉绿茶包', 'TEA-05', 1, '包'),
                     st('热水', 'WTR-01', 0, 'ml', hot=320, gap=10, water=True)],
                    None),
        ]),
    'RCP-008': dict(
        name='卡布奇诺', cat='COFFEE', price=17.0, status='DRAFT', scope='香港运营中心',
        updated='2026/11/17', need=['C-BRW-01', 'C-MLK-01'],
        variants=[
            variant('MDL-WSD-1008', ['tall', 'grande'], ['HOT'], F_GPS,
                    [st('浓缩咖啡', 'ESP-01', 30, 'ml', gps=8),
                     st('蒸汽牛奶', 'MLK-01', 120, 'ml', gps=18),
                     st('奶泡', 'MLK-01', 90, 'ml', gps=10)],
                    None),
            variant('MDL-TCN-S3', ['tall', 'grande'], ['HOT'], F_PUMP,
                    [st('浓缩咖啡', 'ESP-01', 30, 'ml', pump=35),
                     st('蒸汽牛奶', 'MLK-01', 120, 'ml', pump=40),
                     st('奶泡', 'MLK-01', 90, 'ml', pump=28)],
                    None),
        ]),
    'RCP-020': dict(
        name='焦糖玛奇朵', cat='COFFEE', price=21.0, status='DRAFT', scope='全局',
        updated='2026/11/12', need=['C-BRW-01', 'C-MLK-01', 'C-SYR-01'],
        variants=[
            variant('MDL-WSD-1008P', ['grande', 'venti'], ['HOT', 'ICE'], F_GPS,
                    [st('浓缩咖啡', 'ESP-01', 40, 'ml', gps=8),
                     st('焦糖糖浆', 'SYR-05', 12, 'g', gps=10),
                     st('蒸汽牛奶', 'MLK-01', 200, 'ml', gps=18)],
                    [st('浓缩咖啡', 'ESP-01', 40, 'ml', gps=8),
                     st('焦糖糖浆', 'SYR-05', 12, 'g', gps=10),
                     st('冷牛奶', 'MLK-01', 160, 'ml', gps=18)]),
        ]),
}

for code, p in PRODUCTS.items():
    p['code'] = code
    p['variants'].sort(key=lambda v: (BRANDS.index(MODEL_MAP[v['model']]['brand']),
                                      [m['id'] for m in MODELS].index(v['model'])))
    p['models'] = [v['model'] for v in p['variants']]


def variant_of(code, model_id):
    p = PRODUCTS.get(code)
    if not p:
        return None
    for v in p['variants']:
        if v['model'] == model_id:
            return v
    return None


# ---------- 每台机型对某商品的支持判定 ----------
def capability(code, model_id):
    """返回 (是否可用, 缺失组件名列表, 已配置变体或 None)"""
    p = PRODUCTS[code]
    m = MODEL_MAP[model_id]
    miss = [COMP_NAME[c] for c in p['need'] if c not in m['comps']]
    return (not miss), miss, variant_of(code, model_id)


CAP_JSON = {}
for _code, _p in PRODUCTS.items():
    CAP_JSON[_code] = {}
    for _m in MODELS:
        ok, miss, v = capability(_code, _m['id'])
        CAP_JSON[_code][_m['id']] = dict(ok=ok, miss=miss, configured=bool(v),
                                         cups=(len(v['cups']) if v else 0))

# ---------- 列表 ----------
LIST_ROWS = []
for _code, _p in PRODUCTS.items():
    _names = [MODEL_MAP[m]['name'] for m in _p['models']]
    LIST_ROWS.append((_code, _p['name'], _p['cat'], _names, _p['status'],
                      _p['updated'], _p['scope']))


def rows_html():
    out = []
    for code, name, cat, models, status, updated, scope in LIST_ROWS:
        badge = 'status-badge--active' if status == 'ACTIVE' else 'status-badge--draft'
        first = models[0] if models else '—'
        more = (' <span class="v2-more">+%d</span>' % (len(models) - 1)) if len(models) > 1 else ''
        tip = '、'.join(models) if models else '未关联机型'
        out.append('''        <tr data-v-{v}="">
          <td data-v-{v}="" class="name-td">
            <div data-v-{v}="" class="name-cell">
              <span data-v-{v}="" class="recipe-row-image-slot"></span>
              <button data-v-{v}="" type="button" class="name-link" data-code="{code}">{name}</button>
              <span data-v-{v}="" class="name-code">{code}</span>
            </div>
          </td>
          <td data-v-{v}="">{cat}</td>
          <td data-v-{v}="" class="col-machine"><span data-v-{v}="" class="machine-text" title="{tip}">{first}{more}</span></td>
          <td data-v-{v}=""><span data-v-{v}="" class="v2-vcount">{n} 套参数</span></td>
          <td data-v-{v}=""><span data-v-{v}="" class="status-badge {badge}">{sl}</span></td>
          <td data-v-{v}=""><span data-v-{v}="" class="muted-text">{updated}</span></td>
          <td data-v-{v}="">{scope}</td>
          <td data-v-{v}="" class="col-actions col-actions--adaptive">
            <div data-v-{ops}="" class="operation-menu">
              <div data-v-{ops}="" class="operation-visible">
                <button data-v-{ops}="" type="button" class="action-btn" data-edit="{code}">编辑</button>
                <div data-v-{ops}="" class="operation-more">
                  <button data-v-{ops}="" type="button" class="icon-btn" aria-label="更多操作" data-more="{code}">⋯</button>
                </div>
              </div>
            </div>
          </td>
        </tr>'''.format(v=V_PAGE, ops=V_OPS, code=code, name=name, cat=CAT_LABEL[cat],
                          tip=tip, first=first, more=more, n=len(models),
                          badge=badge, sl=STATUS_LABEL[status],
                          updated=updated, scope=scope))
    return '\n'.join(out)


TABLE_HEAD = '\n'.join(
    '                <th data-v-%s="">%s</th>' % (V_PAGE, h)
    for h in ['商品名称', '分类', '机型', '参数套数', '状态', '更新日期', '生效范围', '操作']
)

MAIN = '''      <main data-v-{shell}="" class="el-main main main--viewport">
        <div data-v-{page}="" class="recipe-page">
          <header data-v-{page}="" class="page-header">
            <div data-v-{page}="" class="page-header__text">
              <p data-v-{page}="" class="page-label">RECIPE LIBRARY</p>
              <h1 data-v-{page}="" class="page-title">现制商品</h1>
              <p data-v-{page}="" class="page-description">一个商品可适配多台机型，每台机型独立配置制作参数。</p>
            </div>
            <button data-v-{page}="" type="button" class="primary-btn" id="btnCreate">＋ 创建现制商品</button>
          </header>

          <section data-v-{page}="" class="panel panel-overflow-safe">
            <div data-v-{page}="" class="filter-panel">
              <div data-v-{page}="" class="filter-toolbar">
                <label data-v-{page}="" class="filter-search">
                  <svg data-v-{page}="" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><circle cx="7" cy="7" r="4.25" fill="none" stroke="currentColor" stroke-width="1.4"></circle><path d="M10.2 10.2L13 13" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"></path></svg>
                  <input data-v-{page}="" id="kw" type="search" placeholder="输入商品名称搜索" aria-label="输入商品名称搜索">
                </label>
                <button data-v-{page}="" type="button" class="filter-funnel is-on" aria-expanded="true" aria-label="显示或隐藏筛选项" id="btnFunnel">
                  <svg data-v-{page}="" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M4 5h16l-6.2 7.2V19l-3.6 2v-8.8L4 5z"></path></svg>
                </button>
                <button data-v-{page}="" type="button" class="list-refresh-button" aria-label="刷新" title="刷新" id="btnRefresh">
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 7v5h-5M20 12a8 8 0 1 0-2.3 5.7M20 12a8 8 0 0 0-2.3-5.7"></path></svg>
                </button>
              </div>
              <div data-v-{page}="" class="filter-chip-row" id="chipRow">
                <div data-v-{page}="" class="filter-chip-wrap">
                  <button data-v-{page}="" type="button" class="filter-chip" aria-expanded="false" data-filter="machine">
                    <span data-v-{page}="">品牌 / 机型</span>
                    <svg data-v-{page}="" class="filter-chip__arrow" viewBox="0 0 12 12" width="12" height="12" aria-hidden="true"><path fill="currentColor" d="M3 4.5L6 7.5L9 4.5"></path></svg>
                  </button>
                  <div class="rp-popover" data-pop="machine" hidden>
                    <label><input type="checkbox" value="WSD"> WSD</label>
                    <label><input type="checkbox" value="TCN"> TCN</label>
                    <label><input type="checkbox" value="Smooder"> Smooder</label>
                  </div>
                </div>
                <div data-v-{page}="" class="filter-chip-wrap">
                  <button data-v-{page}="" type="button" class="filter-chip" aria-expanded="false" aria-label="租户" data-filter="scope">
                    <span data-v-{page}="">租户</span>
                    <svg data-v-{page}="" class="filter-chip__arrow" viewBox="0 0 12 12" width="12" height="12" aria-hidden="true"><path fill="currentColor" d="M3 4.5L6 7.5L9 4.5"></path></svg>
                  </button>
                  <div class="rp-popover" data-pop="scope" hidden>
                    <label><input type="checkbox" value="全局"> 全局</label>
                    <label><input type="checkbox" value="香港运营中心"> 香港运营中心</label>
                  </div>
                </div>
                <button data-v-{page}="" type="button" class="filter-clear-all" id="btnClear">清除过滤条件</button>
              </div>
            </div>

            <div data-v-{page}="" class="table-frame">
              <div data-v-{page}="" class="table-wrap table-wrap-overflow-safe">
                <table data-v-{page}="" class="recipe-table">
                  <thead data-v-{page}="">
                    <tr data-v-{page}="">
{table_head}
                    </tr>
                  </thead>
                  <tbody data-v-{page}="" id="rows">
{rows}
                  </tbody>
                </table>
              </div>
            </div>

            <div data-v-{pager}="" class="table-pagination">
              <span data-v-{pager}="" class="table-pagination__range" id="pagerRange">显示 1-{n} / {n} 个商品</span>
              <div data-v-{pager}="" class="table-pagination__controls">
                <button data-v-{pager}="" type="button" class="page-btn" disabled>‹</button>
                <button data-v-{pager}="" type="button" class="page-btn page-btn--active">1</button>
                <button data-v-{pager}="" type="button" class="page-btn" disabled>›</button>
              </div>
            </div>
          </section>
        </div>
      </main>'''.format(shell=V_SHELL, page=V_PAGE, pager=V_PAGER,
                       table_head=TABLE_HEAD, rows=rows_html(), n=len(LIST_ROWS))

# ---------- 抽屉 ----------
DRAWER = '''  <div class="el-overlay is-drawer el-modal-drawer" id="drawerOverlay" style="z-index:2002">
    <div class="recipe-drawer-root el-drawer rtl" role="dialog" aria-modal="true" aria-labelledby="drawerTitle" style="width: min(740px, 100vw);">
      <span class="el-drawer__sr-focus" tabindex="-1"></span>
      <div class="el-drawer__body">
        <div data-v-{d}="" class="recipe-drawer">
          <header data-v-{d}="" class="drawer-header">
            <div data-v-{d}="" class="drawer-header__text">
              <p data-v-{d}="" class="drawer-label">现制商品详情</p>
              <h2 data-v-{d}="" class="drawer-title" id="drawerTitle">抹茶拿铁</h2>
              <p data-v-{d}="" class="drawer-subtitle" id="drawerSubtitle">茶 · RCP-015</p>
            </div>
            <button data-v-{d}="" type="button" class="close-btn" aria-label="关闭" id="btnCloseDrawer">×</button>
          </header>

          <nav data-v-{d}="" class="drawer-tabs">
            <button data-v-{d}="" type="button" class="drawer-tab drawer-tab--active" data-tab="basic">基本信息</button>
            <button data-v-{d}="" type="button" class="drawer-tab" data-tab="process">制作流程<span class="v2-tab-count" id="tabCount">0</span></button>
          </nav>

          <div data-v-{d}="" class="drawer-body" id="drawerBody">
            <section data-v-{d}="" class="section-card" data-pane="basic">
              <div data-v-{d}="" class="section-card__head">
                <h3 data-v-{d}="" class="section-card__title">商品信息</h3>
                <p data-v-{d}="" class="section-card__desc">以下字段对所有机型统一生效，只需填写一次。</p>
              </div>
              <div data-v-{d}="" class="field-grid">
                <label data-v-{d}="" class="field">
                  <span data-v-{d}="" class="field__label">商品名称 <span data-v-{d}="" class="field__required" aria-hidden="true">*</span></span>
                  <input data-v-{d}="" type="text" class="field__input" id="fName" readonly>
                </label>
                <label data-v-{d}="" class="field">
                  <span data-v-{d}="" class="field__label">商品编码</span>
                  <input data-v-{d}="" type="text" class="field__input recipe-code" id="fCode" readonly>
                </label>
              </div>
              <label data-v-{d}="" class="field recipe-base-price">
                <span data-v-{d}="" class="field__label">价格 <span class="v2-hint">所有机型统一价</span></span>
                <div data-v-{d}="" class="recipe-price-input">
                  <input data-v-{d}="" type="number" class="field__input" id="fPrice" readonly>
                  <span id="fCurrency">CNY</span>
                </div>
              </label>
              <div data-v-{d}="" class="recipe-image-field">
                <span data-v-{d}="" class="field__label">商品图片</span>
                <span data-v-{d}="" class="machine-placeholder">未上传图片</span>
                <small data-v-{d}="" class="machine-placeholder">建议 1:1 正方形，JPG / PNG / WebP，最大 5 MB</small>
              </div>
            </section>

            <section data-v-{d}="" class="section-card v2-model-sec" data-pane="basic">
              <div data-v-{d}="" class="section-card__head">
                <h3 data-v-{d}="" class="section-card__title">适用机型</h3>
                <p data-v-{d}="" class="section-card__desc">先选品牌，再勾选该品牌下的型号。跨品牌不支持混选；切换品牌会清空其他品牌已选型号。</p>
              </div>

              <div class="v2-brands" id="brandChips"></div>
              <div class="v2-models" id="modelList"></div>
              <div class="v2-selbar" id="selBar"></div>
            </section>

          <div data-v-{d}="" class="process-tab" data-pane="process" hidden>
            <div class="v2-mtabs" id="modelTabs"></div>
            <div id="variantPane"></div>
          </div>
          </div>

          <footer data-v-{d}="" class="drawer-footer">
            <div data-v-{d}="" class="recipe-footer-status">
              <span>商品状态</span>
              <button data-v-{d}="" type="button" class="switch switch--sm" id="switchStatus" aria-pressed="true"><span data-v-{d}="" class="switch__thumb"></span></button>
              <span data-v-{d}="" class="recipe-status-badge is-enabled" id="statusBadge">启用</span>
            </div>
            <button data-v-{d}="" type="button" class="footer-btn footer-btn--outline" id="btnCancel">取消</button>
            <button data-v-{d}="" type="button" class="footer-btn footer-btn--primary" id="btnSave">保存</button>
          </footer>
        </div>
      </div>
    </div>
  </div>'''.format(d=V_DRAWER)

# ---------- v2 样式 ----------
CSS2 = '''
<style>
  /* ===== 现制商品 v2：机型维度 ===== */
  .v2-hint{font-size:11.5px;color:#9aa7ba;font-weight:400;margin-left:6px}
  .v2-more{display:inline-block;margin-left:4px;padding:0 5px;border-radius:9px;background:#eef4fb;
    color:#3b7fc4;font-size:11px;font-weight:600;line-height:16px}
  .v2-vcount{font-size:12.5px;color:#4a5a70;font-variant-numeric:tabular-nums}
  .v2-tab-count{display:inline-block;min-width:16px;height:16px;margin-left:6px;padding:0 4px;
    border-radius:8px;background:#409eff;color:#fff;font-size:10.5px;line-height:16px;text-align:center}

  .v2-brands{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}
  .v2-bchip{appearance:none;border:1px solid #d9e1ec;background:#fff;border-radius:8px;
    padding:7px 14px;font-family:inherit;font-size:13px;font-weight:600;color:#3d4c62;cursor:pointer;
    transition:border-color .12s,background .12s,color .12s}
  .v2-bchip:hover{border-color:#9dc4ea}
  .v2-bchip.is-on{border-color:#409eff;background:#ecf5ff;color:#1a6fc4}
  .v2-bchip.is-off{color:#b6c0cd;border-color:#e8edf3;background:#fafbfc;cursor:not-allowed}

  .v2-models{display:flex;flex-direction:column;gap:8px}
  .v2-mrow{display:flex;align-items:flex-start;gap:10px;padding:11px 13px;border:1px solid #e3e9f1;
    border-radius:8px;background:#fff;transition:border-color .12s,background .12s}
  .v2-mrow.is-on{border-color:#409eff;background:#f7fbff}
  .v2-mrow.is-off{background:#fafbfc;border-color:#edf1f6}
  .v2-mcheck{appearance:none;width:15px;height:15px;margin-top:2px;border:1.5px solid #c2cddb;
    border-radius:3px;background:#fff;cursor:pointer;flex:0 0 auto;position:relative}
  .v2-mcheck:checked{background:#409eff;border-color:#409eff}
  .v2-mcheck:checked::after{content:"";position:absolute;left:4px;top:1px;width:4px;height:8px;
    border:solid #fff;border-width:0 2px 2px 0;transform:rotate(45deg)}
  .v2-mcheck:disabled{background:#f0f3f7;border-color:#dfe5ee;cursor:not-allowed}
  .v2-mmain{flex:1 1 auto;min-width:0}
  .v2-mname{display:flex;align-items:center;gap:8px;font-size:13.5px;font-weight:600;color:#26364a}
  .v2-mcap{font-size:12px;color:#7e8da1;margin-top:3px;line-height:1.5}
  .v2-mtag{display:inline-flex;align-items:center;height:20px;padding:0 7px;border-radius:10px;
    font-size:11px;font-weight:600;white-space:nowrap}
  .v2-mtag.ok{background:#e8f6ec;color:#2f8a48}
  .v2-mtag.todo{background:#fff5e6;color:#b47818}
  .v2-mtag.miss{background:#fdecec;color:#c24545}
  .v2-miss{font-size:12px;color:#c24545;margin-top:4px;line-height:1.5}

  .v2-selbar{margin-top:12px;padding:10px 13px;border-radius:8px;background:#f2f7fd;
    border:1px solid #dceafb;font-size:12.5px;color:#2f5d8e;line-height:1.6}
  .v2-selbar b{color:#1a6fc4;font-variant-numeric:tabular-nums}

  .v2-mtabs{display:flex;gap:8px;padding:2px 0 14px;overflow-x:auto;border-bottom:1px solid #e6ebf2;margin-bottom:14px}
  .v2-mtab{appearance:none;flex:0 0 auto;border:1px solid #e0e7f0;background:#fff;border-radius:8px;
    padding:8px 13px;font-family:inherit;font-size:12.5px;font-weight:600;color:#4a5a70;cursor:pointer;
    display:flex;align-items:center;gap:7px;transition:border-color .12s,background .12s}
  .v2-mtab:hover{border-color:#b7d4ef}
  .v2-mtab.is-on{border-color:#409eff;background:#ecf5ff;color:#1a6fc4}
  .v2-dot{width:6px;height:6px;border-radius:50%;background:#d0d8e3}
  .v2-dot.ok{background:#3fae63}
  .v2-dot.todo{background:#e5a53c}

  .v2-cut{margin-top:10px;padding:8px 11px;border-radius:7px;background:#fbfcfd;border:1px dashed #e0e7f0;
    font-size:12px;color:#8b9ab0;line-height:1.6}
  .v2-cut b{color:#5d6d82;font-weight:600}

  .v2-empty{padding:26px 16px;border:1px dashed #dbe3ee;border-radius:10px;background:#fbfcfe;text-align:center}
  .v2-empty p{font-size:13px;color:#61728a;line-height:1.7}
  .v2-empty button{margin-top:12px;appearance:none;border:1px solid #409eff;background:#fff;
    color:#1a6fc4;border-radius:7px;padding:6px 14px;font-family:inherit;font-size:12.5px;
    font-weight:600;cursor:pointer}
  .v2-empty button:hover{background:#ecf5ff}
  .v2-tbl-note{font-size:11.5px;color:#93a1b4;margin-top:8px;line-height:1.6}
  .v2-toast{position:fixed;left:50%;bottom:46px;transform:translateX(-50%);z-index:3000;
    padding:9px 18px;border-radius:8px;background:rgba(28,40,56,.92);color:#fff;font-size:13px;
    opacity:0;pointer-events:none;transition:opacity .18s}
  .v2-toast.is-on{opacity:1}
</style>'''


def build(title, drawer=False):
    head = HEAD.replace('__TITLE__', title) + EXTRA_CSS + CSS2
    body = '''<body>
<div class="rp-banner">静态原型 v2 · 现制商品（多机型参数）· 数据为演示种子，未覆盖 v1 页面</div>
  <div id="app" data-v-app="">
    <section data-v-{shell}="" class="el-container layout" style="--app-sidebar-width: 280px;">
{aside}
      <section data-v-{shell}="" class="el-container content-shell">
{main}
      </section>
    </section>
  </div>
{drawer}
  <div class="v2-toast" id="v2Toast"></div>
  <script>window.RP2 = {data};</script>
  <script>{script}</script>
</body>
</html>'''.format(shell=V_SHELL, aside=ASIDE, main=MAIN,
                   drawer=('  ' + DRAWER) if drawer else '',
                   data=json.dumps({'products': PRODUCTS, 'models': MODELS,
                                    'brands': BRANDS, 'cups': CUPS,
                                    'caps': CAP_JSON, 'tempLabel': TEMP_LABEL},
                                   ensure_ascii=False),
                   script=SCRIPT)
    return head + '\n' + body


SCRIPT = r'''
(function () {
  var DB = window.RP2 || {products:{}, models:[], brands:[], cups:[], caps:{}, tempLabel:{}};
  var V = 'data-v-9ea2e778';

  function esc(v) {
    return String(v == null ? '' : v).replace(/[&<>"]/g, function (c) {
      return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];
    });
  }
  function $(id) { return document.getElementById(id); }
  var toastTimer;
  function toast(msg) {
    var t = $('v2Toast');
    if (!t) return;
    t.textContent = msg;
    t.classList.add('is-on');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.classList.remove('is-on'); }, 1600);
  }

  /* ---------------- 列表页 ---------------- */
  var rowsBox = $('rows');
  function applyListFilter() {
    if (!rowsBox) return;
    var q = ($('kw').value || '').trim().toLowerCase();
    var picked = [];
    document.querySelectorAll('.rp-popover input:checked').forEach(function (i) { picked.push(i.value); });
    var visible = 0;
    rowsBox.querySelectorAll('tr').forEach(function (tr) {
      var txt = tr.textContent.toLowerCase();
      var okQ = !q || txt.indexOf(q) >= 0;
      var okF = true;
      if (picked.length) {
        var cells = tr.children;
        var brandTxt = cells[2].textContent;
        var scope = cells[6].textContent.trim();
        okF = picked.some(function (k) { return brandTxt.indexOf(k) >= 0 || scope === k; });
      }
      var show = okQ && okF;
      tr.style.display = show ? '' : 'none';
      if (show) visible++;
    });
    var range = $('pagerRange');
    if (range) range.textContent = visible ? ('显示 1-' + visible + ' / ' + visible + ' 个商品') : '暂无现制商品';
  }
  if ($('kw')) $('kw').addEventListener('input', applyListFilter);

  document.querySelectorAll('[data-filter]').forEach(function (btn) {
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      var pop = btn.parentNode.querySelector('.rp-popover');
      var open = pop.hidden;
      document.querySelectorAll('.rp-popover').forEach(function (p) { p.hidden = true; });
      document.querySelectorAll('[data-filter]').forEach(function (b) { b.setAttribute('aria-expanded', 'false'); });
      pop.hidden = !open;
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  });
  document.querySelectorAll('.rp-popover').forEach(function (pop) {
    pop.addEventListener('click', function (e) { e.stopPropagation(); });
    pop.addEventListener('change', applyListFilter);
  });
  document.addEventListener('click', function () {
    document.querySelectorAll('.rp-popover').forEach(function (p) { p.hidden = true; });
    document.querySelectorAll('[data-filter]').forEach(function (b) { b.setAttribute('aria-expanded', 'false'); });
    document.querySelectorAll('.rp-menu').forEach(function (m) { m.hidden = true; });
  });
  if ($('btnClear')) $('btnClear').addEventListener('click', function () {
    $('kw').value = '';
    document.querySelectorAll('.rp-popover input').forEach(function (i) { i.checked = false; });
    applyListFilter();
  });
  if ($('btnFunnel')) $('btnFunnel').addEventListener('click', function () {
    var row = $('chipRow');
    var hidden = row.style.display === 'none';
    row.style.display = hidden ? '' : 'none';
    this.classList.toggle('is-on', hidden);
  });

  function gotoDetail(code) {
    location.href = 'recipe2-detail.html?code=' + encodeURIComponent(code);
  }
  document.querySelectorAll('[data-edit]').forEach(function (b) {
    b.addEventListener('click', function () { gotoDetail(b.dataset.edit); });
  });
  document.querySelectorAll('.name-link').forEach(function (b) {
    b.addEventListener('click', function () { gotoDetail(b.dataset.code); });
  });
  document.querySelectorAll('[data-more]').forEach(function (b) {
    b.addEventListener('click', function (e) {
      e.stopPropagation();
      var existed = b.parentNode.querySelector('.rp-menu');
      var open = !existed || existed.hidden;
      document.querySelectorAll('.rp-menu').forEach(function (m) { m.hidden = true; });
      if (existed) existed.remove();
      if (!open) return;
      var menu = document.createElement('div');
      menu.className = 'rp-menu';
      menu.innerHTML = '<button data-act="edit">编辑</button><button data-act="draft">设为草稿</button><button data-act="del" class="is-danger">删除</button>';
      menu.addEventListener('click', function (ev) {
        if (ev.target.dataset.act === 'edit') gotoDetail(b.dataset.more);
        else menu.hidden = true;
      });
      b.parentNode.appendChild(menu);
    });
  });

  /* ---------------- 抽屉 ---------------- */
  var overlay = $('drawerOverlay');
  if (!overlay) return;

  var params = new URLSearchParams(location.search);
  var code = params.get('code') || 'RCP-015';
  var product = DB.products[code] || null;
  var MODEL = {};
  DB.models.forEach(function (m) { MODEL[m.id] = m; });

  var state = {
    brand: null,
    picked: {},          /* brand -> [modelId] */
    active: null,        /* 当前激活的机型 */
    cup: null,
    temp: null,
    advanced: false,
    status: (product && product.status) || 'ACTIVE'
  };
  DB.brands.forEach(function (b) { state.picked[b] = []; });

  function variantOf(modelId) {
    if (!product) return null;
    var list = product.variants || [];
    for (var i = 0; i < list.length; i++) if (list[i].model === modelId) return list[i];
    return null;
  }
  function capOf(modelId) {
    var c = (DB.caps[code] || {})[modelId];
    return c || { ok: false, miss: [], configured: false, cups: 0 };
  }
  function brandAvailable(brand) {
    return DB.models.some(function (m) {
      return m.brand === brand && capOf(m.id).ok;
    });
  }
  function pickedList() {
    var out = [];
    DB.brands.forEach(function (b) {
      (state.picked[b] || []).forEach(function (id) { out.push(id); });
    });
    return out;
  }
  function modelName(id) {
    return (MODEL[id] && MODEL[id].name) || id;
  }

  /* 第一页：品牌 */
  function renderBrands() {
    var box = $('brandChips');
    if (!box) return;
    box.innerHTML = '';
    DB.brands.forEach(function (b) {
      var ok = brandAvailable(b);
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'v2-bchip' + (state.brand === b ? ' is-on' : '') + (ok ? '' : ' is-off');
      btn.textContent = b;
      if (!ok) {
        btn.title = '该品牌下没有能满足本商品能力的机型';
        btn.disabled = true;
      } else {
        btn.addEventListener('click', function () {
          if (state.brand === b) return;
          /* 跨品牌不支持混选：切换品牌即清空其他品牌的已选型号 */
          DB.brands.forEach(function (x) { if (x !== b) state.picked[x] = []; });
          state.brand = b;
          state.active = (state.picked[b] || [])[0] || null;
          renderBrands();
          renderModels();
          renderTabs();
          renderPane();
          updateTabCount();
        });
      }
      box.appendChild(btn);
    });
  }

  /* 第一页：型号 */
  function renderModels() {
    var box = $('modelList');
    var bar = $('selBar');
    box.innerHTML = '';
    if (!state.brand) {
      box.innerHTML = '<div class="v2-empty"><p>请先选择品牌。</p></div>';
      bar.innerHTML = '';
      return;
    }
    var list = DB.models.filter(function (m) { return m.brand === state.brand; });
    list.forEach(function (m) {
      var cap = capOf(m.id);
      var checked = (state.picked[state.brand] || []).indexOf(m.id) >= 0;
      var row = document.createElement('div');
      row.className = 'v2-mrow' + (checked ? ' is-on' : '') + (cap.ok ? '' : ' is-off');

      var box2 = document.createElement('input');
      box2.type = 'checkbox';
      box2.className = 'v2-mcheck';
      box2.checked = checked;
      box2.disabled = !cap.ok;
      box2.setAttribute('aria-label', m.name);
      box2.addEventListener('change', function () {
        toggleModel(m.id, box2.checked);
      });

      var main = document.createElement('div');
      main.className = 'v2-mmain';
      var tag = cap.ok
        ? (cap.configured ? '<span class="v2-mtag ok">已配置 · ' + cap.cups + ' 杯型</span>'
                          : '<span class="v2-mtag todo">可做 · 未配置</span>')
        : '<span class="v2-mtag miss">不可做</span>';
      var miss = cap.ok ? '' : '<div class="v2-miss">缺少 ' + cap.miss.join('、') + '，无法生产本商品</div>';
      main.innerHTML = '<div class="v2-mname">' + esc(m.name) + tag + '</div>'
        + '<div class="v2-mcap">' + esc(m.cap) + '</div>' + miss;

      row.appendChild(box2);
      row.appendChild(main);
      box.appendChild(row);
    });

    var n = (state.picked[state.brand] || []).length;
    var list2 = (state.picked[state.brand] || []).map(modelName);
    bar.innerHTML = n
      ? '已选 <b>' + n + '</b> 台：' + esc(list2.join('、')) +
        '。下一步将为每台机型生成一套独立参数，商品图片与价格共用。'
      : '尚未选择机型。至少选择一台后才能配置制作流程。';
  }

  function toggleModel(id, on) {
    var arr = state.picked[state.brand] || [];
    var i = arr.indexOf(id);
    if (on && i < 0) arr.push(id);
    if (!on && i >= 0) arr.splice(i, 1);
    state.picked[state.brand] = arr;
    if (on) state.active = id;
    if (!on && state.active === id) state.active = arr[0] || null;
    renderModels();
    renderTabs();
    renderPane();
    updateTabCount();
  }

  function updateTabCount() {
    var el = $('tabCount');
    if (el) el.textContent = String(pickedList().length);
  }

  /* 第二页：机型 Tab */
  function renderTabs() {
    var box = $('modelTabs');
    if (!box) return;
    box.innerHTML = '';
    var ids = pickedList();
    if (!ids.length) {
      box.innerHTML = '<div class="v2-empty" style="width:100%"><p>尚未选择机型。请回到「基本信息」勾选适用机型。</p></div>';
      return;
    }
    ids.forEach(function (id) {
      var v = variantOf(id);
      var on = state.active === id;
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'v2-mtab' + (on ? ' is-on' : '');
      btn.innerHTML = '<span class="v2-dot ' + (v ? 'ok' : 'todo') + '"></span>'
        + esc(modelName(id))
        + (v ? '' : '<span style="font-weight:400;color:#a4b0c0">未配置</span>');
      btn.addEventListener('click', function () {
        state.active = id;
        var vv = variantOf(id);
        state.cup = vv ? vv.cups[0] : null;
        state.temp = vv ? vv.temps[0] : null;
        renderTabs();
        renderPane();
      });
      box.appendChild(btn);
    });
  }

  /* 第二页：变体内容 */
  var ADV_BASE = null;
  function renderPane() {
    var box = $('variantPane');
    if (!box) return;
    var id = state.active;
    if (!id) { box.innerHTML = ''; return; }
    var v = variantOf(id);

    if (!v) {
      box.innerHTML = '<div class="v2-empty"><p><b>' + esc(modelName(id)) + '</b> 尚未配置制作参数。<br>'
        + '该机型具备生产本商品的能力，但工序与参数需要单独填写。</p>'
        + '<button type="button" id="btnCopyBase">从已配置机型复制一份</button></div>';
      var cp = $('btnCopyBase');
      if (cp) cp.addEventListener('click', function () { toast('原型演示：将复制基准参数，再按 BOM 剔除不支持的步骤'); });
      return;
    }

    if (!state.cup || v.cups.indexOf(state.cup) < 0) state.cup = v.cups[0];
    if (!state.temp || v.temps.indexOf(state.temp) < 0) state.temp = v.temps[0];

    var cupDefs = DB.cups.filter(function (c) { return v.cups.indexOf(c[0]) >= 0; });
    var cutCups = DB.cups.filter(function (c) { return v.cups.indexOf(c[0]) < 0; })
      .map(function (c) { return c[1]; });
    var cutTemps = ['HOT', 'ICE'].filter(function (t) { return v.temps.indexOf(t) < 0; })
      .map(function (t) { return DB.tempLabel[t] || t; });

    var cupsHTML = cupDefs.map(function (c) {
      var on = c[0] === state.cup;
      return '<div class="cup-card' + (on ? ' cup-card--active' : '') + '" data-cup="' + c[0] + '" role="button" tabindex="0" ' + V + '="">'
        + '<div class="cup-card__top" ' + V + '=""><strong ' + V + '="">' + esc(c[1]) + '</strong></div>'
        + '<p class="cup-card__volume" ' + V + '="">' + c[2] + ' ml</p></div>';
    }).join('');

    var tempsHTML = v.temps.map(function (t) {
      var on = t === state.temp;
      return '<button type="button" class="temp-chip' + (on ? ' temp-chip--active' : '') + '" data-temp="' + t + '" ' + V + '="">'
        + '<span class="temp-chip__label" ' + V + '="">' + esc(DB.tempLabel[t] || t) + '</span></button>';
    }).join('');

    var cutLine = '';
    if (cutCups.length || cutTemps.length) {
      var parts = [];
      if (cutCups.length) parts.push('杯型 ' + cutCups.join('、'));
      if (cutTemps.length) parts.push('温度 ' + cutTemps.join('、'));
      cutLine = '<div class="v2-cut">本机型未开放：<b>' + esc(parts.join(' / ')) +
        '</b>。裁剪只作用于该机型，不影响同商品的其他机型。</div>';
    }

    var steps = (v.steps || {})[state.cup + '|' + state.temp] || [];
    var fields = v.fields || [];
    var head, rows;
    if (state.advanced) {
      head = ['顺序', '原料名称', '原料编码', '用量', '单位']
        .concat(fields.map(function (f) { return f.l; }));
      rows = steps.map(function (s, i) {
        var tds = '<td ' + V + ' class="process-order-cell">' + (i + 1) + '</td>'
          + '<td ' + V + ' class="rp-cell-name">' + esc(s.name) + '</td>'
          + '<td ' + V + ' class="process-code-cell">' + esc(s.code) + '</td>'
          + '<td ' + V + '><input ' + V + ' class="table-input table-input--compact" value="'
          + (s.kind === 'action' ? '—' : (s.water ? 0 : s.amount)) + '" readonly></td>'
          + '<td ' + V + ' class="process-unit-cell">' + esc(s.unit || '—') + '</td>';
        fields.forEach(function (f) {
          var val = s[f.k];
          tds += '<td ' + V + '><input ' + V + ' class="table-input table-input--compact" value="'
            + (val == null || val === '' ? '—' : val) + '" readonly></td>';
        });
        return '<tr ' + V + '>' + tds + '</tr>';
      }).join('');
    } else {
      head = ['顺序', '原料名称', '用量', '单位'];
      rows = steps.map(function (s, i) {
        return '<tr ' + V + '>'
          + '<td ' + V + '>' + (i + 1) + '</td>'
          + '<td ' + V + ' class="rp-cell-name">' + esc(s.name) + '</td>'
          + '<td ' + V + '><input ' + V + ' class="table-input table-input--num" value="'
          + (s.kind === 'action' ? '—' : (s.water ? 0 : s.amount)) + '" readonly></td>'
          + '<td ' + V + '><input ' + V + ' class="table-input table-input--unit" value="'
          + esc(s.unit || '—') + '" readonly></td></tr>';
      }).join('');
    }

    var tableHTML = steps.length
      ? '<table ' + V + ' class="mini-table' + (state.advanced ? ' mini-table--process' : '') + '">'
        + '<thead ' + V + '><tr ' + V + '>'
        + head.map(function (h) {
            return '<th ' + V + (h === '原料名称' ? ' class="rp-cell-name"' : '') + '>' + esc(h) + '</th>';
          }).join('')
        + '</tr></thead><tbody ' + V + '>' + rows + '</tbody></table>'
      : '<p class="rp-empty">该杯型与温度组合尚未配置制作过程。</p>';

    var persKey = state.cup + '|' + state.temp;
    var groups = (v.pers || {})[persKey] || [];
    var persHTML = groups.length
      ? groups.map(function (g) {
          return '<div class="pers-card" ' + V + '="">'
            + '<div class="pers-card__head" ' + V + '><div class="pers-group-title pers-group-title--readonly" ' + V + '>'
            + esc(g.title) + '</div></div>'
            + '<div class="pers-row pers-row--header" ' + V + '><span ' + V + '>口味偏好</span><span ' + V + '>调节值</span><span ' + V + '>单位</span><span class="pers-row__actions" ' + V + '></span></div>'
            + g.options.map(function (o) {
                return '<div class="pers-row" ' + V + '>'
                  + '<input ' + V + ' class="pers-input pers-input--label" value="' + esc(o.label) + '" readonly>'
                  + '<input ' + V + ' class="pers-input pers-input--delta" value="' + esc(o.delta) + '" readonly>'
                  + '<input ' + V + ' class="pers-input pers-input--unit" value="' + esc(o.unit || '') + '" readonly>'
                  + '<span class="pers-row__actions" ' + V + '></span></div>';
              }).join('')
            + '</div>';
        }).join('')
      : '<div class="pers-card pers-card--empty" ' + V + '>该规格尚未配置个性化选项。</div>';

    var addonHTML = (v.addons || []).length
      ? '<table ' + V + ' class="mini-table"><thead ' + V + '><tr ' + V + '>'
        + '<th ' + V + '>原料名称</th><th ' + V + '>用量</th><th ' + V + '>价格</th>'
        + '</tr></thead><tbody ' + V + '>'
        + v.addons.map(function (a) {
            return '<tr ' + V + '><td ' + V + '>' + esc(a.name) + '（' + esc(a.code) + '）</td>'
              + '<td ' + V + '><input ' + V + ' class="table-input table-input--num" value="' + a.amount + '" readonly> ' + esc(a.unit) + '</td>'
              + '<td ' + V + '><div class="price-cell" ' + V + '><input ' + V + ' class="table-input table-input--num" value="'
              + Number(a.price).toFixed(2) + '" readonly><span ' + V + '>CNY</span></div></td></tr>';
          }).join('')
        + '</tbody></table>'
      : '<p class="rp-empty">该机型暂未配置加料。</p>';

    var fieldNote = state.advanced && fields.length
      ? '<p class="v2-tbl-note">高级字段由「' + esc(modelName(id)) + '」的 BOM 决定，共 '
        + fields.length + ' 项；切换机型后列会变化。</p>'
      : '';

    box.innerHTML =
      '<section class="section-card" ' + V + '="">'
      + '<div class="section-toolbar" ' + V + '><div>'
      + '<h3 class="section-card__title" ' + V + '>杯型</h3>'
      + '<p class="section-card__desc" ' + V + '>仅列出本机型开放的杯型。</p></div></div>'
      + '<div class="cup-grid cup-grid--readonly" ' + V + '="" id="cupGrid" style="grid-template-columns:repeat('
      + Math.max(cupDefs.length, 1) + ',minmax(0,1fr))">' + cupsHTML + '</div>'
      + cutLine
      + '<div class="temp-block" ' + V + '><div class="section-toolbar" ' + V + '><div>'
      + '<h3 class="section-card__title" ' + V + '>温度</h3>'
      + '<p class="section-card__desc" ' + V + '>温度规格随杯型独立配置。</p></div></div>'
      + '<div class="temp-chips" ' + V + '="" id="tempChips">' + tempsHTML + '</div></div>'
      + '</section>'
      + '<section class="section-card" ' + V + '="">'
      + '<div class="section-toolbar" ' + V + '><div>'
      + '<h3 class="section-card__title" ' + V + '>制作过程 · '
      + esc((cupDefs.filter(function (c) { return c[0] === state.cup; })[0] || ['', '', ''])[1])
      + ' / ' + esc(DB.tempLabel[state.temp] || state.temp) + '</h3>'
      + '<p class="section-card__desc" ' + V + '>当前机型、当前规格下的原料与执行顺序。</p></div>'
      + '<label class="advanced-toggle" ' + V + '><span>高级</span>'
      + '<button type="button" class="switch switch--sm' + (state.advanced ? ' switch--on' : '')
      + '" id="switchAdvanced" aria-pressed="' + (state.advanced ? 'true' : 'false') + '" ' + V + '>'
      + '<span class="switch__thumb" ' + V + '></span></button>'
      + '<span id="advancedLabel">' + (state.advanced ? '开' : '关') + '</span></label></div>'
      + '<div class="process-table-wrap" ' + V + '="" id="processTable">' + tableHTML + '</div>'
      + fieldNote + '</section>'
      + '<section class="section-card" ' + V + '="">'
      + '<div class="section-toolbar" ' + V + '><div>'
      + '<h3 class="section-card__title" ' + V + '>个性化选项</h3>'
      + '<p class="section-card__desc" ' + V + '>按机型独立配置，互不影响。</p></div></div>'
      + '<div class="pers-grid" ' + V + '="" id="persGrid">' + persHTML + '</div></section>'
      + '<section class="section-card" ' + V + '="">'
      + '<div class="section-toolbar" ' + V + '><div>'
      + '<h3 class="section-card__title" ' + V + '>加料</h3>'
      + '<p class="section-card__desc" ' + V + '>按机型独立配置。</p></div></div>'
      + '<div id="addonWrap">' + addonHTML + '</div></section>';

    box.querySelectorAll('[data-cup]').forEach(function (c) {
      c.addEventListener('click', function () {
        state.cup = c.dataset.cup;
        renderPane();
      });
    });
    box.querySelectorAll('[data-temp]').forEach(function (c) {
      c.addEventListener('click', function () {
        state.temp = c.dataset.temp;
        renderPane();
      });
    });
    var sw = $('switchAdvanced');
    if (sw) sw.addEventListener('click', function () {
      state.advanced = !state.advanced;
      renderPane();
    });
  }

  function renderHeader() {
    $('drawerTitle').textContent = product ? product.name : code;
    $('drawerSubtitle').textContent = product
      ? (CAT_LABEL[product.cat] + ' · ' + code)
      : '该编码暂无演示数据';
  }
  var CAT_LABEL = {COFFEE: '咖啡', TEA: '茶'};

  function renderBasic() {
    $('fName').value = product ? product.name : '';
    $('fCode').value = code;
    $('fPrice').value = product ? product.price : '';
    $('fCurrency').textContent = 'CNY';
    $('statusBadge').textContent = state.status === 'ACTIVE' ? '启用' : '草稿';
    $('statusBadge').classList.toggle('is-enabled', state.status === 'ACTIVE');
    var sw = $('switchStatus');
    if (sw) {
      sw.classList.toggle('switch--on', state.status === 'ACTIVE');
      sw.setAttribute('aria-pressed', state.status === 'ACTIVE' ? 'true' : 'false');
    }
  }

  function setTab(pane) {
    document.querySelectorAll('.drawer-tab').forEach(function (t) {
      t.classList.toggle('drawer-tab--active', t.dataset.tab === pane);
    });
    document.querySelectorAll('[data-pane]').forEach(function (p) {
      p.hidden = p.dataset.pane !== pane;
    });
    $('drawerBody').classList.toggle('drawer-body--process', pane === 'process');
    overlay.querySelector('.el-drawer').style.width =
      pane === 'basic' ? 'min(740px, 100vw)' : 'min(1000px, 100vw)';
  }
  document.querySelectorAll('.drawer-tab').forEach(function (tab) {
    tab.addEventListener('click', function () { setTab(tab.dataset.tab); });
  });

  $('switchStatus').addEventListener('click', function () {
    state.status = state.status === 'ACTIVE' ? 'DRAFT' : 'ACTIVE';
    var on = state.status === 'ACTIVE';
    this.classList.toggle('switch--on', on);
    this.setAttribute('aria-pressed', on ? 'true' : 'false');
    $('statusBadge').textContent = on ? '启用' : '草稿';
    $('statusBadge').classList.toggle('is-enabled', on);
  });

  function closeDrawer() { location.href = 'recipe2-list.html'; }
  $('btnCloseDrawer').addEventListener('click', closeDrawer);
  $('btnCancel').addEventListener('click', closeDrawer);
  $('btnSave').addEventListener('click', function () {
    var n = pickedList().length;
    if (!n) { toast('请至少选择一台适用机型'); return; }
    var btn = this;
    btn.disabled = true;
    btn.textContent = '保存中…';
    setTimeout(function () {
      btn.disabled = false;
      btn.textContent = '保存';
      toast('已保存 ' + n + ' 套机型参数');
    }, 700);
  });
  overlay.addEventListener('click', function (e) { if (e.target === overlay) closeDrawer(); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeDrawer(); });

  /* 初始化：取商品已配置的第一台机型作为默认选择 */
  if (!product) {
    renderHeader();
    renderBasic();
    return;
  }
  var first = (product.variants || [])[0];
  if (first) {
    var fb = MODEL[first.model].brand;
    state.brand = fb;
    state.picked[fb] = [first.model];
    state.active = first.model;
    state.cup = first.cups[0];
    state.temp = first.temps[0];
    var qModel = params.get('model');
    if (qModel && MODEL[qModel] && capOf(qModel).ok) {
      var qb = MODEL[qModel].brand;
      if (qb === fb) {
        if (state.picked[fb].indexOf(qModel) < 0) state.picked[fb].push(qModel);
      } else {
        DB.brands.forEach(function (b) { state.picked[b] = []; });
        state.brand = qb;
        state.picked[qb] = [qModel];
      }
      state.active = qModel;
    }
  }
  if (params.get('advanced') === '1') state.advanced = true;
  renderHeader();
  renderBasic();
  renderBrands();
  renderModels();
  renderTabs();
  renderPane();
  updateTabCount();
  if (params.get('tab') === 'process') setTab('process');
})();
'''


def main():
    (ROOT / 'recipe2-list.html').write_text(
        build('现制商品 v2 · VendSolution', drawer=False), encoding='utf-8')
    (ROOT / 'recipe2-detail.html').write_text(
        build('现制商品详情 v2 · 抹茶拿铁 · VendSolution', drawer=True), encoding='utf-8')
    for name in ('recipe2-list.html', 'recipe2-detail.html'):
        p = ROOT / name
        print('%s\t%s bytes' % (name, format(p.stat().st_size, ',')))


if __name__ == '__main__':
    main()
