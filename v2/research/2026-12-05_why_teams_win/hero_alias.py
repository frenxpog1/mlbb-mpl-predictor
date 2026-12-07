"""Hero name aliases (round 81, 2026-12-06). Liquipedia match pages write many heroes with short template names
(valen, fred, esme, yss, ...), so the same hero appeared under 2-4 names in the draft data. canon() maps every
alias seen in the core, extra and more layers to one name. Ambiguous or junk tokens (val, hc, js, zx, default,
transparent) are left as they are (together < 60 of ~420,000 picks)."""
ALIAS = {
    'arlot': 'arlott', 'bal': 'balmond', 'bea': 'beatrix', 'bene': 'benedetta', 'ceci': 'cecilion', 'cecil': 'cecilion',
    'chang': "chang'e", 'change': "chang'e", 'dyr': 'dyrroth', 'esme': 'esmeralda', 'fara': 'faramis', 'fred': 'fredrinn',
    'gatot': 'gatotkaca', 'gs': 'gusion', 'guin': 'guinevere', 'haya': 'hayabusa', 'hel': 'helcurt', 'iri': 'irithel',
    'jaw': 'jawhead', 'jh': 'jawhead', 'kag': 'kagura', 'khu': 'khufra', 'khuf': 'khufra', 'lance': 'lancelot',
    'lapu': 'lapu-lapu', 'lapu lapu': 'lapu-lapu', 'lapulapu': 'lapu-lapu', 'leo': 'leomord', 'loli': 'lolita',
    'luo': 'luo yi', 'luo-yi': 'luo yi', 'luoyi': 'luo yi', 'mat': 'mathilda', 'mathil': 'mathilda', 'melis': 'melissa',
    'mino': 'minotaur', 'minsi': 'minsitthar', 'nata': 'natalia', 'nova': 'novaria', 'obsi': 'obsidia', 'paq': 'paquito',
    'paqu': 'paquito', 'paqui': 'paquito', 'phove': 'phoveus', 'pove': 'phoveus', 'popol': 'popol and kupa',
    'rafa': 'rafaela', 'rora': 'aurora', 'sele': 'selena', 'sil': 'silvanna', 'teri': 'terizla', 'teriz': 'terizla',
    'terizia': 'terizla', 'tig': 'tigreal', 'vale': 'valentina', 'valen': 'valentina', 'wan': 'wanwan',
    'wu zetian': 'zetian', 'x borg': 'x.borg', 'xb': 'x.borg', 'xborg': 'x.borg', 'yi': 'yi sun-shin',
    'yi sun shin': 'yi sun-shin', 'yisunshin': 'yi sun-shin', 'yss': 'yi sun-shin', 'yu': 'yu zhong', 'yuzhong': 'yu zhong', 'zx': 'zhuxin', 'matilda': 'mathilda',
    'yz': 'yu zhong'}
def canon(h): return ALIAS.get(h, h)
def canon_maps(maps):
    return [dict(m, a=[canon(h) for h in m['a']], b=[canon(h) for h in m['b']]) for m in maps]
