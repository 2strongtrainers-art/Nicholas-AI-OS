"""Optional motion/evidence mode for the existing AI OS video renderer.

No model calls, no purchased media, no social publishing. Source screens are
captured separately from the owner's allowlisted public website.
"""
import array
import hashlib
import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W,H,FPS=1080,1920,30
GOLD='#D4B47A'; WHITE='#F5F2EC'; MUTED='#B9BEC7'; EDGE='#34383E'
FONT=Path('/usr/share/fonts/truetype/dejavu')
FONTS={}

def font(size,bold=False):
    key=(size,bold)
    if key not in FONTS:
        FONTS[key]=ImageFont.truetype(str(FONT/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')),size)
    return FONTS[key]

def validate(job):
    from ai_with_nick_guard import check_job
    check_job(job)
    if job.get('automatic_publish') is not False or job.get('allow_paid_media') is not False:
        raise ValueError('Evidence mode requires private output and no paid-media calls')
    name=job.get('output_filename','')
    if Path(name).name!=name or not name.endswith('.mp4'):
        raise ValueError('Output must be a plain .mp4 filename')
    story=job.get('story_type','website_audit_v1')
    if story=='illustrated_workflow_v1':
        from illustrated_evidence import validate as validate_illustration
        return validate_illustration(job)
    if story!='website_audit_v1':
        raise ValueError('Unsupported evidence story type')
    kinds=['hook','weight','screen','labels','recap','cta']
    if [x.get('kind') for x in job['scenes']]!=kinds:
        raise ValueError('Expected the six reviewed evidence scene types')
    duration=sum(float(x['seconds']) for x in job['scenes'])
    if not 20<=duration<=60:
        raise ValueError('Evidence reels must be 20 to 60 seconds')
    for s in job['scenes']:
        if len(s['headline'])>80 or len(s['body'])>140:
            raise ValueError('Text exceeds the reviewed mobile layout budget')
    e=job['evidence']
    if not 0<e['after_image_bytes']<e['before_image_bytes']<20000000:
        raise ValueError('Invalid byte comparison')
    if job.get('capture',{}).get('target')!='trivalley-local-application':
        raise ValueError('Unsupported capture target')
    return duration

def bg():
    y=np.linspace(0,1,H)[:,None,None]
    top=np.array([19,23,29])[None,None,:]
    bottom=np.array([7,10,14])[None,None,:]
    rgb=np.broadcast_to(top*(1-y)+bottom*y,(H,W,3)).astype(np.uint8).copy()
    im=Image.fromarray(rgb)
    d=ImageDraw.Draw(im)
    for x in range(90,W,90):d.line((x,170,x,H-180),fill=(27,31,37))
    for z in range(210,H-180,90):d.line((70,z,W-70,z),fill=(25,29,34))
    return im

BACKGROUND=bg()

def lines(draw,text,size,width,bold=True):
    words=text.split();result=[];line=''
    for word in words:
        trial=(line+' '+word).strip()
        if draw.textlength(trial,font=font(size,bold))>width and line:
            result.append(line);line=word
        else:line=trial
    if line:result.append(line)
    return result

def text(draw,copy,xy,size=72,color=WHITE,width=900,bold=True,gap=10):
    x,y=xy
    for line in lines(draw,copy,size,width,bold):
        draw.text((x,y),line,font=font(size,bold),fill=color,stroke_width=0)
        y+=size+gap
    return y

def pill(draw,copy,box,color=GOLD):
    draw.rounded_rectangle(box,radius=22,fill='#191D22',outline=EDGE,width=2)
    text(draw,copy,(box[0]+24,box[1]+22),34,color,box[2]-box[0]-48)

def scene_at(job,t):
    start=0
    for i,s in enumerate(job['scenes']):
        if t<start+s['seconds'] or i==len(job['scenes'])-1:return i,s,t-start,start
        start+=s['seconds']

def frame(job,t):
    if job.get('story_type')=='illustrated_workflow_v1':
        from illustrated_evidence import frame as illustrated_frame
        return illustrated_frame(job,t)
    im=BACKGROUND.copy();d=ImageDraw.Draw(im)
    i,s,u,start=scene_at(job,t);enter=1-math.exp(-u*8);shift=int(26*(1-enter))
    text(d,job['brand'],(88,92),30,GOLD,900)
    d.line((88,158,992,158),fill=EDGE,width=2)
    d.line((88,158,88+int(904*min(1,t/sum(x["seconds"] for x in job["scenes"]))),158),fill=GOLD,width=4)
    k=s['kind'];y=236+shift
    if k=='hook':
        text(d,'Looks good.',(88,y),104,WHITE)
        text(d,'Works well?',(88,y+130),104,GOLD)
        text(d,s['body'],(90,562),44,MUTED,875,False,10)
        for j,(a,b) in enumerate([('01','Image weight'),('02','Control names'),('03','The next step')]):
            x=90;y2=850+j*184;grow=min(1,max(0,(u-.4-j*.25)*3))
            d.rounded_rectangle((x,y2,x+900,y2+142),radius=24,fill='#191D22',outline=EDGE,width=2)
            text(d,a,(x+28,y2+38),42,GOLD)
            text(d,b,(x+142,y2+38),42,WHITE,700)
            d.rectangle((x,y2+138,x+int(900*grow),y2+142),fill=GOLD)
    elif k=='weight':
        text(d,s['headline'],(88,y),84,WHITE,880)
        old=job['evidence']['before_image_bytes'];new=job['evidence']['after_image_bytes']
        reduced=100*(1-new/old)
        text(d,'BEFORE',(90,590),30,MUTED)
        text(d,f'{old/1000000:.2f} MB',(88,642),108,WHITE)
        text(d,'AFTER',(90,1030),30,GOLD)
        text(d,f'{new/1000:.0f} KB',(88,1082),108,GOLD)
        d.rounded_rectangle((90,815,990,895),radius=16,fill='#805E35')
        growth=min(1,max(0,(u-1.2)/1.2));bar=int(900*(1-growth*(1-new/old)))
        d.rounded_rectangle((90,1260,90+max(34,bar),1340),radius=16,fill=GOLD)
        text(d,f'{reduced:.0f}% less image data',(90,1440),55,GOLD,900)
        text(d,'Image bytes only. Page-speed uplift not measured.',(90,1532),30,MUTED,890,False)
    elif k=='screen':
        text(d,s['headline'],(88,y),78,WHITE,900)
        text(d,s['body'],(90,419),34,MUTED,890,False)
        d.rounded_rectangle((180,480,900,1740),radius=55,fill='#030406',outline='#5C5140',width=3)
        # FFmpeg overlays the true captured screen inside this shell.
    elif k=='labels':
        text(d,s['headline'],(88,y),82,WHITE,890)
        text(d,s['body'],(90,500),42,MUTED,860,False)
        for j,(visible,label) in enumerate([('Ask Nick','Uses its visible text'),('Shopping cart','Previously unnamed'),('Open training app','Name matches its label')]):
            top=810+j*224
            d.rounded_rectangle((90,top,990,top+182),radius=22,fill='#191D22',outline=EDGE,width=2)
            text(d,visible,(118,top+24),47,GOLD,835)
            text(d,label,(118,top+103),33,MUTED,835,False)
    elif k=='recap':
        text(d,s['headline'],(88,y),88,WHITE,890)
        for j,(main,sub) in enumerate([('Image weight','Serve the size you need.'),('Control names','Use the visible words.'),('The next step','Take people to the form.')]):
            top=630+j*292
            d.ellipse((90,top+18,140,top+68),outline=GOLD,width=4)
            if u>j*.35:
                d.line((102,top+44,113,top+55,132,top+29),fill=GOLD,width=5)
            text(d,main,(180,top),59,WHITE,770)
            text(d,sub,(180,top+98),39,MUTED,770,False)
    else:
        text(d,s['headline'],(88,350+shift),90,WHITE,880,True,20)
        d.line((90,1000,990,1000),fill=GOLD,width=4)
        text(d,'CHECK → FIX → VERIFY',(90,1070),43,GOLD,900)
        text(d,'A real case from TriValley.fit',(90,1225),42,MUTED,875,False)
        text(d,'No ranking or sales uplift claimed.',(90,1330),32,MUTED,875,False)
    text(d,job['case_label'],(88,1814),26,MUTED,910,False)
    return im

def soundtrack(seconds,path,cut_times=None):
    rate=48000;t=np.arange(int(seconds*rate))/rate
    sound=np.zeros_like(t);rng=np.random.default_rng(411)
    # Original four-chord ambient bed, with subdued plucked accents and edit taps.
    chords=[(110,164.814,220),(87.307,130.813,174.614),(130.813,195.998,261.626),(97.999,146.832,195.998)]
    for idx,c in enumerate(chords):
        local=t-idx*8;env=np.clip(local/.8,0,1)*np.clip((8.5-local)/1.3,0,1)
        for f in c:sound+=.035*env*(np.sin(2*np.pi*f*t)+.22*np.sin(2*np.pi*f*2*t))
    for idx,when in enumerate(np.arange(.65,seconds,1.25)):
        q=t-when;env=np.where(q>=0,np.exp(-np.maximum(q,0)*7),0)
        f=[440,523.251,587.33,659.255,392,523.251][idx%6]
        sound+=.026*env*np.sin(2*np.pi*f*q)
    for when in (cut_times if cut_times is not None else [3.5,10,18,23,27.5]):
        q=t-when;env=np.exp(-np.maximum(q,0)*65)*(q>=0)
        sound+=.035*env*rng.normal(0,1,len(t))
    sound*=np.minimum(1,t/.5)*np.minimum(1,np.maximum(0,seconds-t)/1.3)
    pcm=np.clip(np.column_stack([sound,sound*.98]),-1,1)
    with wave.open(str(path),'wb') as f:
        f.setnchannels(2);f.setsampwidth(2);f.setframerate(rate);f.writeframes((pcm*32767).astype('<i2').tobytes())

def cmd(args):
    subprocess.run([str(x) for x in args],check=True,stdout=subprocess.DEVNULL)

def render(job,job_path):
    duration = validate(job)
    out = Path('output')
    illustrated = job.get('story_type') == 'illustrated_workflow_v1'
    if illustrated:
        from ai_with_nick_guard import check_job
        from ai_with_nick_delivery import verify_delivery
        evidence = check_job(job)
        if out.is_symlink() or (out.exists() and any(out.iterdir())):
            raise ValueError('Illustrated jobs require an empty dedicated output directory')
    out.mkdir(exist_ok=True)
    work=out/('evidence-'+Path(job_path).stem)
    work.mkdir(exist_ok=True)
    if illustrated:
        capture={'performed':False,'reason':'Offline illustration; no website or provider API access','formSubmitted':False,'hasPrivateData':False}
    else:
        capture=json.loads((work/'capture.json').read_text())
        if capture.get('formSubmitted') or capture.get('hasPrivateData'):
            raise ValueError('Unapproved capture')
        src=work/capture['clip']
        if src.parent!=work or not src.is_file():raise ValueError('Invalid capture path')
    base=work/'motion.mp4';audio=work/'original-score.wav';final=out/job['output_filename']
    proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',str(base)],stdin=subprocess.PIPE)
    try:
        for n in range(round(duration*FPS)):proc.stdin.write(frame(job,n/FPS).tobytes())
    finally:proc.stdin.close()
    if proc.wait()!=0:raise RuntimeError('Motion render failed')
    cuts = None
    if illustrated and job['evidence']['kind'] == 'local_public_job_allowlist_fixture':
        cuts = np.cumsum([s['seconds'] for s in job['scenes'][:-1]])
    soundtrack(duration,audio,cuts)
    if illustrated:
        cmd(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',base,'-i',audio,'-map','0:v','-map','1:a','-af','loudnorm=I=-18:TP=-1.5:LRA=9','-t',str(duration),'-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',final])
    else:
        screen_start=sum(s['seconds'] for s in job['scenes'][:2])
        screen_end=screen_start+job['scenes'][2]['seconds']
        filt=f"[1:v]scale=684:1216,setsar=1,tpad=stop_mode=clone:stop_duration=1,setpts=PTS-STARTPTS+{screen_start}/TB[screen];[0:v][screen]overlay=198:500:enable='between(t,{screen_start},{screen_end-1/FPS})':eof_action=pass[v];[2:a]loudnorm=I=-18:TP=-1.5:LRA=9[a]"
        cmd(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',base,'-ss',str(capture['trimStartSeconds']),'-t','7.2','-i',src,'-i',audio,'-filter_complex',filt,'-map','[v]','-map','[a]','-t',str(duration),'-r',str(FPS),'-c:v','libx264','-threads','2','-preset','medium','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',final])
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(final)],text=True))
    v=next(s for s in probe['streams'] if s['codec_type']=='video');a=next(s for s in probe['streams'] if s['codec_type']=='audio')
    if (v['width'],v['height'],v['codec_name'],a['codec_name'])!=(W,H,'h264','aac'):raise RuntimeError('Output format QA failed')
    if abs(float(probe['format']['duration'])-duration)>.15:raise RuntimeError('Duration QA failed')
    cmd(['ffmpeg','-hide_banner','-loglevel','error','-xerror','-i',final,'-map','0:v','-map','0:a','-f','null','-'])
    poster=out/(final.stem+'_Cover.png');frame(job,1 if illustrated else 6).save(poster)
    # Contact sheet is an internal QA artifact, not customer footage.
    sheet=Image.new('RGB',(1080,1280),'#080B10')
    sample_times=[1,6,13,20,25,30]
    for i,t in enumerate(sample_times):
        decoded=work/f'qa-{i}.png'
        cmd(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(min(t,duration-.1)),'-i',final,'-frames:v','1',decoded])
        with Image.open(decoded) as actual:
            sheet.paste(actual.resize((360,640)),((i%3)*360,(i//3)*640))
    sheet.save(work/'contact-sheet.png')
    from ai_with_nick_delivery import srt_bytes
    subtitles = final.with_suffix('.srt')
    subtitles.write_bytes(srt_bytes(job['scenes']))
    receipt={'workflow_id':job['workflow_id'],'visual_mode':job['visual_mode'],'story_type':job.get('story_type','website_audit_v1'),'automatic_publish':False,'paid_media_calls':0,'render':{'output':str(final),'width':W,'height':H,'fps':FPS,'duration_seconds':float(probe['format']['duration']),'has_video':True,'has_audio':True,'narration':False,'audio':'Original synthesized score and edit cues'},'qa':'passed','capture':capture,'sha256':hashlib.sha256(final.read_bytes()).hexdigest(),'cover_sha256':hashlib.sha256(poster.read_bytes()).hexdigest(),'source':evidence['sources'] if illustrated else job['evidence']['source_url'],'limitations':['Not yet viewed on a physical iPhone.','No social account or public post created.','Automated media checks do not replace editorial review.']}
    if illustrated:
        receipt.update(evidence=evidence, allow_paid_media=False,
                       srt_sha256=hashlib.sha256(subtitles.read_bytes()).hexdigest(),
                       contact_sheet_sha256=hashlib.sha256((work/'contact-sheet.png').read_bytes()).hexdigest())
    receipt['cloud']={k:__import__('os').environ.get(k) for k in ['GITHUB_SHA','GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT','GITHUB_WORKFLOW']}
    (out/(final.stem+'.manifest.json')).write_text(json.dumps(receipt,indent=2))
    if illustrated:
        verify_delivery(job_path, out)
    print('Evidence QA passed. Publication off. Paid media off.')
    return receipt
