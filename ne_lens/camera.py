# SPDX-License-Identifier: GPL-3.0-only
import bpy
from . import optics
from .catalog import LIB, selection, label, gate_width
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

def corners(obj):
    o=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [o.matrix_world @ Vector(v) for v in o.bound_box]

def measure(scene,cam,pts):
    p=[world_to_camera_view(scene,cam,v) for v in pts]
    if min(v.z for v in p)<=cam.data.clip_start or max(v.z for v in p)>=cam.data.clip_end:
        return dict(status="DEPTH")
    l,r=min(v.x for v in p),max(v.x for v in p)
    b,t=min(v.y for v in p),max(v.y for v in p)
    margin=min(l,b,1-r,1-t)
    return dict(height=t-b,center=[(l+r)/2,(b+t)/2],margin=margin,
                status="OUT" if margin < 0 else "EDGE" if margin<.05 else "OK")

def build(ctx,obj,profiles=None,mode=None):
    s=ctx.scene
    mode=mode or s.ne_mode
    if not s.camera or s.camera.data.type!='PERSP' or not obj or obj.type!='MESH':
        raise ValueError("Select a mesh and set a perspective camera")
    if s.render.use_border:
        raise ValueError("Disable render region first")
    if obj.name not in ctx.view_layer.objects or not obj.visible_get():
        raise ValueError('Select a visible mesh in the active view layer')
    src=s.camera.evaluated_get(ctx.evaluated_depsgraph_get())
    source_matrix=src.matrix_world.copy()
    attrs={key:getattr(src.data,key) for key in ('sensor_width','sensor_height','sensor_fit','clip_start','clip_end','shift_x','shift_y')}
    pts=corners(obj)
    center=sum(pts,Vector())/8
    rot=source_matrix.to_quaternion()
    back=rot @ Vector((0,0,1))
    up=rot @ Vector((0,1,0))
    heights=[(v-center).dot(up) for v in pts]
    offsets=[(v-center).dot(back) for v in pts]
    group=bpy.data.collections.new("NE • "+obj.name)
    s.collection.children.link(group)
    made=[]
    try:
        for idx,k in enumerate('abc'):
            key=profiles[idx] if profiles else getattr(s,'ne_id_'+k)
            item=LIB.get(key)
            mm=item['mm'] if item else getattr(s,'ne_'+k)
            data=bpy.data.cameras.new("NE %g mm"%mm)
            cam=bpy.data.objects.new(data.name,data)
            group.objects.link(cam)
            made.append(cam)
            for attr in ('sensor_width','sensor_height','sensor_fit','clip_start','clip_end'):
                setattr(data,attr,attrs[attr])
            width = gate_width(s)
            if width is not None:
                data.sensor_fit = 'HORIZONTAL'
                data.sensor_width = width
            data.lens=mm
            cam.name=k.upper()+" • "+(label(item) if item else "%g mm"%mm)
            cam["ne_profile"]=key
            cam["ne_mode"]=mode
            cam.rotation_mode='QUATERNION'
            cam.rotation_quaternion=rot
            lo=max(offsets)+data.clip_start+1e-5
            hi=min(offsets)+data.clip_end-1e-4
            if mode=='FIXED':
                cam.location=source_matrix.translation
                data.shift_x=attrs['shift_x']
                data.shift_y=attrs['shift_y']
                hi=(cam.location-center).dot(back)
                if hi<=0: raise ValueError("Subject behind camera")
            else:
                goal=s.ne_fill/100
                # Project the eight corners in camera space without touching
                # Blender's dependency graph during each bisection step.
                frame=data.view_frame(scene=s)
                scale=abs(frame[0].z)/(max(v.y for v in frame)-min(v.y for v in frame))
                def height(distance):
                    values=[y/(distance-z) for y,z in zip(heights,offsets)]
                    return (max(values)-min(values))*scale
                if lo>=hi or height(lo)<goal or height(hi)>goal:
                    raise ValueError('Cannot match height within clipping range')
                for _ in range(64):
                    mid=(lo+hi)/2
                    if height(mid)>goal:
                        lo=mid
                    else:
                        hi=mid
                    if hi-lo<1e-8*max(hi,.001):
                        break
                cam.location=center+back*hi
            data.dof.use_dof=s.ne_iris!='OFF'
            data.dof.aperture_fstop=item['stop'] if item and s.ne_iris=='PROXY' else s.ne_fstop
            if obj == s.ne_stage_head:
                face = obj.matrix_world @ Vector((0,-.086, .067))
                hi = max(data.clip_start,(cam.location-face).dot(back))
            data.dof.focus_distance=hi
            shape = s.ne_shape_a if profiles else getattr(s,'ne_shape_'+k)
            data.dof.aperture_blades, data.dof.aperture_ratio = optics.LOOKS[shape][1:3]
            cam['ne_shape'] = shape
            ctx.view_layer.update()
            framing=measure(s,cam,pts)
            if mode=='MATCH' and abs(framing.get('height',0)-goal)>.0001:
                raise ValueError('Projection check failed. Check scale and clip range')
            cam['ne_box']=framing.get('height',-1.)
            cam['ne_status']=framing['status']
            cam['ne_iris_mode']=s.ne_iris
            cam["ne_target"]=obj
            cam["ne_frame"]=s.frame_current
        return made
    except Exception:
        for cam in made:
            data=cam.data
            bpy.data.objects.remove(cam,do_unlink=True)
            bpy.data.cameras.remove(data)
        bpy.data.collections.remove(group)
        raise

def audit(s,cams,obj):
    start,sub=s.frame_current,s.frame_subframe
    original=s.camera
    rows=[]
    try:
        for f in range(s.frame_start,s.frame_end+1):
            s.frame_set(f)
            pts=corners(obj)
            for cam in cams:
                c=cam.evaluated_get(bpy.context.evaluated_depsgraph_get())
                rows.append(dict(frame=f,camera=cam.name,mm=c.data.lens,
                                 sensor_width_mm=c.data.sensor_width, sensor_fit=c.data.sensor_fit,
                                 profile=cam.get('ne_profile'),mode=cam.get('ne_mode'),
                                 iris_shape=cam.get('ne_shape','CLEAR'),
                                 f_number=c.data.dof.aperture_fstop if c.data.dof.use_dof else None,
                                 focus_bu=c.data.dof.focus_distance,
                                 **measure(s,c,pts)))
    finally:
        s.frame_set(start,subframe=sub)
        s.camera=original
    return rows
