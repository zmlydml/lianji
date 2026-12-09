# -*- coding: utf-8 -*-
"""构建 styles/square/client.html：暗黑像素版 + 正式方格层（64×64）。

  baseline + qmThemeTokens + qmTileArt(像素) + qmSquareTiles
          + qmThemeRuntime + qmTileArtRuntime + qmSquareRuntime
  剥离 6 个块后必须逐字节 == baseline。
  现有 styles/dark、styles/pixel、runtime/ 一律不触碰。
"""
import os, re, hashlib, importlib.util

WB = '/data/workspace/ui_workbench'
BASE = os.path.join(WB, 'baseline.client.html')
OUTDIR = os.path.join(WB, 'styles/square')
os.makedirs(OUTDIR, exist_ok=True)

BLOCKS = [('qmThemeTokens', 'style'), ('qmTileArt', 'style'), ('qmSquareTiles', 'style'),
          ('qmThemeRuntime', 'script'), ('qmTileArtRuntime', 'script'),
          ('qmSquareRuntime', 'script')]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def strip(s):
    for _id, _tag in BLOCKS:
        s = re.sub(r'\n?<' + _tag + r' id="' + _id + r'">.*?</' + _tag + r'>\n?',
                   '\n', s, flags=re.S)
    return s


def main():
    baseline = open(BASE, encoding='utf-8').read()
    assert 'QM_THEME_FRAMEWORK_BEGIN' not in baseline

    mf = load('make_theme_framework', os.path.join(WB, 'make_theme_framework.py'))
    px = load('tile_art_pixel', os.path.join(WB, 'tile_art_pixel.py'))
    sq = load('tile_square', os.path.join(WB, 'tile_square.py'))

    css_blocks = [
        ('qmThemeTokens', mf.TOKENS_CSS),
        ('qmTileArt', px.TILE_ART_CSS),
        ('qmSquareTiles', sq.SQ_CSS_BEGIN + '\n' + sq.SQ_TILES_CSS + '\n' + sq.SQ_CSS_END),
    ]
    js_blocks = [
        ('qmThemeRuntime', mf.RUNTIME_JS),
        ('qmTileArtRuntime', px.TILE_ART_JS),
        ('qmSquareRuntime', sq.SQ_JS_BEGIN + '\n' + sq.SQ_RUNTIME_JS + '\n' + sq.SQ_JS_END),
    ]

    s = baseline
    h = s.rfind('</head>')
    inject_css = ''.join('<style id="%s">\n%s\n</style>\n' % (i, c) for i, c in css_blocks)
    s = s[:h] + inject_css + s[h:]
    b = s.rfind('</body>')
    inject_js = ''.join('<script id="%s">\n%s\n</script>\n' % (i, j) for i, j in js_blocks)
    s = s[:b] + inject_js + s[b:]

    for _id, _tag in BLOCKS:
        assert s.count('<' + _tag + ' id="' + _id + '">') == 1, _id
    assert strip(s) == baseline, '非追加式改动！'

    open(os.path.join(OUTDIR, 'client.html'), 'w', encoding='utf-8').write(s)
    open(os.path.join(OUTDIR, 'qm-square.css'), 'w', encoding='utf-8').write(sq.SQ_TILES_CSS)
    open(os.path.join(OUTDIR, 'qm-square.js'), 'w', encoding='utf-8').write(sq.SQ_RUNTIME_JS)

    print('styles/square/client.html  %d B  md5=%s' %
          (len(s.encode()), hashlib.md5(s.encode()).hexdigest()))
    print('  6 个追加块齐全；剥离后 == baseline %s' %
          hashlib.md5(baseline.encode()).hexdigest()[:12])
    print('  方格层 CSS %d B / JS %d B' % (len(sq.SQ_TILES_CSS), len(sq.SQ_RUNTIME_JS)))
    print('  ✓ styles/dark、styles/pixel、runtime/ 未触碰')


if __name__ == '__main__':
    main()
