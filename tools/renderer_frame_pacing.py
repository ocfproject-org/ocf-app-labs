#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reproducible renderer-only changes, replayed after the reviewed kit adapters."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Unexpected renderer marker: " + old[:100])
    return text.replace(old, new)

def paths(text):
    text = replace(text,
        "let last=0,lastPaint=0,page='view',fade,noticeTimer,paintKey,canMove=false;",
        "let last=0,nextPaint=0,page='view',fade,noticeTimer,paintKey,canMove=false;\n  let lastHost=null,correction=0,vsyncMs=1000/60;")
    text = replace(text,
        "const dt=external||cfg.loop?seconds:min(seconds,max(0,cfg.duration-elapsed));",
        """let dt=external||cfg.loop?seconds:min(seconds,max(0,cfg.duration-elapsed));
    // Routine host snapshots discipline the visual clock gradually. The
    // camera never moves backwards to catch up with a late bridge reply.
    if(external&&correction){
      const adjustment=clamp(correction,-dt*.15,dt*.15);
      dt+=adjustment;correction-=adjustment;
    }""")
    text = replace(text,
        """    const swap=mode!==key||!external||!!playing!==running;
    external=true;mode=slot=key;elapsed=seconds;last=0;
    running=!!playing;dirty=true;
    const v=view();
    meters=cfg.reduced?0:elapsed*v.speed;
    wind=cfg.reduced?0:elapsed*v.flow;
    if(swap)refresh();else progress();""",
        """    const old=view(),wasExternal=external,wasRunning=running,oldSlot=slot;
    const swap=mode!==key||!external||!!playing!==running;
    external=true;mode=slot=key;running=!!playing;
    const v=view(),error=seconds-elapsed;
    const sameMotion=old.id===v.id&&old.speed===v.speed&&old.flow===v.flow;
    // Native host owns the clock, but its 200 ms snapshots (and occasional
    // duplicate polls) are not animation frames. Re-anchor on actual seek,
    // pause, resume or changed motion recipe; otherwise preserve RAF phase.
    if(wasExternal&&wasRunning&&running&&!cfg.reduced&&sameMotion&&
        lastHost!==null&&seconds===lastHost){
      if(oldSlot!==key){dirty=true;refresh();}
      progress();return;
    }
    if(wasExternal&&wasRunning&&running&&!cfg.reduced&&sameMotion&&
        lastHost!==null&&seconds>lastHost&&Math.abs(error)<=.45){
      correction=error;
      if(oldSlot!==key){dirty=true;refresh();}
    }else{
      elapsed=seconds;last=0;nextPaint=0;correction=0;dirty=true;
      meters=cfg.reduced?0:elapsed*v.speed;
      wind=cfg.reduced?0:elapsed*v.flow;
      if(swap)refresh();
    }
    lastHost=seconds;
    progress();""")
    text = replace(text,
        """      if(dirty||(running&&canMove&&!cfg.reduced&&now-lastPaint>=(cfg.resolution==='eco'?49:32))){
        draw();lastPaint=now;
      }""",
        """      // Deadline-based cadence avoids threshold rounding at 60/90/120 Hz
      // and does not consume or restart the moving-frame schedule on sync.
      // Quantize to a consistent display-vsync divisor: a 90 Hz display
      // should submit every other vsync (45 Hz), not alternate 11/22 ms.
      const raw=delta*1000;
      if(raw>=5&&raw<=20){
        const supported=[1000/60,1000/72,1000/90,1000/120,1000/144];
        const nearest=supported.reduce((best,v)=>Math.abs(v-raw)<Math.abs(best-raw)?v:best);
        if(Math.abs(nearest-raw)<1)vsyncMs=nearest;
      }
      const target=cfg.resolution==='eco'?1000/30:1000/60;
      const period=vsyncMs*Math.max(1,Math.ceil((target-.5)/vsyncMs));
      const moving=running&&canMove&&!cfg.reduced;
      if(!nextPaint)nextPaint=now;
      const due=moving&&now+.5>=nextPaint;
      if(dirty||due){
        draw();
        if(due||!moving)nextPaint=now+period;
      }
      if(!moving)nextPaint=0;""")
    # Preserve deadline phase instead of making elapsed paint latency part of every interval.
    text = replace(text, "if(due||!moving)nextPaint=now+period;",
        "if(due)nextPaint+=period*Math.max(1,Math.floor((now+.5-nextPaint)/period)+1);")
    text = replace(text,
        "document.addEventListener('visibilitychange',()=>{last=0;dirty=true;});",
        "document.addEventListener('visibilitychange',()=>{last=0;nextPaint=0;dirty=true;});")
    # Re-applying saved host settings should not stop the active transport or
    # reset the cumulative time. Native sync supplies the authoritative seek.
    text = replace(text,
        "const next=validated(source);cfg=next;size();choose(cfg.last);seek(0);",
        """const next=validated(source);cfg=next;size();
    if(external){lastHost=null;correction=0;dirty=true;refresh();}
    else{choose(cfg.last);seek(0);}""")
    # Conservative, camera-space clip rejection. Preserve the exact authored
    # vertex arrays, ordering, shader math and framebuffer size, including
    # mist/transparent layers. Skip only chunks provably outside the frustum.
    text = replace(text,
        "return {vao,count:arr.length/12};",
        """const ranges=[];
     // Each chunk starts/ends on a triangle, keeping all primitives intact.
     // Wrap origins vary by primitive; local-Z bounds plus origin range
     // conservatively cover every wrapped vertex. Uncertain seams draw all.
     if(cave)for(let start=0;start<arr.length;start+=12*3*128){
       const end=min(arr.length,start+12*3*128);
       const bounds=[Infinity,-Infinity,Infinity,-Infinity,Infinity,-Infinity,Infinity,-Infinity];
       for(let i=start;i<end;i+=12){
         const x=arr[i],y=arr[i+1],origin=arr[i+7],z=arr[i+2]-origin;
         bounds[0]=min(bounds[0],x);bounds[1]=max(bounds[1],x);
         bounds[2]=min(bounds[2],y);bounds[3]=max(bounds[3],y);
         bounds[4]=min(bounds[4],z);bounds[5]=max(bounds[5],z);
         bounds[6]=min(bounds[6],origin);bounds[7]=max(bounds[7],origin);
       }
       ranges.push({first:start/12,count:(end-start)/12,bounds});
     }
     return {vao,count:arr.length/12,ranges};""")
    text = replace(text,
        """   gl.bindVertexArray(vao);gl.drawArrays(gl.TRIANGLES,0,count);
   });""",
        """   gl.bindVertexArray(vao);
     if(!cave){gl.drawArrays(gl.TRIANGLES,0,count);return;}
     // Prepare the same camera matrix as the vertex shader, in CPU doubles.
     const cy=cos(args.yaw),sy=sin(args.yaw),cp=cos(args.pitch),sp=sin(args.pitch);
     const wrapZ=v=>((v-z+9)%64+64)%64-9;
     function outside(b){
       const lo=wrapZ(b[6]),hi=wrapZ(b[7]);
       if(hi<lo||b[7]-b[6]>=64||lo< -8.999||hi>54.999)return false;
       // Cover the authored vertex sway (.032 m), veil motion (.063 m),
       // float rounding and the near/far planes with conservative margins.
       const x0=b[0]-args.camX-.04,x1=b[1]-args.camX+.04;
       const y0=b[2]-args.camH-.001,y1=b[3]-args.camH+.001;
       const z0=b[4]+lo-.07,z1=b[5]+hi+.07;
       let mask=63;
       for(const x of [x0,x1])for(const y of [y0,y1])for(const zz of [z0,z1]){
         const xx=cy*x-sy*zz,pz=sy*x+cy*zz,yy=cp*y-sp*pz,w=sp*y+cp*pz;
         const nx=xx*args.fov/args.aspect,ny=yy*args.fov;
         // Clip coordinates are (nx,ny,w*1.002-.1,w).
         mask&=(nx< -w-.002?1:0)|(nx>w+.002?2:0)|(ny< -w-.002?4:0)|
           (ny>w+.002?8:0)|(w<.048?16:0)|(w>50.5?32:0);
         if(!mask)return false;
       }
       return mask!==0;
     }
     let first=-1,end=0;
     function flushRange(){if(first>=0)gl.drawArrays(gl.TRIANGLES,first,end-first);first=-1;}
     // Adjacent visible chunks remain one draw, preserving layer order.
     for(const r of ranges){
       if(outside(r.bounds)){flushRange();continue;}
       if(first<0)first=r.first;
       end=r.first+r.count;
     }
     flushRange();
   });""")
    text = replace(text, "batch.forEach(({vao,count},i)=>{", "batch.forEach(({vao,count,ranges},i)=>{")
    return text

def stillwater(text):
    text = replace(text,
        "const original=i%9===0?gold:i%4===0?pearl:i%3===0?cyan:blue;\n    const side=tintColor(original);",
        "const original=i%9===0?gold:i%4===0?pearl:i%3===0?cyan:blue;\n    const side=tintColor(original),goldTint=tintColor(gold),pearlTint=tintColor(pearl);")
    text = replace(text,
        "function path(u){\n      let y,r;",
        "function path(u,out){\n      let y,r;")
    text = replace(text,
        "return xyz(base,r*cos(theta),y,r*sin(theta)-.011*pow(1-u,12));",
        """const x=r*cos(theta),z=r*sin(theta)-.011*pow(1-u,12);
      const a=frame.leftBody,b=frame.upBody,c=frame.frontBody;
      out[0]=base[0]+x*a[0]+y*b[0]+z*c[0];
      out[1]=base[1]+x*a[1]+y*b[1]+z*c[1];
      out[2]=base[2]+x*a[2]+y*b[2]+z*c[2];
      return out;""")
    text = replace(text,
        """    let p=path(0);
    for(let j=1;j<=steps;j++){
      const u=.9*j/steps,q=path(u),end=min(u,.9-u);""",
        """    let p=path(0,[0,0,0]),q=[0,0,0];
    for(let j=1;j<=steps;j++){
      const u=.9*j/steps,end=min(u,.9-u);
      path(u,q);""")
    text = replace(text,
        """      const front=dot(sub(q,base),eye);
      line(p,q,end<.08?tintColor(gold):side,alpha*(front>.4?.34:1)*(.33+.67*min(1,end*12)));
      p=q;""",
        """      const front=(q[0]-base[0])*eye[0]+(q[1]-base[1])*eye[1]+(q[2]-base[2])*eye[2];
      line(p,q,end<.08?goldTint:side,alpha*(front>.4?.34:1)*(.33+.67*min(1,end*12)));
      const swap=p;p=q;q=swap;""")
    text = replace(text,
        """        const q=path(u),near=min(u,.9-u)<.116;
        const intensity=dot(sub(q,base),eye)>.46?.34:1;
        glow(q,near?tintColor(gold):j%3?tintColor(pearl):side,j===0?.037:.011+.009*t,(j===0?.72:.35)*intensity);""",
        """        path(u,q);
        const near=min(u,.9-u)<.116;
        const front=(q[0]-base[0])*eye[0]+(q[1]-base[1])*eye[1]+(q[2]-base[2])*eye[2];
        const intensity=front>.46?.34:1;
        glow(q,near?goldTint:j%3?pearlTint:side,j===0?.037:.011+.009*t,(j===0?.72:.35)*intensity);""")
    text = replace(text,
        """    const point=h=>plus(plus(origin,a,radius*cos(h)),b,radius*sin(h));
    let p=point(0);
    for(let j=1;j<=steps;j++){
      const q=point(j*tau/steps);
      line(p,q,tintColor(i%4?cyan:gold),density*(.026+.076*pow(1-Math.abs(dot(sub(q,origin),eye))/radius,3)));p=q;
    }
    for(let j=0;j<7;j++)glow(point(time*.17+j*3.5+angle),j===0?gold:pearl,.023,.41*density);""",
        """    const tint=tintColor(i%4?cyan:gold);
    function point(h,out){
      const x=radius*cos(h),y=radius*sin(h);
      out[0]=origin[0]+a[0]*x+b[0]*y;
      out[1]=origin[1]+a[1]*x+b[1]*y;
      out[2]=origin[2]+a[2]*x+b[2]*y;
      return out;
    }
    let p=point(0,[0,0,0]),q=[0,0,0];
    for(let j=1;j<=steps;j++){
      point(j*tau/steps,q);
      const front=(q[0]-origin[0])*eye[0]+(q[1]-origin[1])*eye[1]+(q[2]-origin[2])*eye[2];
      line(p,q,tint,density*(.026+.076*pow(1-Math.abs(front)/radius,3)));
      const swap=p;p=q;q=swap;
    }
    for(let j=0;j<7;j++)glow(point(time*.17+j*3.5+angle,q),j===0?gold:pearl,.023,.41*density);""")
    # Only structural changes need the costly DOM sync. Preserve live expansion
    # immediately, but don't repeatedly rebuild unchanged body-map geometry.
    text = replace(text,
        """    this.set({pose:opts.pose,field:opts.field,expansion:opts.expansion,chakra:opts.selected,
      system:opts.system,labels:opts.labels,overlay:opts.overlay,region:opts.region,play:false});
    this.seek(opts.reducedMotion?0:opts.position_ms/1000);""",
        """    const changed=state.pose!==opts.pose||state.field!==opts.field||
      !$('chakra').checked||state.focus!==opts.selected||
      ($('map').checked?$('system').value:'off')!==opts.system||
      $('showLabels').checked!==opts.labels||state.overlay!==opts.overlay||
      state.region!==opts.region||state.run;
    if(changed)this.set({pose:opts.pose,field:opts.field,expansion:opts.expansion,chakra:opts.selected,
      system:opts.system,labels:opts.labels,overlay:opts.overlay,region:opts.region,play:false});
    else {
      const expansion=100*clamp(opts.expansion,0,1);
      if(Number($('stageSize').value)!==expansion){
        $('stageSize').value=expansion;$('value').textContent=$('stageSize').value+'%';
      }
    }
    this.seek(opts.reducedMotion?0:opts.position_ms/1000);""")
    text = replace(text,
        "$('map').checked=true;$('system').value=opts.system;art=null;",
        "if(!$('map').checked||$('system').value!==opts.system)art=null;\n      $('map').checked=true;$('system').value=opts.system;")
    # The hidden label overlay need not issue replaceChildren every frame.
    text = replace(text,
        "if(!$('showLabels').checked||!$('chakra').checked){labels.replaceChildren();return;}",
        "if(!$('showLabels').checked||!$('chakra').checked){if(labels.childElementCount)labels.replaceChildren();return;}")
    text = replace(text,
        'let ebVisual=null,ebRequested=null,ebGain=1,ebPhase="steady",ebQuiet=0,ebDt=0,ebReset=false;',
        'let ebVisual=null,ebRequested=null,ebGain=1,ebPhase="steady",ebQuiet=0,ebDt=0,ebReset=false;\nlet guidedMotion=null;')
    text = replace(text,
        """  if(state.field==='rebal'||state.overlay)rebal(state.clock);
  if(state.field==='sphere')energyBall(state.clock);
  gl.disable(gl.DEPTH_TEST);
  if($('map').checked)systemMap(state.clock);""",
        """  // The cue position is normalized to the authored sequence, but the
  // field circulation/rotation has its own real-time phase. A 30-minute
  // practice must not stretch one 12-second REBAL cycle to many minutes.
  const motionTime=guidedMotion?guidedMotion.seconds:state.clock;
  if(state.field==='rebal'||state.overlay)rebal(motionTime);
  if(state.field==='sphere')energyBall(motionTime);
  gl.disable(gl.DEPTH_TEST);
  if($('map').checked)systemMap(motionTime);""")
    text = replace(text,
        "if(typeof opts.play==='boolean')state.run=opts.play;",
        """if(typeof opts.play==='boolean'){
      state.run=opts.play;
      if(!opts.play&&guidedMotion)guidedMotion.running=false;
    }""")
    text = replace(text,
        "manual(){state.guide=null;state.run=false;sync();},",
        "manual(){state.guide=null;guidedMotion=null;state.run=false;sync();},")
    text = replace(text,
        "    this.seek(opts.reducedMotion?0:opts.position_ms/1000);",
        """    this.seek(opts.reducedMotion?0:opts.position_ms/1000);
    // Older host samples remain exact stationary snapshots. A live guide
    // sends a separate real-cycle phase and playing signal. Renderer RAF
    // interpolates local motion between bridge snapshots, while the cue
    // sample (including expansion and authored chakra state) remains exact.
    if(Number.isFinite(opts.motion_ms)&&typeof opts.playing==='boolean'){
      const seconds=opts.reducedMotion?0:opts.motion_ms/1000;
      const playing=opts.playing&&!opts.reducedMotion;
      if(guidedMotion&&guidedMotion.running&&playing&&seconds>=guidedMotion.host&&
          Math.abs(seconds-guidedMotion.seconds)<=.45){
        if(seconds!==guidedMotion.host)guidedMotion.correction=seconds-guidedMotion.seconds;
        guidedMotion.host=seconds;
      }else guidedMotion={seconds,host:seconds,running:playing,correction:0};
    }else guidedMotion=null;""")
    text = replace(text,
        "clock:state.clock,playing:state.run,selected:",
        "clock:state.clock,motionClock:guidedMotion?guidedMotion.seconds:state.clock,playing:state.run||Boolean(guidedMotion?.running),selected:")
    text = replace(text,
        """  if(state.run||renderNeeded||(ebMode&&ebPhase!=="steady")){
    const dt=min(.1,max(0,(now-previous)*.001));ebDt=dt;""",
        """  const realDt=previous?max(0,(now-previous)*.001):0,dt=min(.1,realDt);ebDt=dt;
  if(guidedMotion?.running){
    const adjustment=clamp(guidedMotion.correction,-realDt*.15,realDt*.15);
    guidedMotion.seconds+=realDt+adjustment;guidedMotion.correction-=adjustment;
  }
  const movingGuide=guidedMotion?.running&&(state.field!=='off'||state.overlay||$('map').checked);
  if(state.run||movingGuide||renderNeeded||(ebMode&&ebPhase!=="steady")){""")
    text = replace(text,
        "if(state.run){state.clock+=dt*(ebMode?1:state.speed);",
        "if(state.run){state.clock+=(ebMode?dt:realDt*state.speed);")
    text = replace(text,
        "if(state.turn&&(!ebMode||!$('ebReduce').checked))state.yaw+=dt*.22;",
        "if(state.turn&&(!ebMode||!$('ebReduce').checked))state.yaw+=(ebMode?dt:realDt)*.22;")
    text = replace(text,
        "if(state.run&&previous>0&&state.quality==='auto'){",
        "if((state.run||movingGuide)&&previous>0&&state.quality==='auto'){")
    text = replace(text,
        "else {state.slow=true;state.run=false;sync();recent=[];}",
        "else {if(!state.slow){state.slow=true;sync();}recent=[];}")
    text = replace(text,
        "document.addEventListener('visibilitychange',()=>{if(document.hidden&&ebMode){state.run=false;sync();}});",
        """document.addEventListener('visibilitychange',()=>{
  previous=0;
  if(document.hidden&&guidedMotion)guidedMotion.running=false;
  if(document.hidden&&ebMode){state.run=false;sync();}
});""")
    return text

def write_runtime(kind, transform):
    html=ROOT/'android/app/src/stillwater/assets'/kind/'index.html'
    docs=ROOT/'docs/third-party'/kind/'runtime-receipt.json'
    raw=html.read_text()
    updated=transform(raw)
    html.write_text(updated)
    receipt=json.loads(docs.read_text())
    digest=hashlib.sha256(html.read_bytes()).hexdigest()
    receipt['runtime_html_sha256']=digest
    if 'runtime_html_bytes' in receipt:
        receipt['runtime_html_bytes']=html.stat().st_size
    receipt['frame_pacing_adapter_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    docs.write_text(json.dumps(receipt,indent=2,sort_keys=kind=='stillwater-paths')+'\n')

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('kind',choices=['paths','stillwater'])
    args=parser.parse_args()
    write_runtime('stillwater-paths' if args.kind=='paths' else 'stillwater',
                  paths if args.kind=='paths' else stillwater)
