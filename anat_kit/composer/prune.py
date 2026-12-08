"""Which per-frame meshes a render chunk can delete: those no frame of the chunk instances (pure, no bpy)."""


def prunable(mesh_names, visible_per_frame):
    keep = set().union(*visible_per_frame) if visible_per_frame else set()
    return [n for n in mesh_names if n not in keep] if keep else []
