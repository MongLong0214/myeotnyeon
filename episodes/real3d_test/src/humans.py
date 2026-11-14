"""MPFB human builder (generic characters; macro values chosen to avoid any real likeness)."""
import bpy, addon_utils, os
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
A = os.path.expanduser("~/Library/Application Support/Blender/5.2/mpfb/data")

def asset(kind, name, ext=".mhclo"):
    d = os.path.join(A, kind, name)
    return os.path.join(d, name + ext)

def make(name, gender, age, skin, hair, clothes, eyebrow="eyebrow001", muscle=0.5, weight=0.5, height=0.5, x=0.0):
    mac = TargetService.get_default_macro_info_dict()
    mac.update(gender=gender, age=age, muscle=muscle, weight=weight, height=height)
    mac["race"] = {"asian": 0.9, "caucasian": 0.05, "african": 0.05}
    base = HumanService.create_human(macro_detail_dict=mac)
    base.name = name
    rig = HumanService.add_builtin_rig(base, "default")
    rig.name = name + "_rig"
    HumanService.set_character_skin(os.path.join(A, "skins", skin, skin + ".mhmat"), base, skin_type="ENHANCED_SSS")
    HumanService.add_mhclo_asset(os.path.join(A, "eyes", "high-poly", "high-poly.mhclo"), base, asset_type="Eyes", subdiv_levels=0)
    HumanService.add_mhclo_asset(asset("eyebrows", eyebrow), base, asset_type="Eyebrows", subdiv_levels=0)
    HumanService.add_mhclo_asset(asset("eyelashes", "eyelashes01"), base, asset_type="Eyelashes", subdiv_levels=0)
    HumanService.add_mhclo_asset(asset("hair", hair), base, asset_type="Hair", subdiv_levels=0)
    for c in clothes:
        HumanService.add_mhclo_asset(asset("clothes", c), base, asset_type="Clothes", subdiv_levels=1)
    rig.location.x = x
    return base, rig
