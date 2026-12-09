/* =========================================================================
 * server/tap_account_map.js —— Tap 身份 → 既有 accountId 映射（独立文件）
 *
 * 双轨模型（补充条款第 1、4 节）：
 *   Tap 登录 = 身份凭证层（谁在登）
 *   accountId = 数据主键层（数据挂在哪）
 * 两层叠加，不是替换。后端账号体系一行不删、主键一个字节不改。
 *
 * 硬约束：
 *  · openid 只进本映射表，不进 netlog.accountId、不做 anchors/ 文件名、
 *    不改 store.savePlayer 主键、不当会话凭证。
 *    （openid 是标准 Base64，含 / + =，拿去当文件名会建出子目录或直接报错）
 *  · 独立目录，不碰 qingmao.db* / server/data/ / ROOT / require / npm install。
 *  · append-only NDJSON + 内存索引；不迁移、不重写既有任何一行。
 *
 * 零 npm 依赖，只用 node 内置模块。
 * ========================================================================= */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');

/**
 * 由 openid 派生 accountId（任务单：openid 是标准 Base64，含 / + =，
 * 绝不能直接当文件名 / 账号主键）。
 *  · 确定性：同一 openid 永远得到同一 id，重复登录不会建出第二个号
 *  · 长度 20（tap_ + 16 hex），满足 hello 的 /^[\w\u4e00-\u9fa5.-]{2,20}$/
 *  · 不含 openid 原文，不泄漏平台标识
 */
function deriveAccountId(openid) {
  const h = crypto.createHash('sha256')
    .update('qm_tap_v4|' + String(openid || ''), 'utf8').digest('hex');
  return 'tap_' + h.slice(0, 16);
}

/** 昵称：Tap 用 basic_info 时不返回昵称，按 id 派生并保证唯一（由调用方重试后缀） */
function deriveNick(accountId, seq) {
  return '蛊师' + String(accountId).slice(4, 10) + (seq ? String(seq) : '');
}

module.exports.deriveAccountId = deriveAccountId;
module.exports.deriveNick = deriveNick;

module.exports.init = function init(opts) {
  opts = opts || {};
  const dir = path.resolve(opts.dir || path.join(__dirname, 'tapmap'));
  const file = path.join(dir, 'account_map.ndjson');
  const internalLog = path.join(dir, 'internal.log');
  try { fs.mkdirSync(dir, { recursive: true }); } catch (e) { }

  const byOpenid = new Map();
  const byAccount = new Set();
  let rows = 0, conflicts = 0;

  // 启动加载：坏行跳过但不重写文件（保留原始证据）
  try {
    const raw = fs.readFileSync(file, 'utf-8');
    for (const line of raw.split('\n')) {
      if (!line.trim()) continue;
      try {
        const r = JSON.parse(line);
        if (!r || !r.openid || !r.accountId) continue;
        if (byOpenid.has(r.openid)) { conflicts++; continue; }
        byOpenid.set(r.openid, r);
        byAccount.add(r.accountId);
        rows++;
      } catch (e) { }
    }
  } catch (e) { /* 首次启动无文件，正常 */ }

  function appendRow(r) {
    fs.appendFileSync(file, JSON.stringify(r) + '\n', 'utf-8');
  }

  /** 查到 openid → 直接沿用旧 accountId（老玩家绑定，存档不动） */
  function lookup(openid) {
    const r = byOpenid.get(String(openid || ''));
    return r ? r.accountId : null;
  }

  /** 写一行映射。openid 已存在且指向别的账号 → 冲突，绝不覆盖 */
  function bind(openid, accountId, unionid, scope) {
    const oid = String(openid || ''), aid = String(accountId || '');
    if (!oid || !aid) return { ok: false, reason: 'EMPTY_KEY' };
    if (byOpenid.has(oid)) {
      const old = byOpenid.get(oid);
      if (old.accountId !== aid) { conflicts++; return { ok: false, reason: 'MAP_CONFLICT' }; }
      old.lastLoginAt = Date.now();
      if (scope) old.scope = String(scope);
      appendRow({ openid: oid, accountId: aid, unionid: old.unionid || null,
        scope: old.scope || null, createdAt: old.createdAt, lastLoginAt: old.lastLoginAt,
        kind: 'login' });
      return { ok: true, accountId: aid, existed: true };
    }
    const r = { openid: oid, accountId: aid, unionid: unionid || null,
      scope: scope || null, createdAt: Date.now(), lastLoginAt: Date.now(), kind: 'bind' };
    byOpenid.set(oid, r); byAccount.add(aid); rows++;
    appendRow(r);
    return { ok: true, accountId: aid, existed: false };
  }

  /** 内部错误单独打日志，与平台错误码分开（补充条款第 8 节） */
  function logInternal(kind, detail) {
    try {
      fs.appendFileSync(internalLog,
        JSON.stringify({ at: Date.now(), kind: String(kind), detail: String(detail || '') }) + '\n',
        'utf-8');
    } catch (e) { }
  }

  function stats() {
    return { rows, conflicts, byAccount: byAccount.size, dir,
      file, log: internalLog };
  }

  return { lookup, bind, logInternal, stats, dir, deriveAccountId, deriveNick };
};
