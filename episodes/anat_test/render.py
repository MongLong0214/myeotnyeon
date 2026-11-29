import bpy, sys
argv=sys.argv[sys.argv.index("--")+1:]
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='METAL'; p.get_devices()
for d in p.devices: d.use = (d.type=='METAL')
sc=bpy.context.scene
sc.render.filepath=argv[0]
if len(argv)>1: sc.cycles.samples=int(argv[1])
