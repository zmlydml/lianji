# -*- coding: utf-8 -*-
"""平行试验构建器：在不碰现有 runtime/ 的前提下，产出「暗黑像素风」完整前端副本。

  styles/dark/client.html   第 4 轮暗黑风（用户说「先保留」的那版，原样留档）
  styles/pixel/client.html  第 5 轮暗黑像素风（本轮试验）

两者都从同一个干净基线注入 4 个追加块：
  qmThemeTokens / qmTileArt / qmThemeRuntime / qmTileArtRuntime
剥离后都必须逐字节 == baseline.client.html。
"""
import os, re, hashlib, importlib.util

WB = '/data/workspace/ui_workbench'
BASE = os.path.join(WB, 'baseline.client.html')
OUT = os.path.join(WB, 'styles')
os.makedirs(OUT, exist_ok=True)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def strip_existing(s):
    for _id, _tag in [('qmThemeTokens', 'style'), ('qmTileArt', 'style'),
                      ('qmThemeRuntime', 'script'), ('qmTileArtRuntime', 'script')]:
        s = re.sub(r'\n?<' + _tag + r' id="' + _id + r'">.*?</' + _tag + r'>\n?', '\n', s, flags=re.S)
    return s


def build(baseline, tokens, art_css, theme_js, art_js):
    s = baseline
    css_tokens = '<style id="qmThemeTokens">\n' + tokens + '\n</style>\n'
    css_art = '<style id="qmTileArt">\n' + art_css + '\n</style>\n'
    js_theme = '<script id="qmThemeRuntime">\n' + theme_js + '\n</script>\n'
    js_art = '<script id="qmTileArtRuntime">\n' + art_js + '\n</script>\n'
    h = s.rfind('</head>')
    b = s.rfind('</body>')
    if h < 0 or b < 0:
        raise RuntimeError('找不到 </head> 或 </body>')
    s = s[:h] + css_tokens + css_art + s[h:]
    b = s.rfind('</body>')
    return s[:b] + js_theme + js_art + s[b:]


def main():
    baseline = open(BASE, encoding='utf-8').read()
    assert 'QM_THEME_FRAMEWORK_BEGIN' not in baseline, '基线已被污染'

    # 主题框架的令牌层 / 运行时：从主构建器里取，保证与暗黑版完全一致
    import make_theme_framework as mf
    tokens, theme_js = mf.TOKENS_CSS, mf.RUNTIME_JS

    # 第 4 轮（暗黑）：原样留档
    dark = load('tile_art_gen', os.path.join(WB, 'tile_art_gen.py'))
    dark_html = build(baseline, tokens, dark.TILE_ART_CSS, theme_js, dark.TILE_ART_JS)

    # 第 5 轮（暗黑像素）：本轮试验
    pixel = load('tile_art_pixel', os.path.join(WB, 'tile_art_pixel.py'))
    pixel_html = build(baseline, tokens, pixel.TILE_ART_CSS, theme_js, pixel.TILE_ART_JS)

    for name, html, css, js in [
        ('dark', dark_html, dark.TILE_ART_CSS, dark.TILE_ART_JS),
        ('pixel', pixel_html, pixel.TILE_ART_CSS, pixel.TILE_ART_JS),
    ]:
        d = os.path.join(OUT, name)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'client.html'), 'w', encoding='utf-8').write(html)
        open(os.path.join(d, 'qm-tile-art.css'), 'w', encoding='utf-8').write(css)
        open(os.path.join(d, 'qm-tile-art.js'), 'w', encoding='utf-8').write(js)
        assert strip_existing(html) == baseline, name + ' 非追加式改动！'
        for _id, _tag in [('qmThemeTokens', 'style'), ('qmTileArt', 'style'),
                          ('qmThemeRuntime', 'script'), ('qmTileArtRuntime', 'script')]:
            assert html.count('<' + _tag + ' id="' + _id + '">') == 1
        ver = re.search(r"VERSION:'([^']+)'", js).group(1)
        sty = re.search(r"STYLE:'([^']+)'", js).group(1)
        print('%-6s %8d B  md5=%s  %s / %s  CSS %d B' % (
            name, len(html), hashlib.md5(html.encode()).hexdigest()[:12], ver, sty, len(css)))

    print('✓ 两版剥离 4 块后均逐字节 == baseline（md5 %s）'
          % hashlib.md5(baseline.encode()).hexdigest()[:12])
    print('✓ 现有 runtime/ 未被触碰')


if __name__ == '__main__':
    main()
