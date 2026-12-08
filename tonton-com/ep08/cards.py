"""Rend les sous-titres (PNG transparents 1080x260) et les habillages intro/outro de Tonton Com ép. 8."""
import base64, json
from playwright.sync_api import sync_playwright
F='/home/claude/render/node_modules/@fontsource/poppins/files/'
def b64(p): return base64.b64encode(open(p,'rb').read()).decode()
faces=''.join(f"@font-face{{font-family:'Poppins';font-weight:{w};font-style:normal;src:url(data:font/woff2;base64,{b64(F+f'poppins-latin-{w}-normal.woff2')}) format('woff2')}}" for w in (500,600,700,800,900))
LOGO='data:image/png;base64,'+b64('/home/claude/black/logo_blanc.png')
NAVY='#0A1038'; GOLD='#F5B323'
# (id, texte avec *mots-clés*)
SUBS=[
 ('A1a','Tonton, pendant les *fêtes*, je *ferme* ma boutique…'),('A1b','…et mes *réseaux* aussi !'),
 ('T1a','Tes *réseaux* aussi ?'),('T1b','Mais tes *clients*, eux, ne ferment pas leur *téléphone*.'),
 ('A2','Mais je n\'ai pas le *temps* de publier pendant les fêtes !'),
 ('T2a','Justement : tu *prépares* tout maintenant,'),('T2b','et tu *programmes*.'),
 ('A3','*Programmer*… comment ça ?'),
 ('T3a','Tu crées tes posts en *une après-midi*,'),('T3b','tu choisis les dates, et ils partent *tout seuls*.'),
 ('A4','Même le *25* et le *31* ?'),
 ('T4a','Surtout le *25* et le *31* !'),('T4b','Tes *vœux*, tes *horaires*, ta *promo* de janvier.'),
 ('A5a','Donc je me *repose*…'),('A5b','…et ma page *travaille* pour moi !'),
 ('T5a','Voilà ! Retiens bien :'),('T5b','je *prépare*, je *programme*, je reste *visible*.'),
 ('T6','*Tonton Com.* La com\' expliquée simplement.'),
]
def fmt(t):
    out='';on=False
    for part in t.split('*'):
        out+=(f'<b>{part}</b>' if on else part); on=not on
    return out
CSS=f"""{faces}*{{margin:0;padding:0;box-sizing:border-box}}body{{background:transparent;font-family:Poppins}}
.sub{{width:1080px;height:260px;display:flex;align-items:flex-start;justify-content:center;padding-top:6px}}
.pill{{max-width:960px;background:rgba(10,16,56,.82);border:3px solid rgba(245,179,35,.9);border-radius:28px;padding:18px 34px 20px;
color:#fff;font-weight:800;font-size:50px;line-height:1.22;text-align:center;letter-spacing:-.3px;box-shadow:0 10px 30px rgba(0,0,0,.35)}}
.pill b{{color:{GOLD};font-weight:900}}"""
def subhtml(t): return f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><style>{CSS}</style></head><body><div id="v" class="sub"><div class="pill">{fmt(t)}</div></div></body></html>'
INTRO=f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><style>{faces}*{{margin:0;padding:0;box-sizing:border-box}}body{{background:transparent;font-family:Poppins}}
#v{{width:1080px;height:1920px;position:relative;background:linear-gradient(180deg,rgba(10,16,56,.55) 0%,rgba(10,16,56,.25) 35%,rgba(10,16,56,.25) 60%,rgba(10,16,56,.85) 100%)}}
.logo{{position:absolute;top:150px;left:50%;transform:translateX(-50%);width:300px}}
.box{{position:absolute;left:70px;right:70px;top:720px;text-align:center;color:#fff}}
.tag{{display:inline-block;background:{GOLD};color:{NAVY};font-weight:900;font-size:46px;letter-spacing:6px;padding:12px 34px;border-radius:14px}}
.ep{{margin-top:34px;font-weight:700;font-size:40px;letter-spacing:10px;color:{GOLD}}}
.t{{margin-top:18px;font-weight:900;font-size:118px;line-height:1.02;letter-spacing:-2px;text-shadow:0 8px 30px rgba(0,0,0,.5)}}
.line{{width:180px;height:8px;background:{GOLD};border-radius:4px;margin:40px auto 0}}</style></head>
<body><div id="v"><img class="logo" src="{LOGO}"><div class="box"><div class="tag">TONTON COM</div><div class="ep">ÉPISODE 8</div><div class="t">Fermé pour<br>les fêtes&nbsp;?</div><div class="line"></div></div></div></body></html>"""
OUTRO=f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><style>{faces}*{{margin:0;padding:0;box-sizing:border-box}}body{{font-family:Poppins}}
#v{{width:1080px;height:1920px;position:relative;background:radial-gradient(circle at 50% 38%,#18235f 0%,{NAVY} 62%);color:#fff;text-align:center}}
.logo{{position:absolute;top:520px;left:50%;transform:translateX(-50%);width:560px}}
.sig{{position:absolute;top:1010px;left:0;right:0;font-weight:700;font-size:44px;letter-spacing:3px;color:{GOLD}}}
.cta{{position:absolute;top:1170px;left:120px;right:120px;font-weight:800;font-size:54px;line-height:1.2}}
.ct{{position:absolute;top:1420px;left:0;right:0;font-weight:600;font-size:38px;line-height:1.6;color:rgba(255,255,255,.9)}}
.bar{{position:absolute;bottom:0;left:0;right:0;height:16px;background:{GOLD}}}</style></head>
<body><div id="v"><img class="logo" src="{LOGO}"><div class="sig">Création · Innovation · Impact</div>
<div class="cta">Besoin d'un coup de main pour vos réseaux&nbsp;?</div>
<div class="ct">+224 629 30 88 85<br>www.fameengroup.com</div><div class="bar"></div></div></body></html>"""
if __name__=='__main__':
    import os; os.makedirs('cards',exist_ok=True); info={}
    with sync_playwright() as p:
        b=p.chromium.launch(); pg=b.new_page(viewport={'width':1080,'height':1920})
        for k,t in SUBS:
            pg.set_content(subhtml(t)); pg.wait_for_timeout(150)
            h=pg.evaluate("document.querySelector('.pill').getBoundingClientRect().height")
            info[k]=round(h); pg.locator('#v').screenshot(path=f'cards/sub_{k}.png',omit_background=True)
        for name,html in (('intro',INTRO),('outro',OUTRO)):
            pg.set_content(html); pg.wait_for_timeout(300)
            pg.locator('#v').screenshot(path=f'cards/{name}.png',omit_background=(name=='intro'))
        print('fonts ok:',pg.evaluate("document.fonts.check('900 20px Poppins')"))
        b.close()
    print(json.dumps(info))
