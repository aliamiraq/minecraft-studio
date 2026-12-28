import numpy as np, wave
SR=44100; T=40.0
a=np.zeros(int(SR*T))
rng=np.random.default_rng(1)
def add(sig,t,g=1.0):
    i=int(t*SR); j=min(len(a),i+len(sig)); a[i:j]+=g*sig[:j-i]
def env(n,att=0.005,rel=None):
    e=np.ones(n); k=int(att*SR); e[:k]=np.linspace(0,1,k)
    e*=np.exp(-np.linspace(0,6 if rel is None else rel,n)); return e
def tone(f,d,g=1.0):
    t=np.arange(int(d*SR))/SR; return g*np.sin(2*np.pi*f*t)
def pad(freqs,d,g):
    t=np.arange(int(d*SR))/SR; s=sum(np.sin(2*np.pi*f*t)+0.3*np.sin(4*np.pi*f*t) for f in freqs)
    e=np.minimum(1,np.minimum(t/0.5,(d-t)/0.6)); return g*s*e/len(freqs)
def impact(g=1.0):
    d=0.5; n=int(d*SR); t=np.arange(n)/SR
    f=110*np.exp(-t*8)+40; s=np.sin(2*np.pi*np.cumsum(f)/SR)*env(n,0.002,7)
    s+=0.6*rng.standard_normal(n)*env(n,0.001,25); return g*s
def whoosh(d=0.35,g=0.5):
    n=int(d*SR); x=rng.standard_normal(n); y=np.convolve(x,np.ones(30)/30,'same')
    e=np.sin(np.linspace(0,np.pi,n))**2; return g*y*e*3
def thunder(g=1.0):
    n=int(2.5*SR); x=rng.standard_normal(n); y=np.cumsum(x); y-=np.convolve(y,np.ones(2000)/2000,'same')
    y/=np.abs(y).max(); return g*y*env(n,0.01,4)
def heart(g=0.9):
    s=np.zeros(int(0.7*SR)); b=tone(55,0.12)*env(int(0.12*SR),0.003,5)
    s[:len(b)]+=b; s[int(0.22*SR):int(0.22*SR)+len(b)]+=0.7*b; return g*s
# act 1 warm music
add(pad([261.6,329.6,392.0],4.6,0.35),0)
add(pad([220,261.6,329.6],4.2,0.0),0)
add(whoosh(0.3,0.4),2.0)
# tension
add(pad([110,116.5],5.0,0.25),4.4)
add(whoosh(0.5,0.6),6.4); add(impact(0.6),8.4)
for k in range(2): add(heart(),9.7+k*0.7)
add(pad([98,103.8],2.6,0.3),11.0)
add(thunder(1.0),13.6)
# power-up hits
for t in (15.0,15.53,16.06): add(impact(0.9),t)
add(thunder(0.7),16.6)
add(pad([146.8,174.6,220],7.0,0.35),16.6)
add(whoosh(0.6,0.5),18.0); add(whoosh(0.5,0.6),21.4)
for t in (23.0,23.6,24.3,25.0): add(impact(0.8),t)
add(whoosh(0.3,0.5),25.2); add(impact(0.7),25.6)
add(impact(1.2),26.5); add(thunder(0.6),26.5)
add(impact(1.1),28.5)
add(pad([261.6,329.6,392.0,523.2],6.5,0.4),30.0)
add(pad([196,246.9,293.7],2.5,0.35),34.0)
# raid horn
t=np.arange(int(1.8*SR))/SR; horn=0.5*(np.sign(np.sin(2*np.pi*92*t))*0.4+np.sin(2*np.pi*92*t))*np.minimum(1,t/0.3)*np.minimum(1,(1.8-t)/0.4)
add(horn,36.8,0.6); add(impact(1.0),38.5)
a/=np.abs(a).max()*1.05
w=wave.open('/workspace/work/minecraft-studio/temp_audio.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((a*32767).astype(np.int16).tobytes()); w.close(); print('ok')
