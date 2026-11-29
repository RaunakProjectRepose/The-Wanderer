import os,sys
from PIL import Image, ImageDraw
root=sys.argv[1]; art=os.path.join(root,"Assets/_Project/Art")
groups=[("Blocks","Textures/Blocks",16,6),("Items","Icons/Items",32,3),("HUD","Icons/HUD",16,6),("UI","UI",None,1)]
W=1200; rows=[]
sheet=Image.new("RGBA",(W,1500),(30,28,32,255)); d=ImageDraw.Draw(sheet); y=10
for title,sub,sz,sc in groups:
    d.text((10,y),title,fill=(240,230,210,255)); y+=18; x=10; rowh=0
    for f in sorted(os.listdir(os.path.join(art,sub))):
        if not f.endswith(".png"): continue
        im=Image.open(os.path.join(art,sub,f)).convert("RGBA")
        if sz: im=im.resize((im.width*sc,im.height*sc),Image.NEAREST)
        elif im.width<48: im=im.resize((im.width*2,im.height*2),Image.NEAREST)
        if x+im.width>W-10: x=10; y+=rowh+20; rowh=0
        sheet.alpha_composite(im,(x,y)); d.text((x,y+im.height+2),f[:-4][:14],fill=(170,160,150,255))
        x+=max(im.width,90)+8; rowh=max(rowh,im.height)
    y+=rowh+36
sheet=sheet.crop((0,0,W,y)); sheet.save(sys.argv[2]); print(y)
