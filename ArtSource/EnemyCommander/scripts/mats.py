# mats.py : the materials for pictures. Skin + painted-on hair (strands drawn by the shader from the hair coordinates Q), hair cards, eyes
import bpy; D=bpy.data
def attrn(nt,n,o='Fac'): a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name=n; return a.outputs[o]
def math_(nt,op,a,b=None,c=None,clamp=False):
    m=nt.nodes.new('ShaderNodeMath'); m.operation=op; m.use_clamp=clamp
    for i,x in enumerate((a,b,c)):
        if x is None: continue
        if hasattr(x,'default_value') or hasattr(x,'links'): nt.links.new(x,m.inputs[i])
        else: m.inputs[i].default_value=x
    return m.outputs[0]
def skinhair(name='M_SkinHair',sss=.16):
    m=D.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; nd=nt.nodes.new; L=nt.links.new; q=attrn(nt,'Q','Vector')
    def ns(scale,vec,det=2.,rough=.6):
        mp=nd('ShaderNodeVectorMath'); mp.operation='MULTIPLY'; L(q,mp.inputs[0]); mp.inputs[1].default_value=vec; n=nd('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=rough; L(mp.outputs[0],n.inputs['Vector']); return n.outputs[0]
    s1=ns(9.,(1,1,.035),4,.75); s2=ns(2.2,(1,1,.05),2,.6); s3=ns(26.,(1,1,.02),2,.7); jag=ns(5.5,(1,1,.10),3,.75)
    # the hairline: strands of uneven length. Hm = .5 at the edge, 1/12 per degree
    e=math_(nt,'MULTIPLY_ADD',math_(nt,'SUBTRACT',jag,.5),1.1,attrn(nt,'Hm')); fine=math_(nt,'MULTIPLY_ADD',math_(nt,'SUBTRACT',s1,.5),.70,e); mask=nd('ShaderNodeMapRange'); mask.inputs[1].default_value=.42; mask.inputs[2].default_value=.72; L(fine,mask.inputs[0]); mk=mask.outputs[0]
    h=math_(nt,'MULTIPLY_ADD',s3,.45,math_(nt,'MULTIPLY',s1,.75)); cr=nd('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=.36; cr.color_ramp.elements[0].color=(.0035,.0026,.0032,1); cr.color_ramp.elements[1].position=.80; cr.color_ramp.elements[1].color=(.040,.029,.031,1); L(h,cr.inputs[0])
    mx=nd('ShaderNodeMix'); mx.data_type='RGBA'; L(mk,mx.inputs[0]); L(attrn(nt,'Col','Color'),mx.inputs[6]); L(cr.outputs[0],mx.inputs[7]); L(mx.outputs[2],b.inputs['Base Color'])
    ro=nd('ShaderNodeMix'); L(mk,ro.inputs[0]); L(attrn(nt,'Rough'),ro.inputs[2]); ro.inputs[3].default_value=.44; L(ro.outputs[0],b.inputs['Roughness'])
    inv=math_(nt,'SUBTRACT',1.,mk,clamp=True); L(math_(nt,'MULTIPLY',math_(nt,'MULTIPLY',attrn(nt,'Pore'),sss),inv),b.inputs['Subsurface Weight']); b.inputs['Subsurface Radius'].default_value=(1,.35,.2); b.inputs['Subsurface Scale'].default_value=.3
    sp=nd('ShaderNodeMix'); L(mk,sp.inputs[0]); sp.inputs[2].default_value=.42; sp.inputs[3].default_value=.38; L(sp.outputs[0],b.inputs['Specular IOR Level'])
    bu=nd('ShaderNodeBump'); bu.inputs['Distance'].default_value=.09; L(math_(nt,'MULTIPLY',mk,.85),bu.inputs['Strength']); L(math_(nt,'MULTIPLY_ADD',s2,1.2,h),bu.inputs['Height'])
    tc=nd('ShaderNodeTexCoord'); po=nd('ShaderNodeTexVoronoi'); po.inputs['Scale'].default_value=11.; L(tc.outputs['Object'],po.inputs['Vector']); bp=nd('ShaderNodeBump'); bp.inputs['Distance'].default_value=.010; L(math_(nt,'MULTIPLY',math_(nt,'MULTIPLY',attrn(nt,'Pore'),.45),inv),bp.inputs['Strength']); L(po.outputs[0],bp.inputs['Height']); L(bu.outputs[0],bp.inputs['Normal']); L(bp.outputs[0],b.inputs['Normal']); return m
def plain(name='M_Eye',spec=.5):
    m=D.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; nt.links.new(attrn(nt,'Col','Color'),b.inputs['Base Color']); nt.links.new(attrn(nt,'Rough'),b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value=spec; return m
def cards(tex,name='M_Cards'):
    m=D.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; t=nt.nodes.new('ShaderNodeTexImage'); t.image=D.images.load(tex,check_existing=True); nt.links.new(t.outputs[0],b.inputs['Base Color']); nt.links.new(t.outputs[1],b.inputs['Alpha']); b.inputs['Roughness'].default_value=.46; b.inputs['Specular IOR Level'].default_value=.35; return m
