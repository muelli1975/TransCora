"""Compare a real photo and video batch from two verified Windows packages."""
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
import json
import io
import struct
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import monotonic, sleep
import traceback
import zipfile

from PIL import Image, ImageCms

sys.path.insert(0, str(Path("checks/tests").resolve()))
from packaged_modules import load_shipped


def digest(path):
    with path.open("rb") as source:
        import hashlib
        return hashlib.file_digest(source, "sha256").hexdigest()


def media(tool, *args):
    return subprocess.check_output([str(tool), "-v", "error", *map(str,args)], timeout=45)


def fixtures(folder, ffmpeg):
    folder.mkdir()
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    for i in (1,2):
        image = Image.new("RGB",(320,180),(20*i,40,170))
        image.paste((225,130,30*i),(40,24,170,151))
        exif = Image.Exif()
        exif[315] = "TransCora QA"
        image.save(folder/f"Foto ä {i}.jpg",quality=98,exif=exif,icc_profile=profile)
    # Non-musical impulses in separate channels at frame boundaries 6 and 18.
    impulses=bytearray(48000*4)
    for channel,index in enumerate((12000,36000)):
        struct.pack_into("<h",impulses,index*4+channel*2,28500)
    pcm_path=folder/"markers.pcm"
    pcm_path.write_bytes(impulses)
    media(ffmpeg,"-nostdin","-f","lavfi","-i","testsrc2=s=320x90:r=24:d=1",
          "-f","s16le","-ar","48000","-ac","2","-i",pcm_path,"-c:v","libx264","-preset","ultrafast",
          "-pix_fmt","yuv420p","-c:a","aac",folder/"Film ä 1 Full-SBS.mp4")
    shutil.copyfile(folder/"Film ä 1 Full-SBS.mp4",folder/"Film ä 2 Full-SBS.mp4")
    for ext in ("jpg","mp4"):
        (folder/("Z-defekt."+ext)).write_bytes(b"invalid QA input")


def output_record(path, tools):
    if path.suffix.lower() in {".jpg",".jpeg"}:
        with Image.open(path) as image:
            assert image.format=="JPEG" and image.size==(320,180)
            assert image.getexif().get(315)=="TransCora QA" and image.info.get("icc_profile")
            profile=image.info["icc_profile"]
            parsed=ImageCms.ImageCmsProfile(io.BytesIO(profile)).profile
            assert parsed.xcolor_space.strip()=="RGB"
            stamp=struct.unpack(">6H",profile[24:36])
            print("PROFILE HEADER",stamp,profile[:40].hex(),flush=True)
            created=datetime(*stamp,tzinfo=timezone.utc)
            assert abs((datetime.now(timezone.utc)-created).total_seconds())<600,created
            return dict(name=path.name,size=image.size,artist=image.getexif()[315],
                        icc=profile.hex(),
                        pixels=sha256(image.convert("RGB").tobytes()).hexdigest())
    assert path.suffix.lower()==".mp4"
    probe=json.loads(media(tools.ffprobe,"-count_frames","-of","json","-show_streams",path))
    video, = [s for s in probe["streams"] if s["codec_type"]=="video"]
    audio, = [s for s in probe["streams"] if s["codec_type"]=="audio"]
    data=media(tools.ffmpeg,"-i",path,"-map","0:v:0","-fps_mode","passthrough","-f","rawvideo","-pix_fmt","rgb24","-")
    pcm=media(tools.ffmpeg,"-i",path,"-map","0:a:0","-f","s16le","-")
    frame_size=video["width"]*video["height"]*3
    assert data and pcm and len(data)%frame_size==0 and len(pcm)%(audio["channels"]*2)==0
    frames=len(data)//frame_size
    assert frames==int(video["nb_read_frames"]), (frames,video)
    samples=len(pcm)//(audio["channels"]*2)
    print("DECODED",ascii(path.name),frames,video["avg_frame_rate"],video.get("duration"),
          samples,audio["channels"],audio["sample_rate"],audio.get("duration"),flush=True)
    assert video["codec_name"]=="h264" and audio["codec_name"]=="aac"
    aac=media(tools.ffmpeg,"-i",path,"-map","0:a:0","-c:a","copy","-f","adts","-")
    frame_data=json.loads(media(tools.ffprobe,"-select_streams","v:0","-show_frames",
                                "-show_entries","frame=best_effort_timestamp_time","-of","json",path))
    pts=[float(f["best_effort_timestamp_time"]) for f in frame_data["frames"]]
    assert len(pts)==frames and audio["channels"]==2 and audio["sample_rate"]=="48000"
    peaks=[]
    for ch in range(2):
        levels=memoryview(pcm).cast("h")[ch::2]
        peak=max(range(samples),key=lambda i:abs(levels[i]))
        assert abs(levels[peak])>1000
        peaks.append(peak)
    delta=[round(1000*(float(audio["start_time"])+p/48000-pts[f]),3)
           for p,f in zip(peaks,(6,18))]
    print("SYNC MS",ascii(path.name),peaks,pts[0],pts[6],pts[18],audio["start_time"],delta,flush=True)
    return dict(name=path.name,frames=frames,samples=samples,peaks=peaks,delta=delta,
                aac=sha256(aac).hexdigest(),video={k:video.get(k) for k in
                ("codec_name","width","height","avg_frame_rate","color_range","color_space","color_transfer","color_primaries","sample_aspect_ratio")},
                audio=[audio["codec_name"],audio["channels"],audio["sample_rate"]],
                pixels=sha256(data).hexdigest(),pcm=sha256(pcm).hexdigest())


def compare(label, exe, folder):
    import tkinter as tk
    load_shipped(exe)
    from transcora.core.model import app_root
    from transcora.core.toolchain import Toolchain
    from transcora.gui.window import Window
    tools = Toolchain.find()
    assert app_root()==exe.parent
    assert all(Path(p).resolve().is_relative_to(exe.parent) for p in (tools.ffmpeg,tools.ffprobe))
    if label=="previous":
        fixtures(folder,tools.ffmpeg)
    original=output_record(folder/"Film ä 1 Full-SBS.mp4", tools)
    assert original["frames"]==24 and original["samples"]>=48000
    errors = []
    root=tk.Tk()
    root.report_callback_exception=lambda *e: errors.append("".join(traceback.format_exception(*e)))
    window=Window(root)
    root.update()
    results={}
    def wait(test):
        end=monotonic()+75
        while True:
            root.update()
            assert not errors, errors
            if test():
                return
            assert monotonic()<end, [(j.status,j.detail) for j in panel.jobs]
            sleep(.01)

    try:
        for kind,tab,panel,ext in [("photos",window.image_tab,window.images,"jpg"),
                                   ("videos",window.video_tab,window,"mp4")]:
            window.notebook.select(tab)
            root.update()
            output=exe.parent/"QA output"/kind
            (panel.output if kind=="photos" else panel.output_var).set(str(output))
            root.update()
            inputs=sorted(folder.glob("*."+ext))
            assert len(inputs)==3
            panel.add_paths(inputs)
            root.update()
            assert len(panel.jobs)==3
            defaults=asdict(panel.defaults)
            if kind=="videos":
                for job in panel.jobs:
                    job.options.layout="full_sbs"
            # Pause as soon as the first file is committed, cancel the rest,
            # and resume only unfinished files. The third source is invalid.
            panel.start_button.invoke()
            assert panel.busy and panel.processing
            panel.start_button.invoke()
            assert panel.pause.requested.is_set()
            wait(lambda: panel.pause.paused or not panel.busy)
            print("PAUSE",label,kind,[(j.status,j.detail[:120]) for j in panel.jobs],flush=True)
            assert panel.pause.paused
            wait(lambda: panel.jobs[0].status=="completed")
            first, = panel.jobs[0].result.outputs
            preserved=digest(first)
            panel.abort_button.invoke()
            wait(lambda: not panel.busy)
            states=[j.status for j in panel.jobs]
            print("CANCEL",label,kind,states,flush=True)
            assert states==["completed","cancelled","blocked"],states
            assert digest(first)==preserved and panel.jobs[1].result is None
            panel.start_button.invoke()
            wait(lambda: not panel.busy)
            states=[j.status for j in panel.jobs]
            assert states==["completed","completed","blocked"],[(j.status,j.detail) for j in panel.jobs]
            assert digest(first)==preserved
            files=[Path(j.result.outputs[0]) for j in panel.jobs[:2]]
            assert files[0]==first and all(p.parent==output for p in files)
            assert {p for p in output.rglob("*") if p.suffix.lower() in {".jpg",".jpeg",".mp4"}}==set(files)
            results[kind]=dict(defaults=defaults,status=states,files=[output_record(p,tools) for p in files])
            print("OUTPUT",label,kind,json.dumps(results[kind] if kind=="videos" else
                  [{k:v for k,v in row.items() if k!="icc"} for row in results[kind]["files"]]),flush=True)
        assert window.save_session()
        assert not errors, errors
    finally:
        root.destroy()
    for kind, filename in (("photos","image-settings.json"),("videos","settings.json")):
        settings=json.loads((exe.parent/filename).read_text(encoding="utf-8"))
        assert Path(settings.pop("output_folder"))==exe.parent/"QA output"/kind
        # No file picker ran. Each installation must retain its own initial directory.
        assert Path(settings.pop("input_folder"))==exe.parent
        assert settings["defaults"]==results[kind]["defaults"]
        results[kind]["settings"]=settings
    for item in results["videos"]["files"]:
        assert item["aac"]==original["aac"], "stream copy changed the AAC payload"
        # The intermediate MKV uses millisecond ticks. Compare presentation
        # times to actual video frames rather than counting padded AAC samples.
        assert all(abs(a-b)<=2 for a,b in zip(item["delta"],original["delta"])),(item["delta"],original["delta"])
    Path(label+".json").write_text(json.dumps(results),encoding="utf-8")


def run():
    assert __debug__ and not os.getenv("GH_TOKEN")
    if len(sys.argv)==4:
        compare(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]))
        return
    spec=json.loads(Path("inventory-spec.json").read_text(encoding="utf-8"))
    assert spec["app"]=="TransCora" and spec["platform"]=="Windows_x64"
    source=Path("test inputs").resolve()
    for label in ("previous","candidate"):
        row=spec[label]
        (filename, expected),=row["files"]
        assert digest(Path(filename))==expected
        with zipfile.ZipFile(filename) as archive:
            archive.extractall(label)
        exe=Path(label,"TransCora","TransCora.exe").resolve()
        before=digest(exe)
        if label=="candidate":
            assert row["exe_sha256"]==before
        print("VERIFIED",label,row["commit"],expected,before,flush=True)
        subprocess.run([sys.executable,"-I","-B","-u",__file__,label,exe,source],check=True,timeout=260)
        assert digest(exe)==before
    previous,candidate=[json.loads(Path(name+".json").read_text(encoding="utf-8"))
                        for name in ("previous","candidate")]
    for old,new in zip(previous["photos"]["files"],candidate["photos"]["files"],strict=True):
        a,b=(bytes.fromhex(row.pop("icc")) for row in (old,new))
        offsets=[i for i,(u,v) in enumerate(zip(a,b,strict=True)) if u!=v]
        print("ICC DIFFERENCES",offsets,struct.unpack(">6H",a[24:36]),struct.unpack(">6H",b[24:36]),flush=True)
        # Pillow constructs the output sRGB profile independently on each run.
        # Only the validated dateTimeNumber may differ, including its seconds.
        assert a[:24]==b[:24] and a[36:]==b[36:]
    for kind in ("photos","videos"):
        for key,value in previous[kind].items():
            assert value==candidate[kind][key], (kind,key,value,candidate[kind][key])
        print("BATCH MATCH",kind,flush=True)
    for item in candidate["videos"]["files"]:
        assert item["frames"]==24 and item["samples"]>=48000 and item["audio"][1:]==[2,"48000"],item


if __name__=="__main__":
    run()
