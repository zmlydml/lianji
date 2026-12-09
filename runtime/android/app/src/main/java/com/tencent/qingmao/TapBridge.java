package com.tencent.qingmao;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;

import com.taptap.sdk.core.TapTapRegion;
import com.taptap.sdk.core.TapTapSdk;
import com.taptap.sdk.core.TapTapSdkOptions;
import com.taptap.sdk.initializer.api.TapInitCallback;
import com.taptap.sdk.initializer.api.model.ScreenOrientation;
import com.taptap.sdk.kit.internal.callback.TapTapCallback;
import com.taptap.sdk.kit.internal.exception.TapTapException;
import com.taptap.sdk.login.TapTapAccount;
import com.taptap.sdk.login.TapTapLogin;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * 蛊仙传 · TapSDK 基础初始化 + 登录（官方 v4 中国区）
 *
 * 【已按官方文档写死的部分】
 *   统一初始化：TapTapSdkOptions(clientId, clientToken, TapTapRegion.CN)
 *   + setScreenOrientation(LANDSCAPE) + setEnableLog(BuildConfig.DEBUG)
 *   + addInitCallback 取异步结果 + TapTapSdk.init(context, options) 主线程调用。
 *   登录：TapTapLogin.loginWithScopes(activity, String[]{scope}, TapTapCallback&lt;TapTapAccount&gt;)
 *   onSuccess / onFail / onCancel；成功后 TapTapLogin.getCurrentTapAccount() 取最新
 *   Access Token 整包（每次重新取，绝不缓存）。
 *   区域固定 CN → open.tapapis.cn（海外才 open.tapapis.com）。
 *
 *【为什么不 import AccessToken / Scopes】
 *   官方 v4 CN 页面只给出 getAccessToken() 的调用，未给出 AccessToken 内部
 *   kid / token_type / mac_key / mac_algorithm / scopes 是公开字段还是 JavaBean getter。
 *   按「不凭记忆写官方字段名」的约束，这里用反射同时兼容两种形态；缺字段时明确
 *   失败降级，不静默拼出一个半截 token。scope 直接传官方权限名字符串 basic_info /
 *   public_profile（等价于 Scopes.SCOPE_BASIC_INFO / SCOPE_PUBLIC_PROFILE），避免
 *   依赖未经核对的常量名。
 *
 * 【三条不可越过的边界】
 *   ① initOnce() 只能在用户点「确认」之后调用，且进程内只调用一次。
 *   ② Client ID / Client Token 从 BuildConfig 注入，仓库里不出现任何真值。
 *   ③ openid 只是身份凭证，绝不当 accountId；服务端须自行用整包 token 换 openid。
 */
public final class TapBridge {

    /** 保留供旧版占位包的状态字符串对齐（前端 QM_TAP_RESULT 仍按它降级） */
    public static final String ST_PENDING_DOC = "PENDING_OFFICIAL_DOC";
    public static final String ST_NOT_CONFIGURED = "NOT_CONFIGURED";
    public static final String ST_DISABLED = "PRIVACY_REJECTED";
    public static final String ST_INIT_FAIL = "INIT_FAILED";
    public static final String ST_CANCELLED = "CANCELLED";
    public static final String ST_ERROR = "ERROR";

    private static final String PREF = "qm_tap_session";
    private static final String K_SILENT = "silent_valid";
    private static final String K_SCOPES = "scopes";
    private static final String K_TS = "ts";

    private static final AtomicBoolean initialized = new AtomicBoolean(false);
    private static volatile boolean privacyAccepted = false;
    private static volatile boolean initOk = false;
    private static volatile String initState = "NOT_INITIALIZED";
    private static volatile int initErrorCode = 0;
    private static volatile String initErrorMsg = "";

    private TapBridge() { }

    public static void setPrivacyAccepted(boolean v) { privacyAccepted = v; }

    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences(PREF, Context.MODE_PRIVATE);
    }

    public static boolean configured() {
        return !isBlank(BuildConfig.TAP_CLIENT_ID) && !isBlank(BuildConfig.TAP_CLIENT_TOKEN);
    }
    private static boolean isBlank(String s) { return s == null || s.trim().isEmpty(); }

    /** 同意隐私后、主线程调用一次。登录 / 内购等后续服务共用这一份基础初始化。 */
    public static void initOnce(final Activity act) {
        if (!privacyAccepted) { initState = ST_DISABLED; return; }
        if (!configured()) { initState = ST_NOT_CONFIGURED; return; }
        if (!initialized.compareAndSet(false, true)) return;
        try {
            TapTapSdkOptions opt = new TapTapSdkOptions(
                    BuildConfig.TAP_CLIENT_ID,
                    BuildConfig.TAP_CLIENT_TOKEN,
                    TapTapRegion.CN);
            opt.setScreenOrientation(ScreenOrientation.LANDSCAPE);
            opt.setEnableLog(BuildConfig.DEBUG);

            TapTapSdk.addInitCallback(new TapInitCallback() {
                @Override public void onInitSuccess() { initOk = true; initState = "READY"; }
                @Override public void onInitFail(int errorCode, String errorMsg) {
                    initOk = false; initState = ST_INIT_FAIL;
                    initErrorCode = errorCode;                 // 只透传，不造枚举
                    initErrorMsg = errorMsg == null ? "" : errorMsg;
                }
            });
            TapTapSdk.init(act.getApplicationContext(), opt);
            initState = "INITIALIZING";
        } catch (Throwable t) {
            initOk = false; initState = ST_INIT_FAIL;
            initErrorCode = 0;
            initErrorMsg = String.valueOf(t.getMessage());
        }
    }

    public static String state() { return initState; }
    public static boolean ready() { return initOk && privacyAccepted && configured(); }
    public static int initErrorCode() { return initErrorCode; }
    public static String initErrorMsg() { return initErrorMsg; }

    // ==================== 登录（官方 v4，替换 pending_official_doc 占位）====================

    public interface LoginCallback {
        /** state 见上面的 ST_* 常量 / "SUCCESS"；code/msg 为平台原始值，只透传不解释。
         *  accessToken 参数是**整包 JSON 字符串**（kid/token_type/mac_key/mac_algorithm/scopes/client_id）。 */
        void onResult(String state, int code, String msg, String accessToken, String scopes,
                      String openid, String unionid);
    }

    /** 反射读一个字段：优先 getter（驼峰 / 原样），再公开字段，再私有字段。 */
    private static String read(Object o, String name) {
        if (o == null) return null;
        Class<?> c = o.getClass();
        String camel = Character.toUpperCase(name.charAt(0)) + name.substring(1);
        String camel2 = "";
        for (String part : name.split("_")) {
            if (part.isEmpty()) continue;
            camel2 += Character.toUpperCase(part.charAt(0)) + part.substring(1);
        }
        for (String m : new String[]{"get" + camel2, "get" + camel, name}) {
            try {
                Method mm = c.getMethod(m);
                Object v = mm.invoke(o);
                return v == null ? null : String.valueOf(v);
            } catch (Throwable ignore) { }
        }
        for (Field f : new Field[]{safeField(c, name), safeDeclared(c, name)}) {
            if (f == null) continue;
            try {
                f.setAccessible(true);
                Object v = f.get(o);
                return v == null ? null : String.valueOf(v);
            } catch (Throwable ignore) { }
        }
        return null;
    }
    private static Field safeField(Class<?> c, String n) { try { return c.getField(n); } catch (Throwable t) { return null; } }
    private static Field safeDeclared(Class<?> c, String n) { try { return c.getDeclaredField(n); } catch (Throwable t) { return null; } }

    /** scopes 可能是 Set / List / String[] / String，统一成 JSON 数组文本 */
    private static String scopesJson(Object v) {
        if (v == null) return "[]";
        StringBuilder b = new StringBuilder("[");
        if (v.getClass().isArray()) {
            int n = java.lang.reflect.Array.getLength(v);
            for (int i = 0; i < n; i++) {
                if (i > 0) b.append(",");
                b.append(q(String.valueOf(java.lang.reflect.Array.get(v, i))));
            }
        } else if (v instanceof Iterable) {
            boolean first = true;
            for (Object x : (Iterable<?>) v) {
                if (!first) b.append(",");
                first = false;
                b.append(q(String.valueOf(x)));
            }
        } else {
            String s = String.valueOf(v).replaceAll("^\\[|\\]$", "");
            for (String part : s.split("[,;\\s]+")) {
                if (part.isEmpty()) continue;
                if (b.length() > 1) b.append(",");
                b.append(q(part));
            }
        }
        return b.append("]").toString();
    }

    /** JSON 字符串转义（零依赖，不引 org.json） */
    private static String q(String s) {
        if (s == null) return "\"\"";
        StringBuilder b = new StringBuilder("\"");
        for (int i = 0; i < s.length(); i++) {
            char ch = s.charAt(i);
            switch (ch) {
                case '"': b.append("\\\""); break;
                case '\\': b.append("\\\\"); break;
                case '\n': b.append("\\n"); break;
                case '\r': b.append("\\r"); break;
                case '\t': b.append("\\t"); break;
                default:
                    if (ch < 0x20) b.append(String.format("\\u%04x", (int) ch));
                    else b.append(ch);
            }
        }
        return b.append("\"").toString();
    }

    /** 从 AccessToken 对象取整包 → JSON 字符串；缺 kid/mac_key 直接返回 null（不拼半截 token） */
    private static String tokenJson(Object at) {
        if (at == null) return null;
        String kid = read(at, "kid");
        String macKey = read(at, "mac_key");
        if (isBlank(kid) || isBlank(macKey)) return null;
        String tokenType = orEmpty(read(at, "token_type"));
        String alg = orEmpty(read(at, "mac_algorithm"));
        Object scopesObj = null;
        // scopes 也可能是 getter，再单独取一次原始对象
        try { scopesObj = at.getClass().getMethod("getScopes").invoke(at); } catch (Throwable ignore) { }
        if (scopesObj == null) {
            try { Field f = safeDeclared(at.getClass(), "scopes"); if (f != null) { f.setAccessible(true); scopesObj = f.get(at); } }
            catch (Throwable ignore) { }
        }
        String scopes = scopesJson(scopesObj);
        return "{" + q("kid") + ":" + q(kid)
                + "," + q("token_type") + ":" + q(tokenType)
                + "," + q("mac_key") + ":" + q(macKey)
                + "," + q("mac_algorithm") + ":" + q(alg)
                + "," + q("scopes") + ":" + scopes
                + "," + q("client_id") + ":" + q(BuildConfig.TAP_CLIENT_ID)
                + "}";
    }
    private static String orEmpty(String s) { return s == null ? "" : s; }

    /** TapTapException 的 code/msg 官方页未给 getter 名，同样反射，只透传不解释 */
    private static int errCode(TapTapException e) {
        for (String m : new String[]{"getCode", "getErrorCode", "getErrCode"}) {
            try {
                Object v = e.getClass().getMethod(m).invoke(e);
                if (v instanceof Number) return ((Number) v).intValue();
            } catch (Throwable ignore) { }
        }
        return 0;
    }
    private static String errMsg(TapTapException e) {
        try { return String.valueOf(e.getMessage()); } catch (Throwable t) { return ""; }
    }

    public static void login(final Activity act, final String scope, final LoginCallback cb) {
        if (!privacyAccepted) { cb.onResult(ST_DISABLED, 0, "用户未同意隐私政策", null, null, null, null); return; }
        if (!configured()) { cb.onResult(ST_NOT_CONFIGURED, 0, "未配置 Client ID / Client Token", null, null, null, null); return; }
        if (!initOk) { cb.onResult(ST_INIT_FAIL, initErrorCode, initErrorMsg, null, null, null, null); return; }
        // 官方权限名：basic_info 可无感登录（最小闭环）；public_profile 会拉起授权页
        final String s = ("public_profile".equals(scope)) ? "public_profile" : "basic_info";
        final String[] scopes = new String[]{ s };
        try {
            TapTapLogin.loginWithScopes(act, scopes, new TapTapCallback<TapTapAccount>() {
                @Override public void onSuccess(TapTapAccount account) {
                    try {
                        // 官方：不缓存 Access Token，每次需要时重新通过 SDK 取最新值
                        TapTapAccount cur = TapTapLogin.getCurrentTapAccount();
                        if (cur == null) cur = account;
                        Object at = cur.getAccessToken();
                        String json = tokenJson(at);
                        if (json == null) {
                            cb.onResult(ST_ERROR, 0, "Access Token 整包字段读取失败", null, s, null, null);
                            return;
                        }
                        // 只记「本机登录态有效」标记，绝不缓存 Access Token 本身
                        markSilent(act, s);
                        // openid / unionid 只透传给前端展示用；服务端一律自行换回，绝不采信
                        cb.onResult("SUCCESS", 0, "", json, s,
                                read(cur, "openId"), read(cur, "unionId"));
                    } catch (Throwable t) {
                        cb.onResult(ST_ERROR, 0, "读取 Access Token 异常：" + t.getMessage(), null, s, null, null);
                    }
                }
                @Override public void onCancel() {
                    cb.onResult(ST_CANCELLED, 0, "用户取消授权", null, s, null, null);
                }
                @Override public void onFail(TapTapException exception) {
                    // 只透传官方登录章节的 code/msg，不串合规认证回调码
                    cb.onResult(ST_ERROR, errCode(exception), errMsg(exception), null, s, null, null);
                }
            });
        } catch (Throwable t) {
            cb.onResult(ST_ERROR, 0, "SDK 登录调用异常：" + t.getMessage(), null, s, null, null);
        }
    }

    /** 静默登录：本机登录态有效期 + SDK 侧当前账号校验，失效即清态，不循环弹窗 */
    public static boolean silentReady(Context c) {
        if (!privacyAccepted || !configured() || !initOk) return false;
        SharedPreferences p = prefs(c);
        if (!p.getBoolean(K_SILENT, false)) return false;
        long ts = p.getLong(K_TS, 0L);
        if (ts <= 0L || System.currentTimeMillis() - ts > 30L * 24 * 3600 * 1000) {
            clearSilent(c);
            return false;
        }
        try {
            if (TapTapLogin.getCurrentTapAccount() == null) { clearSilent(c); return false; }
        } catch (Throwable t) {
            clearSilent(c);
            return false;
        }
        return true;
    }

    public static String cachedScopes(Context c) { return prefs(c).getString(K_SCOPES, ""); }

    public static void markSilent(Context c, String scopes) {
        prefs(c).edit().putBoolean(K_SILENT, true)
                .putString(K_SCOPES, scopes == null ? "" : scopes)
                .putLong(K_TS, System.currentTimeMillis()).apply();
    }

    public static void clearSilent(Context c) {
        prefs(c).edit().remove(K_SILENT).remove(K_SCOPES).remove(K_TS).apply();
    }
}
