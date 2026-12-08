"""Harsher synthetic recording: weak fundamental, room reverb, pink noise, mains hum, clicks, optional iOS-like AGC.
Usage: python3 make_hard_wav.py out.wav snr_db agc(0/1) sn|wrong|silence [seed]
  sn: Silent Night part 1, wrong: same with one wrong note (F), silence: noise only (must give no notes)"""
import sys, wave, numpy as np
SR=48000
out=sys.argv[1]; snr=float(sys.argv[2]); agc=int(sys.argv[3]); mode=sys.argv[4]; seed=int(sys.argv[5]) if len(sys.argv)>5 else 1
rng=np.random.default_rng(seed)
SN=[67,69,67,64,67,69,67,64,74,74,71,72,72,67]
SEQ={'sn':SN,'wrong':[67,69,65,67,64,67,69,67,64,74,74,71,72,72,67],'silence':[]}[mode]
def note(m,dur=0.62):
    f=440*2**((m-69)/12)*2**(rng.normal(0,8)/1200)   # slight detune
    t=np.arange(int(SR*dur))/SR
    env=np.minimum(1,t/0.004)*(0.6*np.exp(-t*6)+0.4*np.exp(-t*1.5))
    harm=[(1,.25),(2,1),(3,.8),(4,.45),(5,.35),(6,.2),(7,.12),(8,.08)]
    y=sum(a*np.sin(2*np.pi*f*h*np.sqrt(1+0.0004*h*h)*t+rng.uniform(0,6)) for h,a in harm)*env
    return np.concatenate([y,np.zeros(int(SR*rng.uniform(0.06,0.2)))])
parts=[np.zeros(SR*2)]+[note(m) for m in SEQ]+[np.zeros(SR*3)]
y=np.concatenate(parts)
# small room reverb
ir=np.exp(-np.arange(int(SR*0.25))/SR*25)*rng.normal(0,1,int(SR*0.25)); ir[0]=1; ir/=np.abs(ir).sum()/3
L=len(y)+len(ir); y=np.fft.irfft(np.fft.rfft(y,L)*np.fft.rfft(ir,L),L)[:len(y)]  # fast convolution
# noise: pink-ish + hum + occasional clicks
w=rng.normal(0,1,len(y)); b=np.fft.rfft(w); fr=np.fft.rfftfreq(len(y),1/SR); b/=np.sqrt(np.maximum(fr,20)); pink=np.fft.irfft(b,len(y)); pink/=pink.std()
t=np.arange(len(y))/SR; hum=0.15*np.sin(2*np.pi*100*t)+0.08*np.sin(2*np.pi*50*t)
noise=pink+hum
for c in rng.integers(0,len(y),8): noise[c:c+200]+=rng.normal(0,4,len(noise[c:c+200]))
sig_rms=np.sqrt(np.mean(y[y!=0]**2)) if mode!='silence' else 1
y=y/sig_rms*10**(snr/20)+noise
if agc:  # iOS-like AGC: slow gain following the envelope
    env=np.abs(y); g=np.empty_like(y); e=env[:4800].mean()
    for i in range(0,len(y),480):
        blk=env[i:i+480].mean(); a=0.5 if blk>e else 0.02; e=e+(blk-e)*a; g[i:i+480]=min(30,0.1/max(e,1e-9))
    y=y*g
y=y/np.abs(y).max()*0.3
with wave.open(out,'wb') as wv:
    wv.setnchannels(1);wv.setsampwidth(2);wv.setframerate(SR);wv.writeframes((y*32767).astype(np.int16).tobytes())
print('wrote',out,len(y)/SR,'s')
