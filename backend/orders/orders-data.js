/* ==========================================================================
   VendSolution App · 订单示例数据
   orders.html（列表）与 order-detail.html（详情）共用，避免两处各写一份。
   只做前端展示，不涉及任何接口：字段完全对应后台「订单详情」现有字段。
   时间按「相对当前时间的分钟数」生成，保证今天 / 昨天 / 近 7 天筛选永远有数据。
   ========================================================================== */
(function () {
  var NOW = Date.now();

  function pad(n) { return ('0' + n).slice(-2); }
  function fmt(ts) {
    var d = new Date(ts);
    return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + ' '
      + pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds());
  }
  function ago(min) { return fmt(NOW - min * 60000); }

  /* type：smart 智能售卖机 / trad 传统售卖机 / coffee 咖啡机
     sale：done 已完成 / refund 已退款 / error 出货异常
     pay ：paid 已扣款 / unpaid 未扣款 */
  window.ORDERS = [
    {
      no: 'OAE9567303366', type: 'smart',
      dev: '京品矩视开门柜设备', sn: 'SN0010109', imei: '862281064351839',
      tenant: 'MVP Default Operator', site: '宏福科技创新中心A座', container: '—',
      items: [
        { name: '雀巢 鲨鲨脆 巧克力味', sku: 'G-GANCUIMIAN-ENAAK-36', price: 0.01, qty: 1, taxRate: 0, tax: 0 }
      ],
      payChannel: '信用卡', payEntry: '刷卡支付', pay: 'paid', card: '—',
      refund: 0, sale: 'done',
      created: ago(81), paidAt: ago(80),
      video: { main: '00:12', sub: '00:08' }
    },
    {
      no: 'OAE9568200117', type: 'coffee',
      dev: '中央广场咖啡机 02', sn: 'SN0020318', imei: '862281064352117',
      tenant: 'MVP Default Operator', site: '中央广场 B1', container: '—',
      items: [
        { name: '拿铁 中杯', sku: 'C-LATTE-M-001', price: 12.00, qty: 1, taxRate: 0, tax: 0 },
        { name: '美式咖啡 中杯', sku: 'C-AMERICANO-M-001', price: 9.00, qty: 1, taxRate: 0, tax: 0 }
      ],
      payChannel: '微信支付', payEntry: '扫码支付', pay: 'paid', card: '—',
      refund: 0, sale: 'done',
      created: ago(106), paidAt: ago(105),
      video: { main: '00:18', sub: '00:09' }
    },
    {
      no: 'OAE9567401928', type: 'trad',
      dev: '机场 T2 三号柜', sn: 'SN0010188', imei: '862281064351204',
      tenant: 'MVP Default Operator', site: '机场 T2 到达层', container: '3 号货柜',
      items: [
        { name: '可口可乐 330ml', sku: 'D-COKE-330', price: 3.50, qty: 1, taxRate: 0, tax: 0 },
        { name: '农夫山泉 550ml', sku: 'D-WATER-550', price: 2.00, qty: 1, taxRate: 0, tax: 0 },
        { name: '乐事薯片 原味', sku: 'S-LAYS-70', price: 5.00, qty: 1, taxRate: 0, tax: 0 }
      ],
      payChannel: '支付宝', payEntry: '扫码支付', pay: 'paid', card: '—',
      refund: 10.50, sale: 'refund',
      created: ago(700), paidAt: ago(699),
      video: { main: '00:15', sub: '00:07' }
    },
    {
      no: 'OAE9566120034', type: 'smart',
      dev: '京品矩视开门柜设备', sn: 'SN0010120', imei: '862281064351502',
      tenant: 'MVP Default Operator', site: '宏福科技创新中心A座', container: '—',
      items: [
        { name: '元气森林 白桃味 480ml', sku: 'D-YUANQI-PEACH', price: 5.00, qty: 1, taxRate: 0, tax: 0 }
      ],
      payChannel: '微信支付', payEntry: '扫码支付', pay: 'paid', card: '—',
      refund: 0, sale: 'error',
      created: ago(750), paidAt: ago(749),
      video: { main: '00:21', sub: '00:11' }
    },
    {
      no: 'OAE9565098221', type: 'coffee',
      dev: '中央广场咖啡机 01', sn: 'SN0020301', imei: '862281064352008',
      tenant: 'MVP Default Operator', site: '中央广场 B1', container: '—',
      items: [
        { name: '美式咖啡 中杯', sku: 'C-AMERICANO-M-001', price: 9.00, qty: 1, taxRate: 0, tax: 0 }
      ],
      payChannel: '信用卡', payEntry: '刷卡支付', pay: 'paid', card: '**** 4417',
      refund: 0, sale: 'done',
      created: ago(820), paidAt: ago(819),
      video: { main: '00:14', sub: '00:06' }
    },
    {
      no: 'OAE9563800119', type: 'trad',
      dev: '机场 T2 三号柜', sn: 'SN0010188', imei: '862281064351204',
      tenant: 'MVP Default Operator', site: '机场 T2 到达层', container: '3 号货柜',
      items: [
        { name: '农夫山泉 550ml', sku: 'D-WATER-550', price: 2.00, qty: 1, taxRate: 0, tax: 0 },
        { name: '东方树叶 500ml', sku: 'D-DFSL-500', price: 4.00, qty: 1, taxRate: 0, tax: 0 }
      ],
      payChannel: '微信支付', payEntry: '扫码支付', pay: 'paid', card: '—',
      refund: 0, sale: 'done',
      created: ago(1590), paidAt: ago(1589),
      video: { main: '00:11', sub: '00:05' }
    },
    {
      no: 'OAE9562774310', type: 'smart',
      dev: '上海 A 店 单门柜', sn: 'SN0010150', imei: '862281064351930',
      tenant: 'MVP Default Operator', site: '上海 A 店', container: '—',
      items: [
        { name: '雀巢 鲨鲨脆 巧克力味', sku: 'G-GANCUIMIAN-ENAAK-36', price: 0.01, qty: 1, taxRate: 0, tax: 0 }
      ],
      payChannel: '支付宝', payEntry: '扫码支付', pay: 'paid', card: '—',
      refund: 0, sale: 'done',
      created: ago(1740), paidAt: ago(1739),
      video: { main: '00:09', sub: '00:04' }
    },
    {
      no: 'OAE9561002773', type: 'coffee',
      dev: '深圳科技园咖啡机', sn: 'SN0020355', imei: '862281064352330',
      tenant: 'MVP Default Operator', site: '深圳科技园 3 号楼', container: '—',
      items: [
        { name: '燕麦拿铁 大杯', sku: 'C-OAT-LATTE-L-001', price: 18.00, qty: 1, taxRate: 0, tax: 0 }
      ],
      payChannel: '微信支付', payEntry: '扫码支付', pay: 'paid', card: '—',
      refund: 5.00, sale: 'refund',
      created: ago(2880), paidAt: ago(2879),
      video: { main: '00:16', sub: '00:08' }
    },
    {
      no: 'OAE9559822014', type: 'trad',
      dev: '地铁 2 号线站厅柜', sn: 'SN0010203', imei: '862281064351811',
      tenant: 'MVP Default Operator', site: '地铁 2 号线站厅', container: '1 号货柜',
      items: [
        { name: '可口可乐 330ml', sku: 'D-COKE-330', price: 3.50, qty: 1, taxRate: 0, tax: 0 }
      ],
      payChannel: '信用卡', payEntry: '刷卡支付', pay: 'paid', card: '**** 9032',
      refund: 0, sale: 'done',
      created: ago(3900), paidAt: ago(3898),
      video: { main: '00:10', sub: '00:05' }
    },
    {
      no: 'OAE9557100553', type: 'smart',
      dev: '京品矩视开门柜设备', sn: 'SN0010233', imei: '862281064351777',
      tenant: 'MVP Default Operator', site: '机场 T1 出发层', container: '—',
      items: [
        { name: '乐事薯片 原味', sku: 'S-LAYS-70', price: 5.00, qty: 1, taxRate: 0, tax: 0 },
        { name: '元气森林 白桃味 480ml', sku: 'D-YUANQI-PEACH', price: 5.00, qty: 1, taxRate: 0, tax: 0 }
      ],
      payChannel: '微信支付', payEntry: '扫码支付', pay: 'unpaid', card: '—',
      refund: 0, sale: 'error',
      created: ago(5100), paidAt: '',
      video: { main: '00:19', sub: '00:10' }
    }
  ];

  /* 统一派生：金额、时间戳、文案 */
  window.ORDERS.forEach(function (o) {
    o.amount = o.items.reduce(function (s, it) { return s + it.price * it.qty; }, 0);
    o.ts = new Date(o.created.replace(/-/g, '/')).getTime();
    o.saleText = o.sale === 'refund' ? '已退款' : o.sale === 'error' ? '出货异常' : '已完成';
    o.payText = o.pay === 'unpaid' ? '未扣款' : '已扣款';
    o.typeText = o.type === 'coffee' ? '咖啡机' : o.type === 'trad' ? '传统售卖机' : '智能售卖机';
    o.devHref = (o.type === 'coffee' ? 'device-coffee.html' : o.type === 'trad' ? 'device-single-door.html' : 'device-vending.html')
      + '?id=' + encodeURIComponent(o.sn) + '&name=' + encodeURIComponent(o.dev);
  });
})();
