import bpy
import math
from mathutils import Vector

# SALA CARTOON 3D baseada na referência.
# Frente aberta para visualizar o interior. Sem câmera ou iluminação extras.

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def mat(n,c,r=0.75,metal=0):
    m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value=(*c,1)
    p.inputs["Roughness"].default_value=r; p.inputs["Metallic"].default_value=metal
    return m
def cube(n,loc,dim,m,b=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=n
    o.dimensions=dim; bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(m)
    if b:
        x=o.modifiers.new("Bordas suaves","BEVEL"); x.width=b; x.segments=3
        o.modifiers.new("Normais ponderadas","WEIGHTED_NORMAL")
    return o
def cyl(n,loc,r,d,m,verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d,location=loc)
    o=bpy.context.object; o.name=n; o.data.materials.append(m)
    x=o.modifiers.new("Bordas suaves","BEVEL"); x.width=min(r*.1,d*.1); x.segments=2
    o.modifiers.new("Normais","WEIGHTED_NORMAL"); return o
def sphere(n,loc,scale,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=loc)
    o=bpy.context.object; o.name=n; o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth=True
    return o
def leaf(n,a,b,w,m):
    a,b=Vector(a),Vector(b); d=b-a
    o=sphere(n,(a+b)/2,(w,w*.32,d.length*.58),m)
    o.rotation_mode="QUATERNION"; o.rotation_quaternion=d.to_track_quat("Z","Y")
    return o

beige=mat("Paredes bege",(.72,.52,.37)); side=mat("Paredes laterais",(.62,.43,.31))
floor=mat("Piso cinza",(.42,.42,.43)); grout=mat("Rejunte",(.23,.23,.24))
wood=mat("Madeira",(.34,.12,.045)); wood2=mat("Madeira clara",(.52,.24,.075))
darkwood=mat("Madeira escura",(.19,.065,.025)); red=mat("Sofá vermelho",(.68,.025,.035))
blue=mat("Cortinas azuis",(.015,.12,.48)); blue2=mat("Azul escuro",(.008,.055,.25))
glass=mat("Vidro azul",(.10,.42,.66),.22); screen=mat("Tela TV",(.008,.012,.02),.25)
green=mat("Folhas verdes",(.035,.34,.045)); green2=mat("Folhas claras",(.12,.52,.055))
pot=mat("Vaso terracota",(.42,.14,.045)); soil=mat("Terra",(.12,.055,.02))
metal=mat("Metal",(.55,.58,.60),.3,.55); cream=mat("Teto",(.82,.77,.70))
rug=mat("Tapete",(.62,.43,.25)); rug2=mat("Tapete interno",(.76,.61,.43))
white=mat("Difusor",(.95,.88,.70))

# Sala 8 x 6 x 3.5, com frente aberta.
cube("Base do piso",(0,0,-.12),(8.2,6.2,.24),floor,.03)
for x in range(-4,5): cube("Rejunte vertical",(x,0,.006),(.018,6,.008),grout)
for y in range(-3,4): cube("Rejunte horizontal",(0,y,.008),(8,.018,.008),grout)
cube("Parede do fundo",(0,2.94,1.72),(8,.18,3.44),beige,.02)
cube("Parede esquerda",(-3.94,0,1.72),(.18,6,3.44),side,.02)
cube("Parede direita",(3.94,0,1.72),(.18,6,3.44),side,.02)
cube("Rodapé fundo",(0,2.82,.13),(7.85,.1,.26),wood,.02)
cube("Rodapé esquerdo",(-3.82,0,.13),(.1,5.75,.26),wood,.02)
cube("Rodapé direito",(3.82,0,.13),(.1,5.75,.26),wood,.02)
cube("Moldura topo fundo",(0,2.8,3.38),(8,.24,.16),darkwood,.03)
cube("Moldura topo esquerda",(-3.8,0,3.38),(.24,5.8,.16),darkwood,.03)
cube("Moldura topo direita",(3.8,0,3.38),(.24,5.8,.16),darkwood,.03)
cube("Teto",(0,0,3.52),(8,6,.12),cream,.02)

# Porta na parede esquerda
cube("Porta",(-3.825,-1.78,1.42),(.055,1.02,2.72),wood2,.04)
cube("Painel superior porta",(-3.788,-1.78,1.92),(.025,.72,.78),wood,.03)
cube("Painel inferior porta",(-3.788,-1.78,.88),(.025,.72,.70),wood,.03)
for y in (-2.32,-1.24): cube("Batente vertical porta",(-3.73,y,1.48),(.16,.12,2.95),darkwood,.02)
cube("Batente superior porta",(-3.73,-1.78,2.96),(.16,1.2,.14),darkwood,.02)
sphere("Maçaneta",(-3.68,-1.35,1.42),(.075,.075,.075),metal)

# Janela central na parede de fundo
cube("Vidro esquerdo",(-.47,2.82,2.38),(.88,.035,1.12),glass)
cube("Vidro direito",(.47,2.82,2.38),(.88,.035,1.12),glass)
cube("Travessa vertical janela",(0,2.77,2.38),(.075,.1,1.25),wood2,.01)
cube("Travessa horizontal janela",(0,2.77,2.38),(1.92,.1,.075),wood2,.01)
cube("Moldura superior janela",(0,2.76,3.02),(2.1,.16,.12),darkwood,.02)
cube("Moldura inferior janela",(0,2.76,1.74),(2.1,.16,.12),darkwood,.02)
for x in (-1.02,1.02): cube("Moldura lateral janela",(x,2.76,2.38),(.12,.16,1.38),darkwood,.02)
cyl("Varão cortina",(0,2.52,3.1),.035,2.75,wood,24).rotation_euler[1]=math.pi/2
for s in (-1,1):
    x=s*1.17; cube("Cortina",(x,2.48,2.48),(.48,.13,1.42),blue,.08)
    for j in range(5):
        cube("Dobra cortina",(x+(j-2)*.075,2.39,2.48),(.035,.045,1.34),blue2 if j%2==0 else blue,.01)

# Sofá de três lugares
sy=1.92
cube("Base sofá",(0,sy,.62),(2.55,.88,.28),darkwood,.1)
cube("Assento sofá",(0,sy-.12,.83),(2.48,.82,.34),red,.12)
cube("Encosto sofá",(0,sy+.29,1.42),(2.48,.32,1.08),red,.14)
for x in (-.8,0,.8):
    cube("Almofada encosto",(x,sy+.095,1.47),(.78,.12,.82),red,.12)
    cube("Almofada assento",(x,sy-.2,.91),(.78,.63,.18),red,.06)
for x in (-1.3,1.3):
    cube("Braço sofá",(x,sy-.05,1.05),(.34,.9,.82),red,.12)
    cube("Topo braço sofá",(x,sy-.05,1.43),(.34,.85,.12),red,.05)
for x in (-1.05,1.05):
    for y in (sy-.3,sy+.3): cube("Pé sofá",(x,y,.39),(.12,.12,.22),wood,.02)

# Tapete e mesa de centro
cube("Tapete",(0,-.15,.045),(3.75,2.15,.07),rug,.08)
cube("Centro tapete",(0,-.15,.085),(3.48,1.88,.025),rug2,.05)
cube("Tampo mesa",(0,-.1,.58),(1.65,.88,.15),wood2,.08)
cube("Saia mesa",(0,-.1,.47),(1.4,.65,.1),wood,.02)
for x in (-.65,.65):
    for y in (-.4,.2): cube("Perna mesa",(x,y,.27),(.12,.12,.48),darkwood,.02)

# Rack e televisão no lado direito
rx,ry=3.25,1.15
cube("Rack base",(rx,ry,.55),(1.18,1.05,.18),darkwood,.04)
cube("Rack tampo",(rx,ry,1.12),(1.32,1.12,.14),wood2,.04)
for x in (rx-.53,rx+.53): cube("Lateral rack",(x,ry,.83),(.1,.98,.48),wood,.02)
cube("Prateleira interna rack",(rx,ry,.83),(1,.92,.07),wood2,.02)
cube("Divisória rack",(rx,ry,.83),(.07,.92,.48),wood,.01)
for x in (rx-.27,rx+.27):
    cube("Frente gaveta",(x,ry-.505,.81),(.43,.045,.25),wood2,.02)
    cube("Puxador gaveta",(x,ry-.54,.82),(.16,.035,.035),metal,.01)
cube("Base TV",(rx,ry,1.26),(.5,.28,.06),screen,.02)
cube("Televisão",(rx,ry+.08,1.88),(1.18,.13,.86),screen,.04)
cube("Tela",(rx,ry-.001,1.88),(1.07,.018,.73),mat("Imagem escura",(.035,.07,.12),.2),.02)
cube("Prateleira direita",(3.68,1.25,2.85),(.42,1.65,.12),wood2,.03)
for y in (.65,1.85): cube("Suporte prateleira",(3.69,y,2.7),(.2,.1,.3),darkwood,.02)
for i,(y,c) in enumerate(zip((.72,.88,1.04,1.22),(red,blue,green,darkwood))):
    cube("Livro prateleira",(3.6,y,3.06),(.22,.12,.38+(i%2)*.05),c,.01)

# Plantas no canto e na prateleira
cyl("Vaso grande",(-2.95,1.95,.42),.32,.62,pot)
cyl("Terra vaso",(-2.95,1.95,.74),.27,.045,soil)
cyl("Caule planta",(-2.95,1.95,1.28),.035,1.1,wood,16)
for i in range(9):
    a=i*2*math.pi/9
    leaf("Folha planta grande",(-2.95,1.95,1.3+(i%3)*.1),
         (-2.95+math.cos(a)*.58,1.95+math.sin(a)*.5,1.65+(i%3)*.18),.15,green if i%2 else green2)
cyl("Vaso pequeno",(3.61,1.6,3.1),.11,.16,pot)
for i in range(5):
    a=i*2*math.pi/5
    leaf("Folha planta prateleira",(3.61,1.6,3.17),
         (3.61+math.cos(a)*.28,1.6+math.sin(a)*.28,3.34),.075,green2)

# Luminária no teto
cyl("Base luminária",(0,.25,3.43),.42,.1,darkwood)
cyl("Difusor luminária",(0,.25,3.35),.34,.055,white)

bpy.ops.object.select_all(action="DESELECT")
base=bpy.data.objects.get("Base do piso")
if base:
    base.select_set(True); bpy.context.view_layer.objects.active=base
print("Sala 3D criada.")
