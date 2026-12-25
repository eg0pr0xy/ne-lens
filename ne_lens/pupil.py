# SPDX-License-Identifier: GPL-3.0-only
"""Controlled Cycles experiments. Parameters are creative, not calibrated."""
import math
import bpy
import numpy as np
from pathlib import Path
from tempfile import TemporaryDirectory
import json

# Key, creative label, iris sides, pupil offset in mm, k1, RGB split, edge EV, glow.
STUDIES = (
    ('L1_50','CLEAN',11,0.,-.003,.0002,.08,.008),
    ('L3_50','FACET',6,18.,.012,.0013,.18,.04),
    ('L4_50','VINTAGE',8,37.,.039,.003,.32,.16),
)


def stop(scene,cam,offset):
    """Second aperture in front of the virtual pupil, visible only to camera rays."""
    d=offset*.001
    if not d:
        return None
    iris=cam.data.dof
    if not cam.data.clip_start<d<iris.focus_distance:
        raise ValueError('Aperture plane outside the camera clip or focus range')
    radius=.0005*cam.data.lens/iris.aperture_fstop
    aperture=radius*(1-d/iris.focus_distance)*1.06
    points=[]
    faces=[]
    for i in range(128):
        angle=i*math.tau/128
        for r in (aperture,.18):
            points.append((r*math.cos(angle),r*math.sin(angle),-d))
        j=i*2
        faces.append((j,j+1,(j+3)%256,(j+2)%256))
    mesh=bpy.data.meshes.new('NE pupil stop')
    mesh.from_pydata(points,[],faces)
    mesh.update()
    obj=bpy.data.objects.new('NE pupil stop',mesh)
    scene.collection.objects.link(obj)
    obj.parent=cam
    obj.visible_shadow=False
    obj.visible_diffuse=False
    obj.visible_glossy=False
    obj.visible_transmission=False
    obj.visible_volume_scatter=False
    mat=bpy.data.materials.new('NE black stop')
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    emission=nodes.new('ShaderNodeEmission')
    emission.inputs['Strength'].default_value=0
    mat.node_tree.links.new(emission.outputs[0],nodes['Material Output'].inputs['Surface'])
    mesh.materials.append(mat)
    return obj


def remove_stop(obj):
    if obj is None:
        return
    mesh=obj.data
    mat=mesh.materials[0]
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(mesh)
    bpy.data.materials.remove(mat)


def render_studies(ctx):
    """Render the stage once per pupil. Never link the stop into the working scene."""
    from . import batch, optics
    from .catalog import LIB
    s=ctx.scene
    original=s.ne_stage_camera
    if not original or original.name not in s.objects or not s.ne_stage_head:
        raise ValueError('Create the portrait stage first')
    if s.render.use_multiview:
        raise ValueError('Use single-view output')
    dest=batch.folder(s,'pupil')
    scene=s.copy()
    cam=data=mask=None
    records=[]
    tiles=[]
    try:
        scene.timeline_markers.clear()
        scene.animation_data_clear()
        r=scene.render
        r.engine='CYCLES'
        r.use_compositing=r.use_sequencer=r.use_stamp=r.use_border=False
        r.film_transparent=False
        r.resolution_percentage=100
        r.use_file_extension=True
        r.resolution_x,r.resolution_y=640,360
        r.pixel_aspect_x=r.pixel_aspect_y=1
        scene.cycles.use_denoising=False
        scene.cycles.samples=s.ne_study_samples
        scene.cycles.use_adaptive_sampling=False
        data=bpy.data.cameras.new('NE • Controlled 50')
        cam=bpy.data.objects.new('NE • Controlled 50',data)
        scene.collection.objects.link(cam)
        cam.matrix_world=original.matrix_world.copy()
        scene.camera=cam
        data.sensor_fit='HORIZONTAL'
        data.sensor_width=36
        data.lens=50
        data.clip_start=.002
        data.dof.use_dof=True
        data.dof.aperture_fstop=2
        data.dof.focus_distance=1.124
        for key,label,blades,offset,k1,ca,ev,glow in STUDIES:
            if not s.ne_cat_eye:
                offset=0
            data.dof.aperture_blades=blades
            mask=stop(scene,cam,offset)
            with TemporaryDirectory() as work:
                path=Path(work)/'frame.exr'
                r.filepath=str(path)
                fmt=r.image_settings
                fmt.file_format='OPEN_EXR'
                fmt.color_depth='32'
                fmt.color_mode='RGBA'
                fmt.exr_codec='ZIP'
                bpy.ops.render.render(scene=scene.name,write_still=True)
                linear=batch.read(path)
            remove_stop(mask)
            mask=None
            amount=s.ne_study_finish
            params=[v*amount for v in (k1,ca,ev,glow)]
            version=optics.develop(linear,*params)
            batch.write(scene,dest/(label+'-pupil.exr'),linear)
            batch.write(scene,dest/(label+'.png'),version)
            records.append(dict(reference=LIB[key],recipe=label,blades=blades,stop_mm=offset,
                                k1=params[0],dispersion=params[1],edge_ev=params[2],glow=params[3]))
            tiles.append(version)
        sheet=np.full((3*408+72,640,4),.009,np.float32)
        sheet[:,:,3]=1
        batch.caption(sheet,12,12,'NE LENS 08  /  50 MM  F2  /  CREATIVE STUDIES',.92,2)
        for i,(tile,item) in enumerate(zip(tiles,records)):
            y=40+i*408
            sheet[y:y+360]=tile[::-1]
            batch.caption(sheet,12,y+369,item['reference']['name'],.88,2)
            batch.caption(sheet,12,y+391,f"{item['recipe']}  /  {item['blades']} BLADES  /  STOP OFFSET {item['stop_mm']} MM",[1,.52,.12])
        batch.caption(sheet,12,len(sheet)-19,'INFINITE 3D HEAD SCAN / LEE PERRY-SMITH / CC BY 3.0 / VIA THREE.JS',.66)
        batch.write(scene,dest/'Studies.png',sheet[::-1])
        (dest/'complete.json').write_text(json.dumps(dict(
            credit=s.get('ne_credits'),calibrated=False,frame=s.frame_current,
            focus_m=1.124,gate_mm=36,lens_mm=50,f_number=2,samples=s.ne_study_samples,
            position=list(cam.location),studies=records),indent=2))
    finally:
        remove_stop(mask)
        if cam:
            bpy.data.objects.remove(cam,do_unlink=True)
        if data:
            bpy.data.cameras.remove(data)
        bpy.data.scenes.remove(scene)
    return dest


class NE_OT_pupil(bpy.types.Operator):
    bl_idname='ne.pupil'
    bl_label='Render three 50 mm studies'

    def execute(self,ctx):
        try:
            dest=render_studies(ctx)
        except (ValueError,RuntimeError,MemoryError,OSError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        self.report({'INFO'},str(dest))
        return {'FINISHED'}


def focal_length(distance,percent):
    """Reciprocal-distance interpolation, anchored to the two stage marks."""
    factor=(1/max(distance,.001)-1/1.86)/(1/.85-1/1.86)
    return 50*(1+percent*.01*max(0.,min(1.,factor)))


class NE_OT_breathe(bpy.types.Operator):
    bl_idname='ne.breathe'
    bl_label='Bake new breathing camera'
    bl_options={'REGISTER','UNDO'}

    def execute(self,ctx):
        s=ctx.scene
        src=s.ne_stage_camera
        if not src or src.name not in s.objects or src.data.dof.focus_object:
            self.report({'ERROR'},'Use the stage camera with numeric focus marks')
            return {'CANCELLED'}
        frame,sub=s.frame_current,s.frame_subframe
        values=[]
        try:
            for f in range(1,73):
                s.frame_set(f)
                evaluated=src.evaluated_get(ctx.evaluated_depsgraph_get())
                focus=evaluated.data.dof.focus_distance
                values.append((f,focus,focal_length(focus,s.ne_breath)))
        finally:
            s.frame_set(frame,subframe=sub)
        data=src.data.copy()
        data.animation_data_clear()
        cam=bpy.data.objects.new('NE • Breathing %+.1f pct'%s.ne_breath,data)
        cam.matrix_world=src.matrix_world.copy()
        s.collection.objects.link(cam)
        for f,focus,mm in values:
            data.dof.focus_distance=focus
            data.dof.keyframe_insert(data_path='focus_distance',frame=f)
            data.lens=mm
            data.keyframe_insert(data_path='lens',frame=f)
        cam['ne_breath_percent']=s.ne_breath
        s.camera=cam
        s.frame_set(frame,subframe=sub)
        if ctx.space_data and ctx.space_data.type=='VIEW_3D':
            ctx.space_data.camera=cam
            ctx.space_data.region_3d.view_perspective='CAMERA'
        return {'FINISHED'}
