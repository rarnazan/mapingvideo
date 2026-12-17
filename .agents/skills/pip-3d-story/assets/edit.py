"""Editorial in Blender 5.3. Source plate, optional piecewise retime, editable word strips, stereo master."""

from pathlib import Path
import bpy as b, json, os, sys

root = Path(__file__).resolve().parent
cfg = json.loads(Path(sys.argv[-1]).read_text())
out = Path(cfg["out"]).resolve()
out.parent.mkdir(exist_ok=True, parents=True)
b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
r = s.render
e = s.sequence_editor_create()
s.view_settings.view_transform = "Standard"
r.resolution_percentage = 100
F = r.fps = cfg.get("fps", 30)
W = r.resolution_x = cfg.get("width", 1080)
H = r.resolution_y = round(W * 16 / 9)
s.frame_start = 1
s.frame_end = N = cfg.get("frames", 1)
r.use_sequencer = True
r.use_file_extension = True
lan = cfg["language"]
font = b.data.fonts.load(
    str(root / "fonts" / ("NotoSansCJKsc-Bold.otf" if lan == "zh" else "Montserrat-ExtraBold.ttf"))
)
font.pack()


def word(
    i, t, x, y, size, begin, end, ch=4, animate=False, fill=(1, 1, 1, 1), border=0.067, tilt=0
):
    a = e.strips.new_effect(
        name=f"{i:03d}  {t}", type="TEXT", channel=ch, frame_start=begin, length=end - begin
    )
    a.text = t
    a.font = font
    a.font_size = size * W / 1080
    a.location = (x, y)
    a.anchor_x = "CENTER"
    a.anchor_y = "CENTER"
    a.use_outline = True
    a.outline_width = border
    a.outline_color = (0.018, 0.02, 0.06, 1)
    a.color = fill
    a.use_shadow = True
    a.shadow_offset = 0.064
    a.shadow_blur = 0.09
    a.shadow_color = (0, 0, 0.04, 0.72)
    a.shadow_angle = 4.91
    a.transform.rotation = tilt
    if animate and end - begin >= 4:
        for f, scale, dy in [
            (begin, 0.953, -0.003),
            (begin + 1, 1.032, 0.001),
            (min(begin + 3, end - 1), 1, 0),
        ]:
            a.font_size = scale * size * W / 1080
            a.keyframe_insert("font_size", frame=f)
            a.location[1] = y + dy
            a.keyframe_insert("location", frame=f)
    return a


if cfg.get("still"):
    a = e.strips.new_image("Portrait", str(Path(cfg["still"]).resolve()), 1, 1, fit_method="FIT")
    r.image_settings.file_format = "JPEG"
    r.image_settings.quality = 99
    for i, z in enumerate(cfg["title"]):
        word(
            i,
            z[0],
            z[1],
            z[2],
            z[3],
            1,
            2,
            i + 2,
            False,
            (1, 0.837, 0.079, 1) if z[4] else (1, 1, 1, 1),
            0.062,
        )
    r.filepath = str(out)
    b.ops.render.render(write_still=True)
else:
    clip = e.strips.new_movie(
        "Clean negative", str(Path(cfg["picture"]).resolve()), 1, 1, fit_method="FIT"
    )
    clip.color_saturation = 1.095
    clip.duration = N
    if cfg.get("map"):
        ret = e.strips.new_effect(
            name="Dialogue conform", type="SPEED", channel=2, frame_start=1, length=N, input1=clip
        )
        ret.speed_control = "FRAME_NUMBER"
        ret.use_frame_interpolate = False
        for pos, src in cfg["map"]:
            ret.speed_frame_number = src
            ret.keyframe_insert("speed_frame_number", frame=pos + 1)
        # Constant playback rate *between* dialogue anchors; the camera curves in the plate already ease.
        action = s.animation_data.action
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for curve in cb.fcurves:
                        if curve.data_path.endswith("speed_frame_number"):
                            for k in curve.keyframe_points:
                                k.interpolation = "LINEAR"
    if cfg.get("audio"):
        e.strips.new_sound("Mix", str(Path(cfg["audio"]).resolve()), 3, 1)
    for i, (t, aa, bb) in enumerate(cfg["cues"]):
        begin = max(1, round(aa * F) + 1)
        end = min(N + 1, round(bb * F) + 1)
        size = min(103, 1390 / max(1, len(t))) if lan == "en" else min(97, 778 / len(t))
        if begin < end:
            word(i, t, 0.498, 0.297, size, begin, end, 4 + i % 2, True)
    for i, (label, sec) in enumerate(cfg.get("marks", [])):
        s.timeline_markers.new(label, frame=round(sec * F) + 1)
    r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    ff = r.ffmpeg
    ff.format = "MPEG4"
    ff.codec = "H264"
    ff.constant_rate_factor = "CUSTOM"
    ff.custom_constant_rate_factor = 16
    ff.ffmpeg_preset = "REALTIME"
    ff.audio_codec = "AAC"
    ff.audio_bitrate = 224
    ff.audio_mixrate = 48000
    ff.audio_channels = "STEREO"
    r.filepath = str(out)
    if cfg.get("project"):
        b.context.preferences.filepaths.save_version = 0
        for ar in b.context.screen.areas:
            if ar.type == "VIEW_3D":
                ar.type = "SEQUENCE_EDITOR"
                ar.spaces.active.view_type = "SEQUENCER_PREVIEW"
        dest = str(Path(cfg["project"]).resolve())
        b.ops.wm.save_as_mainfile(filepath=dest, compress=True, relative_remap=True)
        r.filepath = "//export-" + lan + ".mp4"
        b.ops.wm.save_as_mainfile(filepath=dest, compress=True, relative_remap=False)
        r.filepath = str(out)
    if not cfg.get("save_only"):
        b.ops.render.render(animation=True)
