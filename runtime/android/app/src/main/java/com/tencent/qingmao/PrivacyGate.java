package com.tencent.qingmao;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.SharedPreferences;
import android.text.method.LinkMovementMethod;
import android.text.util.Linkify;
import android.widget.TextView;

/**
 * 蛊仙传 · 首次启动隐私政策门控
 *
 * 硬约束（上架会卡，逐条别被后续改动无意破坏）：
 *  ① 弹窗**只有「确认」「拒绝」两个按钮**，没有第三个按钮、没有「查看政策」按钮、
 *     没有默认勾选、没有倒计时自动同意、不可点外部取消、不可按返回键跳过。
 *     政策全文、第三方 SDK 披露、权限说明全部直接铺在可滚动正文里；
 *     TapSDK 隐私政策链接以正文内的文字链呈现（不是按钮）。
 *  ② 决策落盘前 **不加载 WebView、不初始化 TapSDK、不拉热更、不请求任何权限**。
 *     WebView 一旦加载，client.html 的 qm014 埋点就会开始上报 telemetry，
 *     那就成了「同意前已采集」，直接违反验收判据。
 *  ③ 「拒绝」不是退出：不初始化 TapSDK，游戏照常加载并走自建入口（双轨兜底）。
 *  ④ 申请任何具体权限前，另弹一个同样只有「同意」「拒绝」两按钮的原因说明。
 */
public final class PrivacyGate {

    public static final String PREF = "qm_privacy";
    public static final String K_DECISION = "decision_v1";   // "" / "accept" / "reject"
    public static final String K_AT = "decision_at";
    public static final String ACCEPT = "accept";
    public static final String REJECT = "reject";

    public interface Callback { void onDecision(boolean accepted); }

    private PrivacyGate() { }

    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences(PREF, Context.MODE_PRIVATE);
    }

    public static String decision(Context c) {
        return prefs(c).getString(K_DECISION, "");
    }
    public static boolean isAccepted(Context c) { return ACCEPT.equals(decision(c)); }

    private static void save(Context c, String v) {
        prefs(c).edit().putString(K_DECISION, v).putLong(K_AT, System.currentTimeMillis()).apply();
    }

    /** 首次启动调用；已有决策则直接回调，不再弹窗。 */
    public static void show(final Activity act, final Callback cb) {
        String d = decision(act);
        if (ACCEPT.equals(d)) { cb.onDecision(true); return; }
        if (REJECT.equals(d)) { cb.onDecision(false); return; }

        String body = act.getString(R.string.privacy_full_text);
        String url = act.getString(R.string.tap_privacy_url);
        if (url != null && url.trim().isEmpty()) {
            body = body.replace("{{TAP_PRIVACY_URL}}",
                    act.getString(R.string.tap_privacy_url_pending));
        } else {
            body = body.replace("{{TAP_PRIVACY_URL}}", url == null ? "" : url.trim());
        }

        AlertDialog.Builder b = new AlertDialog.Builder(act);
        b.setTitle(R.string.privacy_title);
        b.setMessage(body);
        b.setCancelable(false);
        // 严格两个按钮：PositiveButton + NegativeButton，不设 NeutralButton
        b.setPositiveButton(R.string.btn_confirm, (dlg, which) -> {
            save(act, ACCEPT);
            cb.onDecision(true);
        });
        b.setNegativeButton(R.string.btn_reject, (dlg, which) -> {
            save(act, REJECT);
            cb.onDecision(false);
        });
        AlertDialog dlg = b.create();
        dlg.setCanceledOnTouchOutside(false);
        dlg.show();
        // 正文内的 TapSDK 隐私政策链接做成文字链（仍不是按钮）
        try {
            TextView tv = (TextView) dlg.findViewById(android.R.id.message);
            if (tv != null) {
                Linkify.addLinks(tv, Linkify.WEB_URLS);
                tv.setMovementMethod(LinkMovementMethod.getInstance());
                tv.setLinksClickable(true);
            }
        } catch (Exception ignored) { }
    }

    /** 权限申请前的原因说明：同样只有「同意」「拒绝」两个按钮。 */
    public static void showPermissionReason(final Activity act, final Callback cb) {
        AlertDialog.Builder b = new AlertDialog.Builder(act);
        b.setTitle(R.string.permission_reason_title);
        b.setMessage(R.string.permission_reason_text);
        b.setCancelable(false);
        b.setPositiveButton(R.string.btn_confirm, (dlg, which) -> cb.onDecision(true));
        b.setNegativeButton(R.string.btn_reject, (dlg, which) -> cb.onDecision(false));
        AlertDialog dlg = b.create();
        dlg.setCanceledOnTouchOutside(false);
        dlg.show();
    }
}
