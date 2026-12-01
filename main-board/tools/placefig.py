"""Clean placement figure (top and bottom, both drawn as seen from the top) from place.json. Usage: placefig.py fp.json place.json out.svg"""
import sys,json,math,re
fp=json.load(open(sys.argv[1])); P=json.load(open(sys.argv[2])); W,H=P['W'],P['H']; S=14
def xf(x,y,rot,side):
    if side=='B': y=-y
    t=math.radians(rot); c,s=round(math.cos(t)),round(math.sin(t)); return (x*c+y*s,-x*s+y*c)
NAMES={'A2':'Iridium 9603 (parts underneath)','J9':'Controller port','J8':'Battery','J10':'Battery switch','J17':'Top string','J3':'Maxbotix','J1':'Pyranometer ADC','J15':'Air temp','J4':'Blue LED','J6':'USB-C','J5':'SWD','U4':'MCU','U7':'3.3 V reg','U8':'5 V reg','U9':'12 V LDO','U17':'u-blox GNSS','J12':'SMA','BT1':'Coin cell','SW1':'Reset','SW2':'ROM search','U3':'MAX3491','U13':'Flash','LED1':'NeoPixel','U1':'BME280','J14':'U.FL','U6':'Power mon','R5':'Shunt','U10':'Watchdog','U15':'SP3485','U14':'ADC','U2':'Lvl shift'}
def col(r):
    if r[0]=='J': return '#f4c7a1'
    if r[0]=='H': return '#dddddd'
    if r[0]=='U' or r in('A2','IC1','BT1'): return '#bcd4f6'
    if r.startswith('SW') or r.startswith('LED'): return '#d8f0c0'
    return '#eeeeee'
out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{(W+6)*S}" height="{(2*H+16)*S}" font-family="Helvetica,Arial" >','<rect width="100%" height="100%" fill="white"/>']
for k,(side,title) in enumerate((('F','TOP'),('B','BOTTOM (viewed through the board from the top)'))):
    oy=4+k*(H+8); ox=3
    out.append(f'<text x="{ox*S}" y="{(oy-1)*S}" font-size="{1.6*S}" font-weight="bold">{title}  {W/25.4:.2f} x {H/25.4:.2f} in ({W:g} x {H:g} mm)</text>')
    out.append(f'<rect x="{ox*S}" y="{oy*S}" width="{W*S}" height="{H*S}" fill="#fbfbf3" stroke="black" stroke-width="2"/>')
    items=sorted(P['parts'].items(),key=lambda kv:-(fp[kv[0]]['box'][2]-fp[kv[0]]['box'][0])*(fp[kv[0]]['box'][3]-fp[kv[0]]['box'][1]))
    for r,p in items:
        v=fp[r]; show=p['side']==side or v['th']
        if not show: continue
        b=v['box']; pts=[xf(x,y,p['rot'],p['side']) for x in (b[0],b[2]) for y in (b[1],b[3])]
        x0=p['x']+min(q[0] for q in pts); y0=p['y']+min(q[1] for q in pts); w=max(q[0] for q in pts)-min(q[0] for q in pts); h=max(q[1] for q in pts)-min(q[1] for q in pts)
        ghost=p['side']!=side
        fill='none' if ghost else col(r); dash=' stroke-dasharray="4 3"' if ghost or r=='A2' else ''
        if r=='A2': fill='none'
        out.append(f'<rect x="{(ox+x0)*S:.1f}" y="{(oy+y0)*S:.1f}" width="{w*S:.1f}" height="{h*S:.1f}" fill="{fill}" stroke="{"#b00" if r=="A2" else "#555"}" stroke-width="{2 if r=="A2" else 1}"{dash}/>')
        if ghost: continue
        big=w*h>30
        label=NAMES.get(r,'') if big or r in NAMES else ''
        fs=min(1.1,max(0.55,min(w,h)/2.2))*S
        if w>=1.4 and h>=1.0 or label:
            tx=(ox+x0+w/2)*S; ty=(oy+y0+h/2)*S
            if r=='A2': ty=(oy+y0+h-1.0)*S
            if label and w*h>40: out.append(f'<text x="{tx:.1f}" y="{ty-0.2*S:.1f}" font-size="{0.95*S:.1f}" text-anchor="middle">{r}</text><text x="{tx:.1f}" y="{ty+0.9*S:.1f}" font-size="{0.8*S:.1f}" text-anchor="middle" fill="#333">{label}</text>')
            else:
                rot=' transform="rotate(-90 %.1f %.1f)"'%(tx,ty) if h>w*1.3 else ''
                out.append(f'<text x="{tx:.1f}" y="{ty+fs*0.35:.1f}" font-size="{fs:.1f}" text-anchor="middle"{rot}>{r}</text>')
out.append('</svg>'); open(sys.argv[3],'w').write('\n'.join(out))
