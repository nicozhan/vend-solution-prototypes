/**
 * VendSolution 原型静态服务
 * 用于 Railway / 任意 Node 环境托管：
 *   /            入口选择页（App Demo / Web 后台）
 *   /navigation  可交互 App Demo
 *   /nav         全部页面画廊
 * 无第三方依赖，只做静态文件 + 少量路径回退。
 */
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { promisify } = require('node:util');

const ROOT = __dirname;
const PORT = Number(process.env.PORT) || 3000;
const HOST = process.env.HOST || '0.0.0.0';

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.htm': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.map': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.gif': 'image/gif',
  '.ico': 'image/x-icon',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.ttf': 'font/ttf',
  '.mp4': 'video/mp4',
  '.webm': 'video/webm',
  '.txt': 'text/plain; charset=utf-8',
  '.md': 'text/markdown; charset=utf-8'
};

/* 不对外暴露的目录/文件 */
const BLOCKED = [
  '.git', '.workbuddy', 'jpgk-platform', 'shots', 'new', 'node_modules'
];

/* 目录整理后的旧路径别名：保证原有 URL 与书签继续可用 */
const ALIASES = {
  "/VIETNAM-RECIPES-FLOW.html": "/backend/catalog/freshmade/VIETNAM-RECIPES-FLOW.html",
  "/loc-product.png": "/backend/settings/loc-product.png",
  "/coffee-restock.html": "/app/restock/coffee-restock.html",
  "/vend-solution-reports.html": "/backend/_shell/vend-solution-reports.html",
  "/DESIGN-商品模板-Stripe风格.html": "/_archive/design/DESIGN-商品模板-Stripe风格.html",
  "/task-list.html": "/app/task/task-list.html",
  "/recipe2-list.html": "/backend/catalog/freshmade/recipe2-list.html",
  "/loc-translate.png": "/backend/settings/loc-translate.png",
  "/DEVICECFG-V2-WEB-PRD.html": "/backend/machine/DEVICECFG-V2-WEB-PRD.html",
  "/site-list.html": "/backend/tenant/site-list.html",
  "/login.png": "/app/login.png",
  "/stats.html": "/backend/analytics/stats.html",
  "/wireframe-multilang-matrix.html": "/backend/settings/wireframe-multilang-matrix.html",
  "/DESIGN-商品模板-完整流程.html": "/_archive/design/DESIGN-商品模板-完整流程.html",
  "/ANALYTICS-MOBILE-PRD.html": "/app/ANALYTICS-MOBILE-PRD.html",
  "/home.html": "/app/home.html",
  "/SPEC-restock-shelf-life.md": "/backend/_docs/SPEC-restock-shelf-life.md",
  "/restock4.png": "/app/restock/restock4.png",
  "/DESIGN-模板入口-方案A-下拉菜单.html": "/_archive/design/DESIGN-模板入口-方案A-下拉菜单.html",
  "/DESIGN-商品卡片-库存估算与悬浮信息.html": "/_archive/design/DESIGN-商品卡片-库存估算与悬浮信息.html",
  "/VendSolution_IoT物模型_Smooder接入说明_v1.2.md": "/backend/machine/VendSolution_IoT物模型_Smooder接入说明_v1.2.md",
  "/notification-detail.html": "/app/alerts/notification-detail.html",
  "/product-view.html": "/backend/catalog/product-view.html",
  "/restock-list.html": "/app/restock/restock-list.html",
  "/scan.html": "/app/scan/scan.html",
  "/material.html": "/backend/catalog/material.html",
  "/vend-solution-transfer-prd.html": "/backend/tenant/vend-solution-transfer-prd.html",
  "/style-guide.html": "/backend/_docs/style-guide.html",
  "/ANALYTICS-DESIGN-OPTIONS.html": "/backend/analytics/ANALYTICS-DESIGN-OPTIONS.html",
  "/COMPONENT-WEB-PRD.html": "/backend/brandcomp/COMPONENT-WEB-PRD.html",
  "/device-vending.html": "/backend/machine/device-vending.html",
  "/gen.py": "/_archive/tools/gen.py",
  "/DESIGN-设备信息-整页-方案D.html": "/_archive/design/DESIGN-设备信息-整页-方案D.html",
  "/DESIGN-料仓商品-英文版.html": "/_archive/design/DESIGN-料仓商品-英文版.html",
  "/inventory.html": "/backend/catalog/inventory.html",
  "/MODEL-SLOT-PROTO.html": "/backend/brandcomp/MODEL-SLOT-PROTO.html",
  "/site-detail.html": "/backend/tenant/site-detail.html",
  "/DESIGN-表单规范-v1.html": "/_archive/design/DESIGN-表单规范-v1.html",
  "/VendSolution_现制商品导入示例_WSD1008_v1.0.xlsx": "/backend/catalog/freshmade/VendSolution_现制商品导入示例_WSD1008_v1.0.xlsx",
  "/order-detail.html": "/backend/orders/order-detail.html",
  "/products.html": "/backend/catalog/products.html",
  "/DESIGN-添加商品弹窗-方案B.html": "/_archive/design/DESIGN-添加商品弹窗-方案B.html",
  "/stats-rank.html": "/backend/analytics/stats-rank.html",
  "/alert-detail-design.html": "/app/alerts/alert-detail-design.html",
  "/machine-detail.html": "/backend/machine/machine-detail.html",
  "/cabinet-restock-b.html": "/app/restock/cabinet-restock-b.html",
  "/APP-FRONTEND-PLAN.md": "/app/APP-FRONTEND-PLAN.md",
  "/DESIGN-料仓商品-列表切换-方案A.html": "/_archive/design/DESIGN-料仓商品-列表切换-方案A.html",
  "/LOADING-ERROR-DESIGN-OPTIONS.html": "/backend/_docs/LOADING-ERROR-DESIGN-OPTIONS.html",
  "/device-double-door.html": "/backend/machine/device-double-door.html",
  "/PRODUCT-TEMPLATE-DEV-PLAN.md": "/backend/_docs/PRODUCT-TEMPLATE-DEV-PLAN.md",
  "/notifications.html": "/app/alerts/notifications.html",
  "/DESIGN-料仓商品-拖动指示线-方案B.html": "/_archive/design/DESIGN-料仓商品-拖动指示线-方案B.html",
  "/vend.css": "/app/vend.css",
  "/COMPONENT-LIB-V2.html": "/backend/brandcomp/COMPONENT-LIB-V2.html",
  "/DESIGN-设备信息-整页-方案C.html": "/_archive/design/DESIGN-设备信息-整页-方案C.html",
  "/DESIGN-设备详情-Shopify风格.html": "/_archive/design/DESIGN-设备详情-Shopify风格.html",
  "/APP-LOGIC.md": "/app/APP-LOGIC.md",
  "/DESIGN-设备信息-整页-方案B.html": "/_archive/design/DESIGN-设备信息-整页-方案B.html",
  "/build_recipe2_pages.py": "/_archive/tools/build_recipe2_pages.py",
  "/DESIGN-商品详情弹窗-方案B-分栏.html": "/_archive/design/DESIGN-商品详情弹窗-方案B-分栏.html",
  "/login.html": "/app/login.html",
  "/RECIPE-DATA-FLOW.html": "/backend/catalog/freshmade/RECIPE-DATA-FLOW.html",
  "/VendSolution_IoT_设备建模与配方参数配置_PRD_v2.0.md": "/backend/machine/VendSolution_IoT_设备建模与配方参数配置_PRD_v2.0.md",
  "/task-detail.html": "/app/task/task-detail.html",
  "/DESIGN-订阅计费中心-页面方案.html": "/backend/billing/DESIGN-订阅计费中心-页面方案.html",
  "/build_recipe_pages.py": "/_archive/tools/build_recipe_pages.py",
  "/restock-door.html": "/app/restock/restock-door.html",
  "/stats-data.js": "/backend/analytics/stats-data.js",
  "/wireframe-prepack-tag.html": "/backend/catalog/wireframe-prepack-tag.html",
  "/cabinet-restock-c.html": "/app/restock/cabinet-restock-c.html",
  "/iot_tables_build.py": "/_archive/tools/iot_tables_build.py",
  "/app-ui.css": "/app/app-ui.css",
  "/vend-solution-user-mgmt.html": "/backend/tenant/vend-solution-user-mgmt.html",
  "/rank-site.html": "/backend/analytics/rank-site.html",
  "/MOBILE-PRD-WIREFRAME.md": "/app/MOBILE-PRD-WIREFRAME.md",
  "/VendSolution_IoT物模型_飞书多维表格_v1.0.xlsx": "/backend/machine/VendSolution_IoT物模型_飞书多维表格_v1.0.xlsx",
  "/restock-form.html": "/app/restock/restock-form.html",
  "/供应商文档AI批量导入-设计方案.md": "/backend/_docs/供应商文档AI批量导入-设计方案.md",
  "/recipe-detail.html": "/backend/catalog/freshmade/recipe-detail.html",
  "/company-settings-wireframe.md": "/backend/tenant/company-settings-wireframe.md",
  "/crop.py": "/_archive/tools/crop.py",
  "/VendSolution_App_点位与预包装商品_手机端PRD_v1.0.md": "/app/VendSolution_App_点位与预包装商品_手机端PRD_v1.0.md",
  "/DESIGN-料仓商品-表格列表.html": "/_archive/design/DESIGN-料仓商品-表格列表.html",
  "/RECIPE-AMERICANO-JOBS.html": "/backend/catalog/freshmade/RECIPE-AMERICANO-JOBS.html",
  "/DESIGN-商品模板-Shopify风格.html": "/_archive/design/DESIGN-商品模板-Shopify风格.html",
  "/app-ui.js": "/app/app-ui.js",
  "/DESIGN-设备信息-整页-方案A.html": "/_archive/design/DESIGN-设备信息-整页-方案A.html",
  "/my.html": "/app/my.html",
  "/DESIGN-料仓商品-列表切换-方案A-深化.html": "/_archive/design/DESIGN-料仓商品-列表切换-方案A-深化.html",
  "/DESIGN-商品模板列表-方案B-信息聚合.html": "/_archive/design/DESIGN-商品模板列表-方案B-信息聚合.html",
  "/loc-lang.png": "/backend/settings/loc-lang.png",
  "/company-settings.html": "/backend/tenant/company-settings.html",
  "/DESIGN-料仓商品-拖动指示线-方案A.html": "/_archive/design/DESIGN-料仓商品-拖动指示线-方案A.html",
  "/RECIPE-FLOW-DESIGN-OPTIONS.html": "/backend/catalog/freshmade/RECIPE-FLOW-DESIGN-OPTIONS.html",
  "/recipe-library.html": "/backend/catalog/freshmade/recipe-library.html",
  "/DESIGN-商品模板列表-方案A-紧凑双列.html": "/_archive/design/DESIGN-商品模板列表-方案A-紧凑双列.html",
  "/site-product.html": "/backend/tenant/site-product.html",
  "/DESIGN-料仓商品-一排五个.html": "/_archive/design/DESIGN-料仓商品-一排五个.html",
  "/vend-solution-localization-prd.html": "/backend/settings/vend-solution-localization-prd.html",
  "/DESIGN-添加商品弹窗-方案A.html": "/_archive/design/DESIGN-添加商品弹窗-方案A.html",
  "/orders.html": "/backend/orders/orders.html",
  "/VendSolution_IoT物模型_飞书多维表格_v1.2.xlsx": "/backend/machine/VendSolution_IoT物模型_飞书多维表格_v1.2.xlsx",
  "/vend-solution-perm-impact.html": "/backend/tenant/vend-solution-perm-impact.html",
  "/MODEL-SLOT-PRD.html": "/backend/brandcomp/MODEL-SLOT-PRD.html",
  "/orders-data.js": "/backend/orders/orders-data.js",
  "/DESIGN-模板入口-方案B-状态标签.html": "/_archive/design/DESIGN-模板入口-方案B-状态标签.html",
  "/cabinet-restock-a.html": "/app/restock/cabinet-restock-a.html",
  "/root-overview-global.png": "/backend/analytics/root-overview-global.png",
  "/DESIGN-料仓商品-列表切换-方案B.html": "/_archive/design/DESIGN-料仓商品-列表切换-方案B.html",
  "/PRD-料仓商品与商品模板-研发交接.md": "/backend/_docs/PRD-料仓商品与商品模板-研发交接.md",
  "/app-overlay.css": "/app/app-overlay.css",
  "/analytics.html": "/backend/analytics/analytics.html",
  "/DESIGN-料仓商品-50商品-批量条吸底.html": "/_archive/design/DESIGN-料仓商品-50商品-批量条吸底.html",
  "/figma-pixel.html": "/backend/_docs/figma-pixel.html",
  "/product-list.html": "/backend/catalog/product-list.html",
  "/device-single-door.html": "/backend/machine/device-single-door.html",
  "/EXCEL-IMPORT-SPEC.html": "/backend/catalog/EXCEL-IMPORT-SPEC.html",
  "/restock.png": "/app/restock/restock.png",
  "/DESIGN-从模板导入-互联卡片一行四个-demo.html": "/_archive/design/DESIGN-从模板导入-互联卡片一行四个-demo.html",
  "/DEVICECFG-WEB-PRD.html": "/backend/machine/DEVICECFG-WEB-PRD.html",
  "/vend-solution-tag-group-prd.html": "/backend/tenant/vend-solution-tag-group-prd.html",
  "/loc-terminal.png": "/backend/settings/loc-terminal.png",
  "/WIREFRAME-coffee-restock-unit.md": "/backend/_docs/WIREFRAME-coffee-restock-unit.md",
  "/stats-fleet.html": "/backend/analytics/stats-fleet.html",
  "/VendSolution_IoT物模型_表设计说明_v1.0.md": "/backend/machine/VendSolution_IoT物模型_表设计说明_v1.0.md",
  "/my.png": "/app/my.png",
  "/recipe2-detail.html": "/backend/catalog/freshmade/recipe2-detail.html",
  "/machines.html": "/backend/machine/machines.html",
  "/VendSolution_现制商品导入模板_v1.0.xlsx": "/backend/catalog/freshmade/VendSolution_现制商品导入模板_v1.0.xlsx",
  "/DESIGN-料仓商品-50商品-一排五个.html": "/_archive/design/DESIGN-料仓商品-50商品-一排五个.html",
  "/product-detail.html": "/backend/catalog/product-detail.html",
  "/restock.html": "/app/restock/restock.html",
  "/restock-done.html": "/app/restock/restock-done.html",
  "/alert-detail.html": "/app/alerts/alert-detail.html",
  "/alerts.html": "/app/alerts/alerts.html",
  "/login-app.html": "/app/login-app.html",
  "/vendsolution_recipe_step_configurator.html": "/backend/catalog/freshmade/vendsolution_recipe_step_configurator.html",
  "/recipe-list.html": "/backend/catalog/freshmade/recipe-list.html",
  "/nav.html": "/app/nav.html",
  "/WEB-DESIGN-SPEC.md": "/backend/_docs/WEB-DESIGN-SPEC.md",
  "/rank-product.html": "/backend/analytics/rank-product.html",
  "/vending-restock.html": "/app/restock/vending-restock.html",
  "/device-coffee.html": "/backend/machine/device-coffee.html",
  "/DESIGN-SPEC.md": "/backend/_docs/DESIGN-SPEC.md",
  "/navigation.html": "/app/navigation.html",
  "/RECIPE-AMERICANO-FLOW.html": "/backend/catalog/freshmade/RECIPE-AMERICANO-FLOW.html",
  "/product-template/index.html": "/backend/catalog/template/index.html",
  "/prepack2/index.html": "/backend/catalog/prepack2/index.html",
  "/payment/index.html": "/backend/payment/index.html",
  "/payment/assets/styles.css": "/backend/payment/assets/styles.css",
  "/app_workorder/ticket-rework.html": "/app/workorder/ticket-rework.html",
  "/app_workorder/ticket-progress.html": "/app/workorder/ticket-progress.html",
  "/app_workorder/ticket-resume.html": "/app/workorder/ticket-resume.html",
  "/app_workorder/index.html": "/app/workorder/index.html",
  "/app_workorder/ticket-complete.html": "/app/workorder/ticket-complete.html",
  "/app_workorder/tickets.html": "/app/workorder/tickets.html",
  "/app_workorder/vend.css": "/app/workorder/vend.css",
  "/app_workorder/ticket-wait.html": "/app/workorder/ticket-wait.html",
  "/app_workorder/ticket-claim.html": "/app/workorder/ticket-claim.html",
  "/app_workorder/ticket-detail.html": "/app/workorder/ticket-detail.html",
  "/app_workorder/ticket-transfer.html": "/app/workorder/ticket-transfer.html",
  "/h5-mini/index.html": "/h5/index.html",
  "/h5-mini/pages/03-商品列表与开锁-App风格优化版.html": "/h5/pages/03-商品列表与开锁-App风格优化版.html",
  "/h5-mini/pages/02-启动解析页.html": "/h5/pages/02-启动解析页.html",
  "/h5-mini/pages/06-我的订单-App风格优化版.html": "/h5/pages/06-我的订单-App风格优化版.html",
  "/h5-mini/pages/03c-开门成功提示-App风格优化版.html": "/h5/pages/03c-开门成功提示-App风格优化版.html",
  "/h5-mini/pages/04-购物完成页-App风格优化版.html": "/h5/pages/04-购物完成页-App风格优化版.html",
  "/h5-mini/pages/07-我的-App风格优化版.html": "/h5/pages/07-我的-App风格优化版.html",
  "/h5-mini/pages/01-扫码首页-方案A2-一体沉浸版.html": "/h5/pages/01-扫码首页-方案A2-一体沉浸版.html",
  "/h5-mini/pages/05-问题反馈页-App风格优化版.html": "/h5/pages/05-问题反馈页-App风格优化版.html",
  "/h5-mini/pages/03b-授权提示弹窗-App风格优化版.html": "/h5/pages/03b-授权提示弹窗-App风格优化版.html",
  "/orders/index.html": "/backend/orders/index.html",
  "/alert-web.html": "/backend/_shell/alert-web.html",
  "/alert-settings.html": "/backend/_shell/alert-settings.html",
  "/notification-center/dist/index.html": "/backend/_shell/notification-center/dist/index.html",
  "/orders/assets/styles.css": "/backend/orders/assets/styles.css",
  "/prepack-catalog.html": "/backend/_shell/prepack-catalog.html",
  "/prepack-v2.html": "/backend/_shell/prepack-v2.html",
  "/prepack-detail-d.html": "/backend/_shell/prepack-detail-d.html",
  "/material-catalog.html": "/backend/_shell/material-catalog.html",
  "/material-v2.html": "/backend/_shell/material-v2.html",
  "/material-detail.html": "/backend/_shell/material-detail.html",
  "/notification-v2.html": "/backend/_shell/notification-v2.html",
  "/alert-settings-v2.html": "/backend/_shell/alert-settings-v2.html",
  "/billing.html": "/backend/_shell/billing.html",
  "/billing-v2.html": "/backend/_shell/billing-v2.html",
  "/settings-person.html": "/backend/_shell/settings-person.html",
  "/settings-company.html": "/backend/_shell/settings-company.html",
  "/settings-users.html": "/backend/_shell/settings-users.html",
  "/settings-roles.html": "/backend/_shell/settings-roles.html",
  "/freshmade-v3.html": "/backend/_shell/freshmade-v3.html",
  "/freshmade-v3-detail.html": "/backend/_shell/freshmade-v3-detail.html",
  "/freshmade-v3-drawer.html": "/backend/_shell/freshmade-v3-drawer.html",
};

const stat = promisify(fs.stat);
const readFile = promisify(fs.readFile);

function safeJoin(root, target) {
  const resolved = path.resolve(root, '.' + path.posix.normalize('/' + target));
  return resolved.startsWith(root + path.sep) || resolved === root ? resolved : null;
}

async function resolveFile(pathname) {
  const clean0 = decodeURIComponent(pathname.split('?')[0].split('#')[0]);
  /* 目录整理后，/app 下的旧原型仍使用根路径相对链接（如 device-double-door.html）。
     优先命中 /app 内真实文件，缺失时回退到根路径别名映射，避免 /app/xxx.html 404。 */
  const lookups = clean0.startsWith('/app/') ? [clean0, '/' + clean0.slice(5)] : [clean0];

  for (const key of lookups) {
    const clean = ALIASES[key] || key;
    if (clean.includes('\0')) continue;

    const segments = clean.split('/').filter(Boolean);
    if (segments.some((s) => BLOCKED.includes(s))) continue;

    const base = safeJoin(ROOT, clean);
    if (!base) continue;

    const candidates = [];
    if (clean.endsWith('/')) {
      candidates.push(path.join(base, 'index.html'));
    } else {
      candidates.push(base);
      if (!path.extname(clean)) {
        candidates.push(base + '.html');
        candidates.push(path.join(base, 'index.html'));
      }
    }

    for (const candidate of candidates) {
      try {
        const info = await stat(candidate);
        if (info.isFile()) return { file: candidate, size: info.size, mtime: info.mtime };
      } catch (_) {
        /* 继续尝试下一个候选 */
      }
    }
  }
  return null;
}

function send(res, status, body, headers = {}) {
  res.writeHead(status, {
    'Content-Type': 'text/html; charset=utf-8',
    'X-Content-Type-Options': 'nosniff',
    ...headers
  });
  res.end(body);
}

const server = http.createServer(async (req, res) => {
  if (req.method !== 'GET' && req.method !== 'HEAD') {
    send(res, 405, 'Method Not Allowed', { Allow: 'GET, HEAD' });
    return;
  }

  const url = new URL(req.url || '/', `http://${req.headers.host || 'localhost'}`);

  if (url.pathname === '/healthz') {
    send(res, 200, 'ok', { 'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'no-store' });
    return;
  }

  let found = null;
  try {
    found = await resolveFile(url.pathname);
  } catch (_) {
    send(res, 400, 'Bad Request');
    return;
  }

  if (!found) {
    send(res, 404, `<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>404 · VendSolution</title>
<style>body{margin:0;min-height:100dvh;display:flex;flex-direction:column;align-items:center;justify-content:center;
background:#F6F7FB;color:#0B102F;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC",system-ui,sans-serif;text-align:center;padding:24px}
b{font-size:56px;font-weight:800;color:#2434C8;letter-spacing:-2px}p{color:#5A6079;font-size:14px;margin:10px 0 22px}
a{display:inline-flex;align-items:center;height:42px;padding:0 18px;border-radius:11px;background:#2434C8;color:#fff;
text-decoration:none;font-size:14px;font-weight:700}</style></head>
<body><b>404</b><p>页面不存在：${url.pathname.replace(/[<>&"]/g, '')}</p><a href="/">返回入口</a></body></html>`,
      { 'Cache-Control': 'no-store' });
    return;
  }

  const ext = path.extname(found.file).toLowerCase();
  const isHtml = ext === '.html' || ext === '.htm';
  const etag = `W/"${found.size.toString(16)}-${Math.round(found.mtime.getTime() / 1000).toString(16)}"`;

  if (req.headers['if-none-match'] === etag) {
    res.writeHead(304, { ETag: etag });
    res.end();
    return;
  }

  const headers = {
    'Content-Type': MIME[ext] || 'application/octet-stream',
    'Content-Length': found.size,
    ETag: etag,
    'Cache-Control': isHtml ? 'no-store' : 'public, max-age=3600'
  };

  if (req.method === 'HEAD') {
    res.writeHead(200, headers);
    res.end();
    return;
  }

  try {
    const data = await readFile(found.file);
    res.writeHead(200, headers);
    res.end(data);
  } catch (_) {
    send(res, 500, 'Internal Server Error', { 'Cache-Control': 'no-store' });
  }
});

server.listen(PORT, HOST, () => {
  console.log(`VendSolution prototype listening on http://${HOST}:${PORT}`);
});

const shutdown = () => server.close(() => process.exit(0));
process.on('SIGTERM', shutdown);
process.on('SIGINT', shutdown);

