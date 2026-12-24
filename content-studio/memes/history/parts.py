import cv2,numpy as np
a=cv2.imread('soldier.png'); H=W=1022
bg=np.array([215.5,216.6,204.0]); d=np.abs(a.astype(float)-bg).max(2)
m=(d>20).astype(np.uint8)
n,l,st,_=cv2.connectedComponentsWithStats(1-m,connectivity=4); out=np.zeros((H,W),np.uint8)
for i in range(1,n):
    q=l==i
    if st[i][4]>250 and np.abs(a[q].mean(0)-bg).max()<8: out[q]=1
fg=1-out
def poly(p): z=np.zeros((H,W),np.uint8); cv2.fillPoly(z,[np.array(p,np.int32)],1); return z
def soft(z): return cv2.GaussianBlur(cv2.erode(z.astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32),(3,3),0)
def layer(img,mask): al=soft(mask); return np.dstack([img.astype(np.float32),al])
Y,X=np.mgrid[0:H,0:W]
n,l,st,_=cv2.connectedComponentsWithStats(fg); big=lambda x,y:(l==l[y,x])
goose=big(800,860)&~((X>850)&(Y>938)&(Y<960)); man=big(400,560)
man&=~((X>628)&(Y>925)); man&=~((X<284)&(Y>925)&~((X>130)&(X<205)))
spear_p=poly([(50,35),(108,40),(146,425),(162,522),(196,745),(218,830),(202,985),(178,985),(125,850),(128,745),(98,522),(78,415)])
edge=lambda y: 128+(y-398)*(184-128)/(735-398)
hand=(X>70)&(X<192)&(Y>404)&(Y<527)
spear=man&(spear_p>0)&~hand; manb=man&~((spear_p>0)&~hand)
wrist=man&(Y>=520)&(Y<640)&(X>edge(Y)+3)&(X<260); spear&=~wrist; manb|=wrist
# shaft crumbs above the fist belong to the spear
manb&=~((Y<414)&(X<142)&(X>85)); manb&=~((Y>516)&(Y<740)&(X<150)&(Y>526)&(spear_p>0))
im=a.copy()
def row(y): xs=np.where(spear[y])[0]; return xs.min(),xs.max()
y0,y1=398,640; (l0,r0),(l1,r1)=row(y0),row(y1); sm=spear.copy()
for y in range(y0,y1+1):
    t=(y-y0)/(y1-y0); L,R=int(l0+(l1-l0)*t),int(r0+(r1-r0)*t); im[y,L:R+1]=(66,85,125); im[y,L:L+11]=(6,6,6); im[y,R-10:R+1]=(6,6,6); sm[y,:]=0; sm[y,L:R+1]=1
SPEAR=layer(im,sm)
head_p=poly([(140,70),(500,70),(500,372),(478,378),(424,386),(424,415),(434,436),(452,449),(470,452),(470,470),(462,486),(444,506),(414,520),(378,518),(348,504),(326,478),(300,436),(286,428),(270,442),(204,442),(192,412),(170,392),(150,330)])
head=manb&(head_p>0)
b=a.copy(); hole=(head_p>0)&(Y>425)&(X>285)&(X<480)
src=a[522:580,296:440]; 
for y in range(425,525):
    for x in range(285,480):
        if hole[y,x]: b[y,x]=src[(y-425)%58,(x-285)%144]
neck=poly([(318,372),(418,372),(420,425),(424,462),(396,482),(350,480),(324,460)]); o=cv2.dilate(neck,np.ones((15,15),np.uint8)); nk=(o>0)&(Y>372)&(X>276)&(X<462); b[nk]=(6,6,6); b[neck>0]=(163,189,235)
body=(manb&(head_p==0))|(hole&(Y>450)&(X>296)&(X<466))|nk
arm=(X>474)&(Y<530)&(Y>290)&(X<700)
hp=poly([(520,325),(640,290),(700,320),(700,410),(640,432),(596,440),(566,418),(548,398),(522,360)]); HAND=layer(a,manb&(hp>0)); body&=~arm; body&=~((X>440)&(Y<464)); body&=~((X>456)&(Y<520)&(X+Y*.25>570)); MAIL=np.tile(src,(20,9,1))[:H,:W]
BODY=layer(b,body)
tun=poly([(0,0),(1021,0),(1021,700),(547,708),(541,718),(525,731),(462,749),(415,762),(350,774),(300,780),(0,780)])>0
b2=b.copy(); sk=(b[...,2]>190)&(b[...,1]>150)&(Y>708)&(X>340); b2[cv2.dilate((sk).astype(np.uint8),np.ones((5,5),np.uint8))>0]=(8,8,8); t0=(body&tun).copy(); fz=(X<205)&(Y>395)&(Y<535); br=fz&(b[...,2]>70)&(b[...,2]<175)&(b[...,2].astype(int)-b[...,0]>25)&(b[...,1]<125); br=cv2.dilate(br.astype(np.uint8),np.ones((3,3),np.uint8))>0
fl=cv2.morphologyEx((fz&(b[...,2]>185)&(b[...,1]>140)).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)); ok=cv2.dilate(fl,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25)))>0
wh=fz&(Y<528); t0[wh&~ok]=0; b2[wh&br]=(8,8,8); TORSO=layer(b2,t0)
sh=poly([(294,872),(316,856),(330,862),(388,880),(389,890),(430,872),(462,880),(478,900),(484,935),(478,966),(420,976),(290,972),(275,962),(275,915),(298,890)])>0
SHOE=layer(a,man&sh)
h=a.copy(); e1=(((X-354)/27.)**2+((Y-261)/31.)**2)<1; g=a.min(2)
white=(fg>0)&(g>225)&(Y>215)&(Y<300)&(X>320)&(X<430); p2=((X-402)**2+(Y-254)**2)<15**2
e2=(white&(X>387)&(X<424)&(Y<262))|(((X-402)**2+(Y-251)**2<13**2)&(Y<259))
h[((X-371)**2+(Y-264)**2<17**2)&e1]=(255,255,255); h[e2]=(255,255,255)
HEAD=layer(h,head); GOOSE=layer(a,goose); np.savez('parts.npz',T=TORSO,SHOE=SHOE,MAIL=MAIL,A=HAND,S=SPEAR,B=BODY,H=HEAD,G=GOOSE,e1=e1,e2=e2)
c=np.full((H,W*2,3),(200,180,120),np.float32)
def put(c,L,dx): al=L[...,3:]; r=c[:,dx:dx+W]; r[:]=r*(1-al)+L[...,:3]*al
put(c,SPEAR,0);put(c,BODY,150);put(c,HAND,0);put(c,HEAD,520);put(c,GOOSE,1000); cv2.imwrite('parts.png',c)
