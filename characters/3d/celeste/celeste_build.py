import bpy, bmesh, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
col=bpy.context.collection

def mat(name,color,emit=0.55,metal=0.0,rough=0.6):
    m=bpy.data.materials.new(name); m.use_nodes=True
    nt=m.node_tree; n=nt.nodes; l=nt.links; n.clear()
    out=n.new('ShaderNodeOutputMaterial')
    b=n.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value=(*color,1)
    b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough
    e=n.new('ShaderNodeEmission'); e.inputs['Color'].default_value=(*color,1); e.inputs['Strength'].default_value=1
    mx=n.new('ShaderNodeMixShader'); mx.inputs[0].default_value=emit
    l.new(b.outputs[0],mx.inputs[1]); l.new(e.outputs[0],mx.inputs[2]); l.new(mx.outputs[0],out.inputs[0])
    m.diffuse_color=(*color,1)
    return m
def srgb(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(((x+0.055)/1.055)**2.4 if x>0.04045 else x/12.92 for x in c)
M={k:mat(k,srgb(v),**kw) for k,v,kw in [
 ('skin','f3d9cc',{'emit':0.6}),('cloth_black','1b1a1f',{'emit':0.35}),('vest','24222a',{'emit':0.35}),
 ('coat','17161b',{'emit':0.3}),('coat_lining','7a1020',{'emit':0.5}),('tie','8a1426',{'emit':0.5}),
 ('hair','141218',{'emit':0.3,'rough':0.35}),('gold','c9a050',{'emit':0.3,'metal':0.9,'rough':0.3}),
 ('eye_red','c0182c',{'emit':0.9}),('eye_white','f6f2ee',{'emit':0.9}),('pupil','2a0508',{'emit':0.6}),
 ('lash','0d0b0e',{'emit':0.2}),('glove','121115',{'emit':0.3,'rough':0.4}),('boot','0f0e12',{'emit':0.3,'rough':0.25}),
 ('lip','d88d8d',{'emit':0.6}),('outline','050407',{'emit':1.0})]}
M['outline'].use_backface_culling=True
_m=M['outline']; _n=_m.node_tree.nodes; _l=_m.node_tree.links
_out=[x for x in _n if x.type=='OUTPUT_MATERIAL'][0]; _mx=[x for x in _n if x.type=='MIX_SHADER'][0]
_g=_n.new('ShaderNodeNewGeometry'); _t=_n.new('ShaderNodeBsdfTransparent'); _m2=_n.new('ShaderNodeMixShader')
_l.new(_g.outputs['Backfacing'],_m2.inputs[0]); _l.new(_mx.outputs[0],_m2.inputs[1]); _l.new(_t.outputs[0],_m2.inputs[2]); _l.new(_m2.outputs[0],_out.inputs[0])
_m.blend_method='CLIP'

def link(o):
    col.objects.link(o); return o
def mesh_obj(name,bm):
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return link(bpy.data.objects.new(name,me))
def add_mod_outline(o,th=0.004):
    if M['outline'].name not in [s.name for s in o.data.materials if s]:
        o.data.materials.append(M['outline'])
    s=o.modifiers.new('Outline','SOLIDIFY'); s.thickness=th; s.offset=1; s.use_flip_normals=True
    s.use_rim=False; s.material_offset=len(o.data.materials)-1
def smooth(o,lv=2):
    o.modifiers.new('Subsurf','SUBSURF').levels=lv; o.modifiers['Subsurf'].render_levels=lv
    for p in o.data.polygons: p.use_smooth=True

# ---------- body via skin modifier ----------
V=[]; E_=[]; R=[]
def v(p,r):
    V.append(p); R.append(r); return len(V)-1
pel=v((0,0,0.95),(0.15,0.10)); wst=v((0,0,1.08),(0.115,0.085)); chs=v((0,-0.01,1.27),(0.14,0.105))
nk=v((0,0,1.43),(0.045,0.045)); nk2=v((0,0,1.49),(0.042,0.042))
E_+= [(pel,wst),(wst,chs),(chs,nk),(nk,nk2)]
for s in (1,-1):
    hip=v((0.085*s,0,0.9),(0.085,0.085)); kn=v((0.095*s,0.005,0.5),(0.06,0.06)); an=v((0.1*s,0.01,0.1),(0.04,0.04))
    toe=v((0.1*s,-0.08,0.03),(0.035,0.025))
    E_+=[(pel,hip),(hip,kn),(kn,an),(an,toe)]
    sh=v((0.175*s,0,1.36),(0.05,0.05)); el=v((0.27*s,0.01,1.13),(0.04,0.04)); wr=v((0.34*s,-0.01,0.92),(0.032,0.028))
    hd=v((0.37*s,-0.02,0.84),(0.035,0.018))
    E_+=[(chs,sh),(sh,el),(el,wr),(wr,hd)]
me=bpy.data.meshes.new('Body'); me.from_pydata(V,E_,[]); me.update()
body=link(bpy.data.objects.new('Body',me))
sk=body.modifiers.new('Skin','SKIN'); 
for i,r in enumerate(R): me.skin_vertices[0].data[i].radius=r
me.skin_vertices[0].data[pel].use_root=True
bpy.context.view_layer.objects.active=body; body.select_set(True)
bpy.ops.object.modifier_apply(modifier='Skin')
body.data.materials.append(M['cloth_black']); body.data.materials.append(M['skin']); body.data.materials.append(M['glove']); body.data.materials.append(M['boot']); body.data.materials.append(M['vest'])
for p in body.data.polygons:
    c=p.center
    if c.z>1.40: p.material_index=1
    elif abs(c.x)>0.3 and c.z<0.98: p.material_index=2
    elif c.z<0.2: p.material_index=3
    elif 0.98<c.z<1.36 and abs(c.x)<0.17: p.material_index=4
smooth(body,2); add_mod_outline(body,0.005)

# ---------- head ----------
bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,radius=1,location=(0,0,1.6))
head=bpy.context.object; head.name='Head'; head.scale=(0.095,0.1,0.118)
bpy.ops.object.transform_apply(scale=True)
bm=bmesh.new(); bm.from_mesh(head.data)
for vt in bm.verts:   # anime jaw: narrow + pointed chin, flatter face
    z=vt.co.z-1.6
    if z<0:
        t=min(1,-z/0.118)
        vt.co.x*=1-0.45*t**1.5
        vt.co.y*=1-0.25*t
        if vt.co.y<0: vt.co.y*=1-0.15*t
    if vt.co.y<-0.05: vt.co.y=-0.05+(vt.co.y+0.05)*0.7
bm.to_mesh(head.data); bm.free()
head.data.materials.append(M['skin']); 
for p in head.data.polygons: p.use_smooth=True
head.modifiers.new('Subsurf','SUBSURF').levels=1; add_mod_outline(head,0.003)

def sphere(name,loc,scale,m,seg=16,rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,radius=1,location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.scale=scale; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth=True
    return o
# eyes (flat anime eyes on face surface)
for s in (1,-1):
    x=0.038*s
    sphere(f'EyeWhite{s}',(x,-0.074,1.588),(0.022,0.006,0.016),M['eye_white'],rot=(0,0,-0.25*s))
    sphere(f'Iris{s}',(x*0.98,-0.0795,1.586),(0.014,0.004,0.015),M['eye_red'],rot=(0,0,-0.25*s))
    sphere(f'Pupil{s}',(x*0.98,-0.0825,1.585),(0.006,0.002,0.008),M['pupil'])
    sphere(f'Highlight{s}',(x*0.98-0.004,-0.0845,1.592),(0.003,0.001,0.003),M['eye_white'])
    # upper lash: slanted (cool sharp eyes)
    bpy.ops.mesh.primitive_cube_add(location=(x,-0.0805,1.603),rotation=(0,0.18*s,-0.25*s))
    o=bpy.context.object; o.name=f'Lash{s}'; o.scale=(0.025,0.003,0.0032); o.data.materials.append(M['lash'])
    bpy.ops.mesh.primitive_cube_add(location=(x,-0.079,1.627),rotation=(0,-0.12*s,-0.25*s))
    o=bpy.context.object; o.name=f'Brow{s}'; o.scale=(0.02,0.002,0.0022); o.data.materials.append(M['lash'])
sphere('Mouth',(0,-0.07,1.523),(0.011,0.002,0.0018),M['lip'])
sphere('Mole',(-0.052,-0.072,1.567),(0.0022,0.001,0.0022),M['lash'])

# ---------- hair: bob ----------
bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,radius=1,location=(0,0.005,1.615))
hair=bpy.context.object; hair.name='Hair'; hair.scale=(0.112,0.118,0.132); bpy.ops.object.transform_apply(scale=True)
bm=bmesh.new(); bm.from_mesh(hair.data)
# extend lower part down to jaw-length bob and flare slightly
for vt in bm.verts:
    z=vt.co.z-1.615
    if z<0.0:
        t=-z/0.132
        vt.co.z=1.615-0.132*t*1.55
        f=1+0.12*t
        vt.co.x*=f; vt.co.y*=f
# open face window
dele=[f for f in bm.faces if f.calc_center_median().y<-0.04 and f.calc_center_median().z<1.645 and abs(f.calc_center_median().x)<0.085]
bmesh.ops.delete(bm,geom=dele,context='FACES')
dele=[f for f in bm.faces if f.calc_center_median().z<1.43]
bmesh.ops.delete(bm,geom=dele,context='FACES')
bm.to_mesh(hair.data); bm.free()
hair.data.materials.append(M['hair'])
so=hair.modifiers.new('Thick','SOLIDIFY'); so.thickness=0.012
for p in hair.data.polygons: p.use_smooth=True
hair.modifiers.new('Subsurf','SUBSURF').levels=1; add_mod_outline(hair,0.003)
# bangs: side-swept strands (from part on her right)
def strand(name,root,tip,w,th=0.006,bend=(0,0,0)):
    root=Vector(root); tip=Vector(tip); mid=(root+tip)/2+Vector(bend)
    bm=bmesh.new(); pts=[root,mid,tip]; rows=[]
    for i,p in enumerate(pts):
        ww=w*(1-i/2.2)
        d=(pts[min(i+1,2)]-pts[max(i-1,0)]).normalized(); side=d.cross(Vector((0,-1,0))).normalized()
        rows.append([bm.verts.new(p-side*ww),bm.verts.new(p+side*ww)])
    tipv=bm.verts.new(tip+(tip-mid).normalized()*0.02)
    for a,b in zip(rows,rows[1:]): bm.faces.new((a[0],a[1],b[1],b[0]))
    bm.faces.new((rows[-1][0],rows[-1][1],tipv))
    o=mesh_obj(name,bm); o.data.materials.append(M['hair'])
    s=o.modifiers.new('Th','SOLIDIFY'); s.thickness=th; s.offset=0
    o.modifiers.new('Subsurf','SUBSURF').levels=2
    for p in o.data.polygons: p.use_smooth=True
    add_mod_outline(o,0.002); return o
bangs=[((0.03,-0.1,1.72),(-0.035,-0.098,1.6),0.028,(0,-0.012,0)),
       ((0.0,-0.105,1.72),(-0.07,-0.09,1.575),0.026,(0,-0.012,0)),
       ((0.05,-0.1,1.715),(0.02,-0.1,1.615),0.022,(0,-0.01,0)),
       ((0.065,-0.095,1.705),(0.075,-0.085,1.57),0.02,(0.01,-0.01,0)),
       ((-0.04,-0.1,1.71),(-0.095,-0.075,1.53),0.024,(-0.01,-0.01,0)),
       ((-0.08,-0.08,1.69),(-0.105,-0.06,1.47),0.026,(-0.012,0,0)),
       ((0.085,-0.075,1.69),(0.108,-0.055,1.47),0.026,(0.012,0,0))]
for i,(a,b,w,bd) in enumerate(bangs): strand(f'Bang{i}',a,b,w,bend=bd)
# thin braid near right ear (her right = -x since she faces -y)
for i in range(6):
    z=1.6-i*0.028
    sphere(f'Braid{i}',(-0.088-0.004*i,-0.045,z),(0.011,0.011,0.016),M['hair'],seg=12)

# ---------- glasses ----------
for s in (1,-1):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.024,minor_radius=0.0012,location=(0.038*s,-0.091,1.585),rotation=(math.pi/2,0,-0.2*s))
    o=bpy.context.object; o.name=f'Lens{s}'; o.scale=(1.15,0.8,1); o.data.materials.append(M['gold'])
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0012,depth=0.1,location=(0.09*s,-0.04,1.595),rotation=(math.pi/2,0,0))
    o=bpy.context.object; o.name=f'Temple{s}'; o.data.materials.append(M['gold'])
bpy.ops.mesh.primitive_cylinder_add(radius=0.0012,depth=0.025,location=(0,-0.094,1.592),rotation=(0,math.pi/2,0))
bpy.context.object.name='Bridge'; bpy.context.object.data.materials.append(M['gold'])
# glasses chain
cv=bpy.data.curves.new('Chain','CURVE'); cv.dimensions='3D'; sp=cv.splines.new('BEZIER'); sp.bezier_points.add(2)
for bp,p in zip(sp.bezier_points,[(0.098,-0.07,1.59),(0.11,-0.06,1.5),(0.1,-0.04,1.42)]):
    bp.co=p; bp.handle_left_type=bp.handle_right_type='AUTO'
cv.bevel_depth=0.0012; ch=link(bpy.data.objects.new('GlassesChain',cv)); ch.data.materials.append(M['gold'])
# saturn hair clip on her left (+x) side
sphere('ClipPlanet',(0.1,-0.06,1.67),(0.012,0.012,0.012),M['gold'])
bpy.ops.mesh.primitive_torus_add(major_radius=0.02,minor_radius=0.0018,location=(0.1,-0.06,1.67),rotation=(1.2,0.4,0))
bpy.context.object.name='ClipRing'; bpy.context.object.data.materials.append(M['gold'])
# earrings
for s in (1,-1):
    bpy.ops.mesh.primitive_cone_add(radius1=0.004,depth=0.018,location=(0.093*s,-0.005,1.53),rotation=(math.pi,0,0))
    bpy.context.object.name=f'Earring{s}'; bpy.context.object.data.materials.append(M['gold'])

# ---------- shirt collar + tie ----------
bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=0.052,depth=0.05,location=(0,0,1.425))
o=bpy.context.object; o.name='Collar'; o.data.materials.append(M['cloth_black']); add_mod_outline(o,0.002)
bm=bmesh.new(); bm.from_mesh(o.data)
bmesh.ops.delete(bm,geom=[f for f in bm.faces if abs(f.normal.z)>0.9],context='FACES'); bm.to_mesh(o.data); bm.free()
o.modifiers.new('S','SOLIDIFY').thickness=0.004
bm=bmesh.new()
pts=[(0,-0.06,1.415,0.012),(0,-0.098,1.33,0.02),(0,-0.1,1.2,0.026),(0,-0.093,1.08,0.028)]
rows=[[bm.verts.new((x-w,y,z)),bm.verts.new((x+w,y,z))] for x,y,z,w in pts]
for a,b in zip(rows,rows[1:]): bm.faces.new((a[0],a[1],b[1],b[0]))
tp=bm.verts.new((0,-0.09,1.05)); bm.faces.new((rows[-1][0],rows[-1][1],tp))
t=mesh_obj('Tie',bm); t.data.materials.append(M['tie']); t.modifiers.new('S','SOLIDIFY').thickness=0.006; add_mod_outline(t,0.002)
# vest buttons
for i in range(3):
    sphere(f'VestBtn{i}',(0.035,-0.1,1.2-i*0.06),(0.006,0.003,0.006),M['gold'],seg=8)
# belt
bpy.ops.mesh.primitive_torus_add(major_radius=0.12,minor_radius=0.012,location=(0,0,1.0))
o=bpy.context.object; o.name='Belt'; o.scale=(1.02,0.78,0.9); o.data.materials.append(M['cloth_black'])
bpy.ops.mesh.primitive_cube_add(location=(0,-0.1,1.0)); o=bpy.context.object; o.name='Buckle'; o.scale=(0.018,0.004,0.013); o.data.materials.append(M['gold'])

# ---------- long coat (draped, open front, red lining) ----------
rings=[(1.40,0.17,0.105),(1.30,0.175,0.12),(1.15,0.16,0.115),(1.0,0.19,0.13),(0.8,0.23,0.15),(0.55,0.27,0.17),(0.3,0.30,0.19)]
seg=36; bm=bmesh.new(); rv=[]
for z,rx,ry in rings:
    row=[]
    for k in range(seg):
        a=2*math.pi*k/seg
        row.append(bm.verts.new((rx*math.sin(a), -ry*math.cos(a), z)))
    rv.append(row)
for a,b in zip(rv,rv[1:]):
    for k in range(seg):
        k2=(k+1)%seg
        bm.faces.new((a[k],a[k2],b[k2],b[k]))
# open front: remove faces around angle 0 (front, -y), widening downward
dele=[]
for f in bm.faces:
    c=f.calc_center_median()
    ang=math.atan2(c.x,-c.y)
    width=0.25+0.55*(1.4-c.z)/1.1
    if abs(ang)<width and c.z<1.37: dele.append(f)
bmesh.ops.delete(bm,geom=dele,context='FACES')
coat=mesh_obj('Coat',bm)
coat.data.materials.append(M['coat_lining']); coat.data.materials.append(M['coat'])
s=coat.modifiers.new('Th','SOLIDIFY'); s.thickness=0.008; s.offset=1; s.material_offset=1; s.material_offset_rim=0
smooth(coat,2); add_mod_outline(coat,0.004)
# lapels
for sd in (1,-1):
    bm=bmesh.new()
    a=bm.verts.new((0.06*sd,-0.105,1.40)); b=bm.verts.new((0.13*sd,-0.12,1.33)); c=bm.verts.new((0.09*sd,-0.125,1.15)); d=bm.verts.new((0.05*sd,-0.105,1.37))
    bm.faces.new((a,b,c,d) if sd>0 else (d,c,b,a))
    o=mesh_obj(f'Lapel{sd}',bm); o.data.materials.append(M['coat']); o.modifiers.new('S','SOLIDIFY').thickness=0.006; add_mod_outline(o,0.002)
sphere('PlanetPin',(0.11,-0.128,1.3),(0.008,0.003,0.008),M['gold'],seg=8)
# sleeves over arms
for sd in (1,-1):
    for (p0,p1,r0,r1) in [((0.175*sd,0,1.37),(0.27*sd,0.01,1.13),0.06,0.05),((0.27*sd,0.01,1.13),(0.335*sd,-0.008,0.95),0.05,0.047)]:
        p0=Vector(p0); p1=Vector(p1); d=p1-p0
        bpy.ops.mesh.primitive_cone_add(vertices=20,radius1=r0,radius2=r1,depth=d.length,end_fill_type='NOTHING',location=(p0+p1)/2)
        o=bpy.context.object; o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized())
        o.name=f'Sleeve{sd}'; o.data.materials.append(M['coat'])
        for p in o.data.polygons: p.use_smooth=True
        o.modifiers.new('S','SOLIDIFY').thickness=0.005; add_mod_outline(o,0.003)
# boot heels
for sd in (1,-1):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012,depth=0.05,location=(0.1*sd,0.035,0.025))
    bpy.context.object.name=f'Heel{sd}'; bpy.context.object.data.materials.append(M['boot'])

# ---------- lights, camera, render ----------
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.83,0.81,0.79,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.9
bpy.ops.object.light_add(type='SUN',location=(2,-3,4),rotation=(0.8,0.2,0.5)); bpy.context.object.data.energy=2.5
bpy.ops.object.camera_add(location=(0,-4.2,1.0),rotation=(math.pi/2,0,0)); cam=bpy.context.object; sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=1.95
sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=False
sc.render.resolution_x=640; sc.render.resolution_y=1000
sc.view_settings.view_transform='Standard'

# ---------- simple game rig ----------
bpy.ops.object.select_all(action='DESELECT')
arm_d=bpy.data.armatures.new('Rig'); rig=link(bpy.data.objects.new('Rig',arm_d))
bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='EDIT')
def bone(n,h,t,parent=None):
    b=arm_d.edit_bones.new(n); b.head=h; b.tail=t
    if parent: b.parent=arm_d.edit_bones[parent]; b.use_connect=False
    return b
bone('hips',(0,0,0.92),(0,0,1.08)); bone('spine',(0,0,1.08),(0,0,1.27),'hips'); bone('chest',(0,0,1.27),(0,0,1.43),'spine')
bone('neck',(0,0,1.43),(0,0,1.5),'chest'); bone('head',(0,0,1.5),(0,0,1.75),'neck')
for s,n in ((1,'L'),(-1,'R')):
    bone(f'upperarm.{n}',(0.175*s,0,1.36),(0.27*s,0.01,1.13),'chest'); bone(f'forearm.{n}',(0.27*s,0.01,1.13),(0.34*s,-0.01,0.92),f'upperarm.{n}')
    bone(f'hand.{n}',(0.34*s,-0.01,0.92),(0.37*s,-0.02,0.84),f'forearm.{n}')
    bone(f'thigh.{n}',(0.085*s,0,0.9),(0.095*s,0.005,0.5),'hips'); bone(f'shin.{n}',(0.095*s,0.005,0.5),(0.1*s,0.01,0.1),f'thigh.{n}')
    bone(f'foot.{n}',(0.1*s,0.01,0.1),(0.1*s,-0.08,0.03),f'shin.{n}')
bpy.ops.object.mode_set(mode='OBJECT')
deform=['Body','Sleeve1','Sleeve-1']
for o in list(bpy.data.objects):
    if o.type not in ('MESH','CURVE') or o.name=='Rig': continue
    bpy.ops.object.select_all(action='DESELECT')
    if o.name.split('.')[0] in deform:
        o.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active=rig
        try: bpy.ops.object.parent_set(type='ARMATURE_AUTO')
        except Exception as e: print('autoweight fail',o.name,e)
    else:
        name=o.name
        target='head' if o.location.z>1.45 or name.startswith(('Eye','Iris','Pupil','High','Lash','Brow','Mouth','Mole','Lens','Temple','Bridge','Clip','Earring','Bang','Braid','Hair','Glasses')) else ('chest' if o.location.z>1.1 else 'hips')
        if name.startswith('Heel'): target='foot.L' if o.location.x>0 else 'foot.R'
        mw=o.matrix_world.copy(); o.parent=rig; o.parent_type='BONE'; o.parent_bone=target; o.matrix_world=mw

def manual(o):
    o.parent=rig; o.parent_type='OBJECT'; o.parent_bone=''; mod=o.modifiers.new('Armature','ARMATURE'); mod.object=rig
    o.modifiers.move(o.modifiers.find('Armature'),0)
    gs={}
    def g(n):
        if n not in gs: gs[n]=o.vertex_groups.new(name=n)
        return gs[n]
    for vt in o.data.vertices:
        co=o.matrix_world@vt.co; z=co.z
        if z>1.3: g('chest').add([vt.index],1,'REPLACE')
        elif z>1.1:
            t=(z-1.1)/0.2; g('chest').add([vt.index],t,'REPLACE'); g('spine').add([vt.index],1-t,'REPLACE')
        elif z>0.9: g('hips').add([vt.index],1,'REPLACE')
        else:
            side='L' if co.x>=0 else 'R'; t=min(1,(0.9-z)/0.5)*0.6
            g('hips').add([vt.index],1-t,'REPLACE'); g(f'thigh.{side}').add([vt.index],t,'REPLACE')
for n in ['Coat','Lapel1','Lapel-1','Tie','Collar','Belt','Buckle']:
    o=bpy.data.objects[n]; mw=o.matrix_world.copy(); manual(o); o.matrix_world=mw
