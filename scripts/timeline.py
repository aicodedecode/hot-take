"""One clock (seconds) for the 3D, the video and the web page."""
import math
from paths import CFG
seg=lambda t,a,b:min(1,max(0,(t-a)/(b-a)));mix=lambda a,b,k:a+(b-a)*k
ss=lambda t,a,b:(lambda x:x*x*(3-2*x))(seg(t,a,b));io=lambda t,a,b:(lambda x:4*x**3 if x<.5 else 1-(2-2*x)**3/2)(seg(t,a,b));ease=lambda x:1-(1-min(1,max(0,x)))**3
D=12.95
HK,MK,PK,SK=60,30,20,60                                   # rendered pictures per second in each scene
T_MELT0,T_MELT1=1.45,4.15;T_POUR=4.05;T_STOP=5.45;T_SET=5.75;T_MESS=7.95;T_FINAL=10.4
hero_p=lambda t:mix(.34,1,io(t,-.25,1.2))
pour_p=lambda t:seg(t,T_POUR+.18,T_STOP+.16)
mess_p=lambda t:mix(.0,1,seg(t,T_MESS,T_MESS+1.6)**.9)
NH=int(1.2*HK)+1;NM=int((T_MELT1-T_MELT0)*MK)+2;NP=int((T_STOP+.3-T_POUR)*PK)+1;NS=int(1.60*SK)+1;NX=int(1.6*HK)+1
CROP=(780,1370)
HERO_PATH=[(-7.75,-1.05),(-4.5,-.86),(-.8,-1.0),(2.9,-.62)]
MESS=[([(-10.8,1.2),(-6.6,3.9),(-3.0,6.6)],3.9,11),([(1.9,6.4),(-3.2,2.9),(-10.8,-1.5)],4.0,12),([(-10.6,-5.0),(-1.2,-.5),(8.6,6.4)],4.0,13),([(10.6,3.6),(3.4,-1.6),(-3.4,-6.6)],3.9,14),([(-1.2,-6.6),(4.6,-4.2),(11,-1.0)],3.5,15),([(1.0,6.6),(2.2,3.4),(4.0,-.2)],3.1,16)]
SHADES=[h for _,h in CFG['shades']['list']]
