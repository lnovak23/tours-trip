"""Held keys that ring: two slightly detuned strings per note (the level swells and fades), a long decay and room echo.
Usage: python3 make_held_wav.py out.wav "60 62+64*0.3" hold_s gap_s beat_hz [decay=1.5]
Decay 6 is close to the real Casio SA-80: the level falls below 40% of the attack within about 170 ms.
A token 62+64*0.3 is two keys pressed together, the second one quieter (a finger resting on the next key)."""
import sys,wave,numpy as np
SR=48000;rng=np.random.default_rng(1)
def note(m,hold,beat=1.2,decay=1.5,depth=1.0):
    f=440*2**((m-69)/12);t=np.arange(int(SR*hold))/SR
    env=np.exp(-t*decay)*np.minimum(1,t/0.004)
    y=0
    for h,a in [(1,1),(2,.7),(3,.45),(4,.3),(5,.2),(6,.12),(7,.08)]:
        for d,g in [(-beat*h/2,1),(beat*h/2,depth)]:  # two detuned strings -> beating
            y=y+a*g*np.sin(2*np.pi*(f*h+d)*t+rng.uniform(0,6))*np.exp(-t*decay*(.6+.25*h))
    y=y*np.minimum(1,t/0.004)
    rel=int(SR*.15)
    y[-rel:]*=np.linspace(1,0,rel)
    return y
def room(y):
    ir=np.zeros(int(SR*.4));ir[0]=1
    for d,g in [(.011,.5),(.017,.4),(.029,.3),(.043,.25),(.061,.2),(.09,.12),(.13,.08)]:ir[int(d*SR)]=g
    ir+=rng.normal(0,1,len(ir))*np.exp(-np.arange(len(ir))/SR*14)*.03
    n=len(y)+len(ir);F=1<<(n-1).bit_length()
    return np.fft.irfft(np.fft.rfft(y,F)*np.fft.rfft(ir,F),F)[:len(y)]
seq=sys.argv[2].split();hold=float(sys.argv[3]);gap=float(sys.argv[4]);beat=float(sys.argv[5]);dec=float(sys.argv[6]) if len(sys.argv)>6 else 1.5
parts=[np.zeros(SR)]
for tok in seq:
    y0=0
    for j,x in enumerate(tok.split('+')):
        m,_,g=x.partition('*');y0=y0+note(int(m),hold,beat,dec)*(float(g) if g else 1)
    parts+=[y0,np.zeros(int(SR*gap))]
parts.append(np.zeros(SR*3))
y=room(np.concatenate(parts));y=y/np.abs(y).max()*.3+rng.normal(0,.001,len(y))
with wave.open(sys.argv[1],'wb') as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((y*32767).astype(np.int16).tobytes())
