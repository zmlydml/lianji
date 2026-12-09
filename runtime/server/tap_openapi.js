/* =========================================================================
 * server/tap_openapi.js —— 官方 v4：用 Access Token 整包换 openid
 *
 * 链路（developer.taptap.cn/docs/sdk/taptap-login/taptap-oauth/，v4，中国区）：
 *   客户端 SDK 登录 → Access Token { kid, token_type, mac_key, mac_algorithm, scopes }
 *   → 客户端把整包发给游戏服务端
 *   → 本模块用 kid + mac_key 按 HMAC-SHA1 签出 MAC Authorization 头
 *   → GET https://open.tapapis.cn/account/basic-info/v1?client_id=<Client ID>
 *   → 只采信平台返回的 openid / unionid
 *
 * 【安全底线】
 *  · 绝不采信客户端附带的 openid（典型鉴权绕过）；openid 只来自本模块出网换回。
 *  · mac_key 只在内存里用：不落日志、不落库、不缓存、用完即弃。
 *    mac_key 与开发者控制台固定不变的 Server Secret 是两个不同的值，勿混用。
 *  · Client ID 是公开值（客户端初始化本就持有、会随 APK 分发），不是密钥；
 *    服务端零环境变量、零 npm 依赖。
 *  · 错误响应体不打进日志（可能含凭证相关信息）。
 *  · 出网有超时上限 + 有限重试 + 失败降级，任何异常终点都是「还能进游戏」。
 *
 * 区域：中国区固定 open.tapapis.cn（海外才 open.tapapis.com）。
 * 不碰 cloud.tapapis.cn 那套 S2S 签名（Server Secret + HMAC-SHA256），与本链无关。
 * ========================================================================= */
'use strict';

const crypto = require('node:crypto');

const HOST = 'open.tapapis.cn';
const PORT = '443';
const API_PATH = '/account/basic-info/v1';
// Client ID 为公开值，非密钥；如后台换应用，只改这一处（不新增环境变量）。
const DEFAULT_CLIENT_ID = '6co23twkhg6pmc6vab';
const DEFAULT_TIMEOUT_MS = 3000;
const MAX_ATTEMPTS = 3;          // server_error / 5xx / 超时：总尝试次数上限
const RETRY_BACKOFF_MS = 220;

let CFG = null;

/** 由 index.js 启动时调用一次；clientId 可覆盖但不从环境变量取 */
function configure(cfg) {
  CFG = Object.assign({
    clientId: DEFAULT_CLIENT_ID,
    host: HOST,
    port: PORT,
    path: API_PATH,
    timeoutMs: DEFAULT_TIMEOUT_MS,
    maxAttempts: MAX_ATTEMPTS
  }, cfg || {});
  return { clientId: CFG.clientId, host: CFG.host, path: CFG.path };
}

/** 内部错误分类：与平台错误码分开，便于 gate.py 区分「平台问题 / 我们的问题」 */
const INTERNAL = {
  NO_TOKEN: 'NO_ACCESS_TOKEN',
  BAD_TOKEN: 'BAD_ACCESS_TOKEN',
  NOT_CONFIGURED: 'OPENAPI_NOT_CONFIGURED',
  TIMEOUT: 'OPENAPI_TIMEOUT',
  HTTP_5XX: 'OPENAPI_5XX',
  BAD_RESPONSE: 'OPENAPI_BAD_RESPONSE',
  PLATFORM: 'OPENAPI_FAILED',
  OLD_FORMAT: 'OLD_TOKEN_FORMAT'
};

/** 按官方表分流：这些不重试，重试只会放大故障；server_error / 5xx / 超时才有限重试 */
const NO_RETRY_CODES = new Set([
  'invalid_request', 'invalid_time', 'invalid_client', 'access_denied',
  'insufficient_scope', 'forbidden', 'not_found'
]);

/** 官方固定样例自检（任务单第八节第①步）。不联网、不碰线上，可随时 node -e 调用 */
function macOf(kid, macKey, ts, nonce, uri) {
  const raw = [String(ts), String(nonce), 'GET', uri, HOST, PORT].join('\n') + '\n\n';
  const mac = crypto.createHmac('sha1', String(macKey)).update(raw).digest('base64');
  return 'MAC id="' + String(kid) + '",ts="' + String(ts) + '",nonce="' +
    String(nonce) + '",mac="' + mac + '"';
}
function selfTest() {
  const uri = API_PATH + '?client_id=demo_client_id';
  const h = macOf('demo_kid', 'demo_mac_key', '1618221750', 'adssd', uri);
  return {
    ok: h.indexOf('mac="oYWjWxKzPBbeK2xKY7+ADJKAlmE="') >= 0,
    header: h,
    expect: 'MAC id="demo_kid",ts="1618221750",nonce="adssd",mac="oYWjWxKzPBbeK2xKY7+ADJKAlmE="'
  };
}

function normToken(t) {
  if (!t || typeof t !== 'object') return null;   // 老包只发字符串 → 明确降级，不猜
  const kid = String(t.kid || '').trim();
  const macKey = String(t.mac_key || '').trim();
  const tokenType = String(t.token_type || '').trim().toLowerCase();
  const alg = String(t.mac_algorithm || '').trim().toLowerCase();
  if (!kid || !macKey) return null;
  // 签算前先校验，不硬编码假设（任务单第七节第 3 条）
  if (tokenType !== 'mac' || alg !== 'hmac-sha-1') return null;
  return { kid, macKey, scopes: t.scopes };
}

function scopesText(s) {
  if (Array.isArray(s)) return s.join(',');
  if (s && typeof s === 'object' && typeof s.toString === 'function' && s !== Object.prototype)
    return Array.from(s).join(',');
  return String(s || '');
}

function platformCode(body) {
  // 只从响应体里取错误码用于分流；响应体本身绝不进日志
  try {
    const j = typeof body === 'string' ? JSON.parse(body) : (body || {});
    return String(j.error || j.code || j.error_code || '').trim();
  } catch (e) { return ''; }
}

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

async function once(t, clientId) {
  const cfg = CFG || configure();
  const uri = cfg.path + '?client_id=' + encodeURIComponent(clientId || cfg.clientId);
  const ts = String(Math.floor(Date.now() / 1000));
  const nonce = crypto.randomBytes(8).toString('hex');
  const authz = macOf(t.kid, t.macKey, ts, nonce, uri);

  const ctl = new AbortController();
  const timer = setTimeout(() => { try { ctl.abort(); } catch (e) {} }, cfg.timeoutMs);
  let resp;
  try {
    resp = await fetch('https://' + cfg.host + uri, {
      method: 'GET',
      headers: { Authorization: authz, Accept: 'application/json' },
      signal: ctl.signal
    });
  } catch (e) {
    return { kind: 'timeout', internal: INTERNAL.TIMEOUT, reason: '出网超时或不可达' };
  } finally {
    clearTimeout(timer);
  }

  let body = '';
  try { body = await resp.text(); } catch (e) { /* 空响应体按下面分流 */ }

  if (resp.status >= 500) {
    return { kind: 'retry', internal: INTERNAL.HTTP_5XX, reason: '平台 5xx',
      code: platformCode(body) || 'server_error' };
  }
  if (!resp.ok) {
    const code = platformCode(body);
    const retryable = !code || code === 'server_error' || !NO_RETRY_CODES.has(code);
    return { kind: retryable ? 'retry' : 'fail', internal: INTERNAL.PLATFORM,
      code: code || 'http_' + resp.status, reason: '平台拒绝（' + (code || resp.status) + '）' };
  }
  let j;
  try { j = JSON.parse(body); } catch (e) {
    return { kind: 'fail', internal: INTERNAL.BAD_RESPONSE, reason: '响应不是合法 JSON' };
  }
  const openid = String(j.openid || j.openId || '').trim();
  const unionid = String(j.unionid || j.unionId || '').trim();
  if (!openid) {
    return { kind: 'fail', internal: INTERNAL.BAD_RESPONSE, reason: '响应缺少 openid' };
  }
  return { kind: 'ok', openid, unionid, scopes: scopesText(t.scopes) };
}

/**
 * @param {object|string} token Access Token 整包（对象）；旧版字符串一律降级
 * @param {function} cb 回参 { ok, openid, unionid, scopes, fallback, internal, reason, platformCode }
 */
function verify(token, cb) {
  // 回调内部异常绝不静默吞掉：否则客户端收不到 ack 会一直卡在「正在同步」。
  // 降级回包只带内部错误分类，不带 token / mac_key / kid。
  const done = (r) => {
    try { cb(r); }
    catch (e) {
      // 只打异常类型，不打 message（避免任何潜在内容进入日志）
      console.error('[tap] verify 回调异常（已降级）: ' + (e && e.name ? e.name : 'Error'));
      try {
        cb({ ok: false, fallback: true, internal: 'CALLBACK_ERROR',
          reason: '服务端处理异常，降级自建账号入口' });
      } catch (e2) { /* 已尽最大努力，不再递归 */ }
    }
  };
  if (!token || typeof token !== 'object') {
    return done({ ok: false, fallback: true, internal: INTERNAL.OLD_FORMAT,
      reason: '旧格式（仅 access_token 字符串）不支持，降级自建账号入口' });
  }
  const t = normToken(token);
  if (!t) {
    return done({ ok: false, fallback: true, internal: INTERNAL.BAD_TOKEN,
      reason: 'Access Token 缺 kid/mac_key 或 token_type/mac_algorithm 不匹配' });
  }
  const cfg = CFG || configure();
  const clientId = cfg.clientId;
  if (!clientId) {
    return done({ ok: false, fallback: true, internal: INTERNAL.NOT_CONFIGURED,
      reason: '缺少 Client ID' });
  }

  (async () => {
    let last = null;
    for (let i = 0; i < cfg.maxAttempts; i++) {
      last = await once(t, clientId);
      if (last.kind === 'ok') {
        // mac_key / kid / 整包 token 到此为止，不再向下传递，也不进任何日志
        return done({ ok: true, openid: last.openid, unionid: last.unionid,
          scopes: last.scopes, fallback: false });
      }
      if (last.kind !== 'retry' || i === cfg.maxAttempts - 1) break;
      await sleep(RETRY_BACKOFF_MS * (i + 1));
    }
    return done({ ok: false, fallback: true,
      internal: last ? last.internal : INTERNAL.PLATFORM,
      reason: last ? last.reason : '未知失败',
      platformCode: last ? (last.code || '') : '' });
  })().catch(() => done({ ok: false, fallback: true,
    internal: INTERNAL.PLATFORM, reason: '出网链路异常，降级自建账号入口' }));
}

module.exports = { configure, verify, selfTest, macOf, INTERNAL, NO_RETRY_CODES,
  DEFAULT_CLIENT_ID, DEFAULT_TIMEOUT_MS };
