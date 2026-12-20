#!/usr/bin/env python3
"""Reel 127 « Plus pauvre qu'un Italien » : LCI 19/12 (Nezzar) -> Lisnard Lyon -> chiffres -> Lisnard CSG -> fin."""
import json, subprocess, os
D = '/tmp/r'
LCIV, LCIA = '/tmp/k/knafo-lci-video.mp4', '/tmp/k/knafo-lci-audio.mp4'
LIS = '/tmp/k/smic-lisnard.mp4'      # meeting Lyon officiel, 4518 s -> +60 s
MUS = '/home/user/publication/musique/sounds-good-mixkit-1077.mp3'
A0, A1 = 0.0, 4.21
B0, B1 = 23.10, 25.93
D0, D1 = 45.95, 48.66
TA, TB, TD = A1-A0, B1-B0, D1-D0
TC, TE = 3.9, 1.4
TOT = TA+TB+TC+TD+TE
CSS = """@import url('fonts/local.css');
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1080px;height:1920px;overflow:hidden;background:transparent}
.title{position:absolute;top:0;left:0;width:1080px;height:330px;padding-top:62px;text-align:center;background:#0E0F14}
.title div{font-family:Anton;font-size:118px;line-height:1.02;color:#fff;text-transform:uppercase}
.title .g{color:#D9B45A}
.foot{position:absolute;bottom:34px;width:100%;text-align:center;font-family:Inter;font-weight:600;font-size:22px;letter-spacing:.12em;color:rgba(246,241,228,.55)}
.src{position:absolute;top:1880px;width:100%;text-align:center;font-family:Inter;font-size:22px;color:rgba(246,241,228,.5)}
.sub{position:absolute;top:1560px;left:40px;width:1000px;text-align:center;font-family:Anton;font-size:110px;line-height:1.05;color:#fff;text-transform:uppercase;
 text-shadow:0 0 18px rgba(0,0,0,.9),0 6px 0 #000,0 -3px 0 #000,4px 0 0 #000,-4px 0 0 #000}
.sub b{color:#D9B45A;font-weight:400}
.who{position:absolute;top:1400px;width:100%;text-align:center;font-family:Inter;font-weight:800;font-size:34px;letter-spacing:.2em;color:#D9B45A;text-shadow:0 2px 8px #000}
"""
TITLE = '<div class="title"><div>Plus pauvre</div><div class="g">qu\'un Italien</div></div>'
FOOT = '<div class="foot">@LAFEUILLEDOR.2027 · SOUTIEN NON OFFICIEL</div>'
pages = {}
pages['ovA'] = TITLE + '<div class="who" style="top:1520px;font-size:26px;color:rgba(246,241,228,.7)">EXTRAIT LCI · 19 DÉC. 2026</div>' + FOOT
pages['ovB'] = TITLE + '<div class="who">DAVID LISNARD · MEETING DE LYON</div>' + FOOT
pages['ovD'] = pages['ovB']
# sous-titres (temps source)
subsA = [(0.00,0.92,'Ces chiffres-là'),(0.92,1.40,'indiquent qu\'un'),(1.40,2.16,'<b>salarié français</b>'),(2.16,2.38,'est aujourd\'hui'),
         (2.38,3.10,'<b>plus pauvre</b>'),(3.10,4.21,'qu\'un <b>salarié italien.</b>')]
subsB = [(23.10,24.16,'Qu\'est-ce qu\'on a fait'),(24.16,24.70,'en France, nous ?'),(24.70,25.93,'On a <b>surtaxé</b> le travail.')]
subsD = [(45.95,46.88,'Nous <b>augmenterons</b>'),(46.88,47.72,'le <b>salaire net</b>'),(47.72,48.66,'de chaque actif.')]
for nm, ss in (('A',subsA),('B',subsB),('D',subsD)):
    for i,(_,_,t) in enumerate(ss): pages[f's{nm}{i}'] = f'<div class="sub">{t}</div>'
CMPCSS = """<style>body{background:radial-gradient(ellipse at 50% 45%,#1B1E2B 0%,#0E0F14 70%) !important}
.k{position:absolute;left:70px;width:940px;font-family:Inter;font-weight:800;font-size:34px;letter-spacing:.08em;color:#D9B45A;text-transform:uppercase}
.v{position:absolute;left:70px;width:940px;font-family:Anton;font-size:120px;line-height:1.15;color:#fff;white-space:nowrap}
.v small{font-size:64px;color:#F6F1E4}
.n{position:absolute;left:70px;width:940px;font-family:Inter;font-size:34px;color:rgba(246,241,228,.75)}
.stamp{position:absolute;top:1430px;width:100%;text-align:center;white-space:nowrap;font-family:Caveat;font-weight:700;font-size:130px;color:#E04848;transform:rotate(-5deg)}
.sources{position:absolute;bottom:80px;width:100%;text-align:center;font-family:Inter;font-size:22px;color:rgba(246,241,228,.45)}</style>"""
r1 = '<div class="k" style="top:520px">Salaire médian, à coût de la vie égal</div><div class="v" style="top:580px">Italie <span style="color:#E04848">+6,5 %</span></div><div class="n" style="top:740px">33 147 € contre 31 128 € en France (2022)</div>'
r2 = '<div class="k" style="top:930px">Salariés payés au SMIC</div><div class="v" style="top:990px">8 % → <span style="color:#E04848">14,6 %</span></div><div class="n" style="top:1150px">de 1994 à 2024</div>'
SRCS = '<div class="sources">Eurostat 2022 (Axa, Les Échos, graphique LCI) · Dares, salariés au SMIC</div>'
pages['c1'] = CMPCSS + TITLE + r1 + SRCS + FOOT
pages['c2'] = CMPCSS + TITLE + r1 + r2 + SRCS + FOOT
pages['c3'] = CMPCSS + TITLE + r1 + r2 + '<div class="stamp">Le travail ne paie plus.</div>' + SRCS + FOOT
pages['ovD2'] = """<style>.box{position:absolute;top:1180px;left:90px;width:900px;padding:22px 0;text-align:center;background:rgba(14,15,20,.88);border:4px solid #D9B45A;border-radius:18px;font-family:Anton;font-size:70px;color:#fff;text-transform:uppercase}
.box span{color:#3FBF6A}.cta{position:absolute;top:1790px;width:100%;text-align:center;font-family:Caveat;font-weight:700;font-size:56px;color:#F6F1E4;text-shadow:0 2px 8px #000}</style>
<div class="box"><span>✔</span> CSG des actifs : −3 points</div><div class="cta">Envoie-le à un pote payé au SMIC</div>"""

os.makedirs(f'{D}/png', exist_ok=True)
hp = {}
for k, body in pages.items():
    p = f'{D}/{k}.html'; open(p,'w').write(f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><body>{body}</body>'); hp[k] = p
json.dump(hp, open(f'{D}/pages.json','w'))
subprocess.run(['node', f'{D}/shoot.js', f'{D}/pages.json', f'{D}/png'], check=True, cwd='/tmp/rs')

# LCI : zone vidéo 1080x608 à y=642 dans le reel source -> agrandie
VA = 'crop=1080:608:0:642,scale=1920:1080,crop=1080:1080:400:0,scale=1180:1180,crop=1080:1180:50:0,pad=1080:1920:0:330:color=0x0E0F14,setsar=1,fps=30'
VL = 'crop=960:1080:465:0,scale=1050:1181,crop=1050:1181:0:0,pad=1080:1920:15:330:color=0x0E0F14,setsar=1,fps=30'
inputs = ['-ss',f'{A0}','-t',f'{TA}','-i',LCIV, '-ss',f'{A0}','-t',f'{TA}','-i',LCIA,
          '-ss',f'{B0}','-t',f'{TB}','-i',LIS, '-ss',f'{D0}','-t',f'{TD}','-i',LIS,
          '-loop','1','-t',f'{TE}','-i',f'{D}/endcard.png', '-t',f'{TOT}','-i',MUS]
pngs = list(pages.keys()); base = 6
for p in pngs: inputs += ['-loop','1','-t',f'{TOT}','-i',f'{D}/png/{p}.png']
ix = {p: base+i for i,p in enumerate(pngs)}
f = []
def seg(vin, V, ov, subs, t0, dur, lab, extra=()):
    f.append(f'[{vin}:v]{V}[{lab}0]' if isinstance(vin,int) else f'[{vin}]{V}[{lab}0]')
    f.append(f'[{lab}0][{ix[ov]}:v]overlay=0:0:shortest=1[{lab}1]'); last=f'{lab}1'
    for e in extra:
        f.append(f'[{last}][{ix[e]}:v]overlay=0:0:shortest=1[{lab}x{e}]'); last=f'{lab}x{e}'
    for i,(s,e,_) in enumerate(subs):
        k=f's{lab}{i}'
        f.append(f"[{last}][{ix[k]}:v]overlay=0:0:shortest=1:enable='between(t,{s-t0:.2f},{min(e,t0+dur)-t0-0.001:.3f})'[{k}o]"); last=f'{k}o'
    f.append(f'[{last}]trim=0:{dur:.3f},setpts=PTS-STARTPTS,format=yuv420p[{lab}]')
seg(0, VA, 'ovA', subsA, A0, TA, 'A')
CUT=24.70-B0
VW = 'crop=720:810:600:0,scale=1180:1328,crop=1080:1181:50:0,pad=1080:1920:0:330:color=0x0E0F14,setsar=1,fps=30'
f.append(f'[2:v]split[bw][bc]')
f.append(f'[bw]trim=0:{CUT:.3f},setpts=PTS-STARTPTS,{VW}[bw2]')
f.append(f'[bc]trim={CUT:.3f}:{TB:.3f},setpts=PTS-STARTPTS,{VL}[bc2]')
f.append('[bw2][bc2]concat=n=2:v=1:a=0[bjoin]')
seg('bjoin', 'null', 'ovB', subsB, B0, TB, 'B')
seg(3, VL, 'ovD', subsD, D0, TD, 'D', extra=('ovD2',))
st=[0,1.2,2.4,TC]
for n in range(3):
    f.append(f'[{ix["c"+str(n+1)]}:v]trim=0:{st[n+1]-st[n]:.2f},setpts=PTS-STARTPTS,fps=30,setsar=1,format=yuv420p[c{n}]')
f.append('[c0][c1][c2]concat=n=3:v=1:a=0[C]')
f.append(f'[4:v]fps=30,setsar=1,format=yuv420p,trim=0:{TE},setpts=PTS-STARTPTS[E]')
f.append('[A][B][C][D][E]concat=n=5:v=1:a=0,format=yuv420p[vout]')
fd = 0.06
def va(i, dur, lab):
    f.append(f'[{i}:a]atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d={fd},afade=t=out:st={dur-fd:.3f}:d={fd}[{lab}]')
va(1,TA,'a1'); va(2,TB,'a2'); va(3,TD,'a4')
f.append(f'anullsrc=r=48000:cl=stereo,atrim=0:{TC:.3f}[a3]')
f.append(f'anullsrc=r=48000:cl=stereo,atrim=0:{TE:.3f}[a5]')
f.append('[a1][a2][a3][a4][a5]concat=n=5:v=0:a=1[voice]')
c0, c1 = TA+TB, TA+TB+TC; e0 = c1+TD
vol = f"volume='if(between(t,{c0:.2f},{c1:.2f})+gte(t,{e0:.2f}),0.9,0.12)':eval=frame"
f.append(f'[5:a]atrim=0:{TOT:.2f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,{vol},afade=t=out:st={TOT-0.6:.2f}:d=0.6[mus]')
f.append('[voice][mus]amix=inputs=2:normalize=0,alimiter=limit=0.95[aout]')
out = f'{D}/reel.mp4'
subprocess.run(['ffmpeg','-v','error','-y']+inputs+['-filter_complex',';'.join(f),'-map','[vout]','-map','[aout]','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-t',f'{TOT:.2f}',out], check=True)
print(out, round(TOT,2))
