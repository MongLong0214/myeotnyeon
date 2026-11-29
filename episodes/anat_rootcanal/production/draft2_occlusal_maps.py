"""The remaining buccal portion of the same section for two occlusal views."""
from draft2_section import *
def buccal(name,pocket):
    # Use a single external shell across the entire chewing surface.
    region=np.minimum(outer,-pocket)
    region=np.minimum(region,z+1.9)
    output(name,region,reduce=.69)
buccal('buccal-intact',disease)
buccal('buccal-access',prepared)
