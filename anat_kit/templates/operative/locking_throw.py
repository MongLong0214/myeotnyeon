"""Trace the second instrument throw with opposed hand positions and inextensible silk."""
import math

import numpy as np
from mathutils import Vector
from first_throw import ease,sample,smooth,distances,UP



def relax_span(points, centre, weight, rooted):
    """Round the slack silk on its arclength while holding its two ends."""
    if weight<=0:
        return points
    co=np.asarray(points)
    arc=np.asarray(distances(points))
    if arc[-1]<.0002:
        return points
    # Friction supports the crossings and the two grip points. Away from
    # them, adjacent pieces of the same silk share a smoothly turning tangent.
    width=np.full(len(arc),.00064)
    if rooted:
        radius=np.linalg.norm(co-np.asarray(centre),axis=1)
        width*=.32+.68*np.clip((radius-.00033)/.00090,0,1)
    width=np.minimum(width,.72*np.minimum(arc,arc[-1]-arc))
    offsets=np.linspace(-2.4,2.4,15)
    gaussian=np.exp(-.5*offsets**2)
    samples=arc[:,None]+offsets*width[:,None]
    filtered=np.column_stack([np.average(np.interp(samples,arc,axis),weights=gaussian,axis=1) for axis in co.T])
    out=[Vector(v) for v in co+weight*(filtered-co)]
    out[0],out[-1]=points[0],points[-1]
    return out


def reverse_throw(origin,normal,centre,across,forward,sign,u,clip,offcut,arm_length):
    first=ease((u-.11)/.22)
    first_seat=ease((u-.265)/.17)
    reverse=ease((u-.49)/.23)
    lock=ease((u-.735)/.105)
    dress=ease((u-.845)/.10)
    radius=.00069*(1-first_seat)+.00014*first_seat
    span=.00086*(1-first_seat)+.00027*first_seat
    phase=(1-sign)*math.pi*.67
    coil=[]
    for i in range(37):
        t=i/36*first
        angle=phase+sign*1.38*math.pi*t
        p=centre+sign*(1-2*t)*across*span
        p+=radius*sign*(math.cos(angle)*forward+math.sin(angle)*UP)
        coil.append(p+UP*(.00017+.00072*(1-first_seat)))
    approach=origin.lerp(coil[0],.56)+UP*.00027
    path=smooth([origin,origin+normal*.0003,approach,coil[0]])+coil[1:]
    # The second overhand turn reverses the first while the seated first
    # crossing stays in place. Both working ends travel around its outside.
    r=.000135+.000445*reverse*(1-lock)
    w=.00022+.00044*reverse*(1-lock)
    start=path[-1]
    phase=(1+sign)*math.pi*.67
    for i in range(1,37):
        t=i/36*reverse
        a=phase-sign*1.43*math.pi*t
        over=(math.cos(a)-math.cos(phase))*forward + (math.sin(a)-math.sin(phase))*UP
        p=start+sign*(2*t*w*across+r*over)
        p+=t*(UP*(.00026+.00048*(1-lock))+forward*(.00007+.00020*(1-lock)))
        path.append(p)
    # Pull to opposite sides after each throw. Preserve the actual length of
    # the shorter arm and match the measured blade engagement after locking.
    angle=math.pi*reverse
    away=(sign*(-math.cos(angle)*across+math.sin(angle)*forward)+
          UP*(.24+.24*sign*math.sin(angle))+.12*forward).normalized()
    start=path[-1]
    reach=arm_length-distances(path)[-1]-.00068
    if reach<.00035:raise ValueError(('No working tail left',u,sign,reach))
    span=min(reach*.88,.0024+.00145*first_seat+.00025*lock)
    grip=start+span*away
    pulled=smooth([start,start.lerp(grip,.46)+UP*.00032*(1-lock),grip])
    dressed=smooth([start,*clip[1:]])
    a=sample(pulled,distances(pulled)[-1],42)
    b=sample(dressed,distances(dressed)[-1],42)
    tip=[x.lerp(y,dress) for x,y in zip(a,b)]
    if distances(tip)[-1]>reach:
        if dress==1:raise ValueError(('Secured tails do not reach scissors',reach,distances(tip)[-1]))
        tip=sample(tip,reach,len(tip))
    # Slack silk curves out of the loaded span and settles against the
    # field. Its tangent at the jaw follows the loaded silk continuously.
    d=(tip[-1]-tip[-4]).normalized()
    loose=(.68*away+.48*forward-UP*.19).normalized()
    end=tip[-1]
    flowing=smooth([end,end+d*.00065,end+d*.0010+loose*.00115,
                    end+loose*.0030+UP*.00018,end+loose*.0072-UP*.00032,
                    end+loose*.017+UP*.00024])
    raw=sample(flowing,.024,105)
    natural=sample(smooth(offcut),.024,105)
    return path+tip[1:],[x.lerp(y,dress) for x,y in zip(raw,natural)],radius
