"""Round the terminal wound margin and reveal the two root profiles on gauze."""
import math
import bpy
from mathutils import Quaternion,Vector


def terminal_margin():
    gum=bpy.data.objects['Lingual gingiva • wound margin']
    # Round the evaluated distal cap after reflection, subdivision and shell
    # thickness. The lateral arc blends into the retromolar attached tissue.
    nodes=bpy.data.node_groups.new('Distal reflection curved over the posterior crest','GeometryNodeTree')
    for io in ('INPUT','OUTPUT'):nodes.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
    node,link=nodes.nodes.new,nodes.links.new
    xyz=node('ShaderNodeSeparateXYZ');link(node('GeometryNodeInputPosition').outputs[0],xyz.inputs[0])
    def calc(op,a,b):
        n=node('ShaderNodeMath');n.operation=op
        for index,value in enumerate((a,b)):
            if isinstance(value,(float,int)):n.inputs[index].default_value=value
            else:link(value,n.inputs[index])
        return n.outputs[0]
    def eased(axis,lo,hi):
        n=node('ShaderNodeMapRange');n.interpolation_type,n.clamp='SMOOTHERSTEP',True
        n.inputs['From Min'].default_value=lo;n.inputs['From Max'].default_value=hi
        link(xyz.outputs[axis],n.inputs[0]);return n.outputs[0]
    x=calc('MAXIMUM',calc('SUBTRACT',xyz.outputs['X'],.0285),0)
    y=calc('MAXIMUM',calc('ADD',xyz.outputs['Y'],.0262),0)
    u,v=calc('DIVIDE',x,.00335),calc('DIVIDE',y,.00435)
    r=calc('POWER',calc('ADD',calc('MULTIPLY',u,u),calc('MULTIPLY',v,v)),.5)
    shrink=calc('SUBTRACT',calc('DIVIDE',1,calc('MAXIMUM',1,r)),1)
    weight=calc('MULTIPLY',eased('Y',-.030,-.023),eased('X',.025,.0316))
    shrink=calc('MULTIPLY',shrink,weight)
    delta=node('ShaderNodeCombineXYZ')
    link(calc('MULTIPLY',x,shrink),delta.inputs[0]);link(calc('MULTIPLY',y,shrink),delta.inputs[1])
    link(calc('MULTIPLY',weight,-.00125),delta.inputs[2])
    move=node('GeometryNodeSetPosition');link(node('NodeGroupInput').outputs[0],move.inputs[0]);link(delta.outputs[0],move.inputs['Offset']);link(move.outputs[0],node('NodeGroupOutput').inputs[0])
    gum.modifiers.new('Curved corner of the retromolar incision','NODES').node_group=nodes

def specimen_profiles():
    obj = bpy.data.objects['Retrieved superior root segment']
    # The base scene adds its own long-axis roll. Compose the desired tray
    # presentation before it and keep the lowest point seated on the gauze.
    original = obj.rotation_quaternion.copy()
    base = Quaternion((0,1,0),-.94)
    profile = Quaternion((0,1,0),math.radians(142))@Quaternion((1,0,0),math.radians(5))
    rotated = original@base@profile@base.inverted()
    def seat(rotation):
        points = [rotation@v.co for v in obj.data.vertices]
        return Vector(((min(p.x for p in points)+max(p.x for p in points))/2,
                       (min(p.y for p in points)+max(p.y for p in points))/2,min(p.z for p in points)))
    obj.parent.location += seat(original)-seat(rotated)
    obj.rotation_quaternion = rotated
    # Rake both restored planes from the edge of the tray. Link the light
    # to the specimens so the woven gauze retains its original exposure.
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    target = obj.matrix_world.translation.copy()
    camera = bpy.data.objects['Macro specimen']
    q = camera.matrix_world.to_quaternion()
    lamp = bpy.data.lights.new('Side light on the two radicular planes','AREA')
    lamp.energy,lamp.shape,lamp.size,lamp.size_y = .034,'RECTANGLE',.009,.023
    lamp.color = (1.,.93,.83)
    ob = bpy.data.objects.new(lamp.name,lamp)
    scene.collection.objects.link(ob)
    ob.location = target+q@Vector((-.031,.014,.010))
    ob.rotation_euler = (target-ob.location).to_track_quat('-Z','Y').to_euler()
    pieces = bpy.data.collections.new('Retrieved radicular tissue')
    for name in ('Retrieved superior root segment','Retrieved inferior root segment'):
        pieces.objects.link(bpy.data.objects[name])
    ob.light_linking.receiver_collection = pieces
