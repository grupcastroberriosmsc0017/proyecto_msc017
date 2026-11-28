(function start(id, spec) {
  const root = document.getElementById(id);
  if (!root || root.dataset.vkReady) return;
  root.dataset.vkReady = "true";
  const ink = "#192d43", blue = "#236a98", grid = "#d9e5ed";
  const colors = [blue, "#008170", "#b34a3b", "#77519c", "#a67210"];
  const fmt = (x, d=3) => x.toLocaleString("es-CL", {maximumFractionDigits:d});
  const element = (tag, name, text) => {
    const item = document.createElement(tag);
    if (name) item.className = name;
    if (text) item.textContent = text;
    return item;
  };
  const control = (label, items, change) => {
    const text = element("label", "vk-select", label);
    const sel = element("select");
    items.forEach(([value, caption]) => {
      const opt = element("option", null, caption);
      opt.value = value;
      sel.append(opt);
    });
    sel.addEventListener("change", change);
    text.append(sel);
    return [text, sel];
  };
  const canvas = (height) => {
    const node = element("canvas");
    node.style.height = height + "px";
    node.setAttribute("aria-label", spec.title);
    node.setAttribute("role", "img");
    return node;
  };
  const prepare = (node, height) => {
    const w = Math.max(280, node.clientWidth);
    const ratio = Math.min(2, window.devicePixelRatio || 1);
    node.width = Math.round(w * ratio);
    node.height = Math.round(height * ratio);
    const cx = node.getContext("2d");
    cx.setTransform(ratio, 0, 0, ratio, 0, 0);
    cx.fillStyle = "#fff";
    cx.fillRect(0, 0, w, height);
    return [cx, w];
  };
  root.replaceChildren();
  root.append(element("div", "vk-title", spec.title));
  if (spec.subtitle) root.append(element("div", "vk-sub", spec.subtitle));
  if (spec.type === "lines") drawLines();
  if (spec.type === "fields") drawFields();
  if (spec.type === "mesh") drawMesh();

  function drawLines() {
    const h = 290, pad = {l:64,r:22,t:15,b:45};
    const bar = element("div", "vk-tools");
    const figure = canvas(h);
    const note = element("div", "vk-foot");
    note.setAttribute("aria-live", "polite");
    const legend = element("div", "vk-legend");
    let mode = 0, zoom = true, view, transforms;
    const [menu, variable] = control("Variable", spec.groups.map((g, i) => [i, g.name]), () => {
      mode = Number(variable.value);
      zoom = true;
      draw();
    });
    bar.append(menu);
    const [win, range] = control("Intervalo", [["detail","Detalle"],["all","Todos los datos"]], () => {
      zoom = range.value === "detail";
      draw();
    });
    if (spec.detail) bar.append(win);
    root.append(bar, figure, legend, note);
    const refresh = new ResizeObserver(draw);
    refresh.observe(figure);
    figure.addEventListener("pointermove", (e) => {
      if (!transforms) return;
      const x = transforms.inverse(e.offsetX);
      if (x < view[0] || x > view[1]) return;
      const gaps = spec.groups[mode].traces.map(t => {
        const i = nearest(t.x, x);
        const distance = Math.abs(t.x[i] - x);
        const tolerance = (view[1] - view[0]) * .025;
        if (spec.detail && distance > tolerance) return null;
        return t.name + " " + fmt(t.y[i], 5);
      }).filter(Boolean);
      note.textContent = spec.xlabel + " " + fmt(x, 4) + " · " + gaps.join("   /   ");
    });
    figure.addEventListener("pointerleave", () => readout());
    draw();

    function readout() {
      note.textContent = "Mueve el cursor por el gráfico para consultar valores.";
    }
    function draw() {
      if (!figure.clientWidth) return;
      const [ctx,w] = prepare(figure,h);
      const series = spec.groups[mode];
      const all = series.traces.flatMap(t => [t.x[0],t.x.at(-1)]);
      view = zoom && spec.detail ? spec.detail.slice() : [Math.min(...all),Math.max(...all)];
      if (view[0] === view[1]) view = [view[0] - .5, view[1] + .5];
      const yd = [];
      series.traces.forEach(t => t.x.forEach((x,i) => {
        if (x >= view[0] && x <= view[1]) yd.push(t.y[i]);
      }));
      if (series.band) yd.push(...series.band);
      let ymin=Infinity, ymax=-Infinity;
      yd.forEach(v => { if(v < ymin) ymin=v; if(v > ymax) ymax=v; });
      if (!Number.isFinite(ymin)) return;
      const delta = (ymax-ymin)*.09 || Math.abs(ymax)*.04 || .1;
      ymin -= delta;
      ymax += delta;
      const rx = w-pad.l-pad.r, ry=h-pad.t-pad.b;
      const X = x => pad.l+(x-view[0])/(view[1]-view[0])*rx;
      const Y = y => pad.t+(ymax-y)/(ymax-ymin)*ry;
      transforms = {inverse: p => view[0]+(p-pad.l)/rx*(view[1]-view[0])};
      if (series.band) {
        ctx.fillStyle = "#dcefe7";
        ctx.fillRect(pad.l,Y(series.band[1]),rx,Y(series.band[0])-Y(series.band[1]));
      }
      ctx.lineWidth=1;
      ctx.font="11px system-ui,sans-serif";
      ctx.fillStyle=ink;
      ctx.strokeStyle=grid;
      for(let i=0;i<5;i++) {
        const y=ymin+(ymax-ymin)*i/4;
        const py=Y(y);
        ctx.beginPath(); ctx.moveTo(pad.l,py);ctx.lineTo(w-pad.r,py);ctx.stroke();
        ctx.textAlign="right";ctx.fillText(fmt(y, 4),pad.l-7,py+4);
      }
      for(let i=0;i<6;i++) {
        const x=view[0]+(view[1]-view[0])*i/5;
        ctx.textAlign="center";ctx.fillText(fmt(x, 3), X(x),h-pad.b+16);
      }
      ctx.fillText(spec.xlabel,w/2,h-6);
      ctx.save();
      ctx.beginPath();ctx.rect(pad.l,pad.t,rx,ry);ctx.clip();
      series.traces.forEach((trace,j) => {
        ctx.strokeStyle=colors[j%colors.length];
        ctx.fillStyle=ctx.strokeStyle;
        ctx.lineWidth=1.65;
        ctx.beginPath();
        let first=true;
        for(let i=0;i<trace.x.length;i++) {
          const px=X(trace.x[i]),py=Y(trace.y[i]);
          if(first){ctx.moveTo(px,py);first=false;}else{ctx.lineTo(px,py);}
        }
        ctx.stroke();
        if(trace.x.length < 50) trace.x.forEach((x,i) => {
          ctx.beginPath();ctx.arc(X(x),Y(trace.y[i]),3.4,0,Math.PI*2);ctx.fill();
        });
      });
      ctx.restore();
      legend.replaceChildren();
      series.traces.forEach((t,i) => {
        const label=element("span",null,t.name);
        label.style.borderLeftColor=colors[i%colors.length];
        legend.append(label);
      });
      if(series.band) legend.append(element("span","vk-band","Banda de referencia"));
      readout();
    }
  }
  function nearest(xs, x) {
    let i=0,j=xs.length-1;
    while(i<j) {
      const m=Math.floor((i+j)/2);
      if(xs[m]<x) i=m+1; else j=m;
    }
    return i>0 && Math.abs(xs[i-1]-x)<Math.abs(xs[i]-x) ? i-1 : i;
  }

  function drawMesh() {
    const bar=element("div","vk-tools");
    const cv=canvas(260);
    const note=element("div","vk-foot");
    const [ml,mesh]=control("Malla",spec.meshes.map((m,i)=>[i,m.name]),render);
    const [zl,zone]=control("Zona",[["all","Canal completo"],["cyl","Detalle del cilindro"]],render);
    if(spec.meshes.length>1)bar.append(ml);
    bar.append(zl);
    root.append(bar,cv,note);
    new ResizeObserver(render).observe(cv);
    render();
    function render(){
      if(!cv.clientWidth)return;
      const data=spec.meshes[Number(mesh.value)];
      const h=260;
      const [ctx,w]=prepare(cv,h);
      const zoom=zone.value==="cyl";
      const [xmin,xmax,ymin,ymax]=zoom ? [.105,.295,.105,.295] : data.bounds;
      const r=Math.min((w-85)/(xmax-xmin),(h-57)/(ymax-ymin));
      const left=(w-r*(xmax-xmin))/2, top=(h-35-r*(ymax-ymin))/2;
      const X=x=>left+(x-xmin)*r, Y=y=>top+(ymax-y)*r;
      ctx.fillStyle="#f4f9fd";
      ctx.fillRect(left,top,(xmax-xmin)*r,(ymax-ymin)*r);
      ctx.save();
      ctx.beginPath();ctx.rect(left,top,(xmax-xmin)*r,(ymax-ymin)*r);ctx.clip();
      ctx.strokeStyle=zoom?"#236a98":"#6689a2";
      ctx.lineWidth=zoom?.68:.43;
      ctx.beginPath();
      data.e.forEach(([a,b])=>{
        const p=data.xy[a],q=data.xy[b];
        ctx.moveTo(X(p[0]),Y(p[1]));ctx.lineTo(X(q[0]),Y(q[1]));
      });
      ctx.stroke();ctx.restore();
      ctx.strokeStyle=grid;
      ctx.strokeRect(left,top,(xmax-xmin)*r,(ymax-ymin)*r);
      ctx.fillStyle=ink;
      ctx.font="11px system-ui,sans-serif";
      ctx.textAlign="center";
      [0,.25,.5,.75,1].forEach(f=>{
        const x=xmin+(xmax-xmin)*f;
        ctx.fillText(fmt(x,2),X(x),Y(ymin)+15);
      });
      ctx.fillText("x [m]", w/2, Y(ymin)+31);
      ctx.textAlign="right";
      [0,.5,1].forEach(f=>{
        const y=ymin+(ymax-ymin)*f;
        ctx.fillText(fmt(y,2),left-7,Y(y)+4);
      });
      ctx.save();ctx.translate(left-43,top+(ymax-ymin)*r/2);ctx.rotate(-Math.PI/2);
      ctx.textAlign="center";ctx.fillText("y [m]",0,0);ctx.restore();
      note.textContent=data.name+" · "+fmt(data.cells,0)+" celdas · "+fmt(data.xy.length,0)+" nodos geométricos";
    }
  }

  function drawFields() {
    const widgets=element("div","vk-tools");
    const gallery=element("div","vk-gallery");
    const note=element("div","vk-foot");
    note.setAttribute("aria-live","polite");
    const key=element("div","vk-color-key");
    const strip=element("div","vk-color-strip");
    const ticks=element("div","vk-color-ticks");
    key.append(strip,ticks);
    const [label,variable]=control("Campo",spec.variables.map((v,i)=>[i,v.name]),render);
    widgets.append(label);
    const [plabel,phase]=control("Fase del ciclo",spec.phases.map((p,i)=>[i,p]),render);
    if(spec.phases.length>1) widgets.append(plabel);
    const [clabel,scale]=control("Escala",[["wake","Detalle de la estela"],["full","Rango de los datos"]],render);
    if(spec.variables.some(v=>v.full)) widgets.append(clabel);
    root.append(widgets,key,gallery,note);
    render();
    function render() {
      const v=spec.variables[Number(variable.value)];
      const slot=Number(phase.value);
      scale.disabled=!v.full;
      const range=scale.value==="full" && v.full ? v.full : v.range;
      strip.style.background=v.kind==="sequential" ?
         "linear-gradient(90deg,#f5f8fd,#1a6f98,#092e4e)" :
         "linear-gradient(90deg,#175285,#f3f6f6,#9e2830)";
      ticks.replaceChildren(...[range[0],(range[0]+range[1])/2,range[1]].map(x=>element("span",null,fmt(x,2))));
      gallery.replaceChildren();
      const names=[];
      spec.cases.forEach(item=>{
        const frame=item.frames[slot];
        names.push(item.name+" "+fmt(frame.time,2)+" s");
        const wrap=element("div","vk-map");
        wrap.append(element("div","vk-map-title",item.name+" · "+fmt(frame.time,2)+" s"));
        const cv=canvas(160);
        wrap.append(cv);
        gallery.append(wrap);
        const raw=decode(frame.maps[v.key]);
        const raster=paint(raw,range,v.kind,v.step);
        const callback=()=>{
          if(!cv.clientWidth)return;
          const [ctx,w]=prepare(cv,160);
          const left=55,right=18,width=w-left-right;
          const height=width*(spec.yr[1]-spec.yr[0])/(spec.xr[1]-spec.xr[0]);
          const panel=Math.min(110,height), top=(122-panel)/2+5;
          const used=panel*(spec.xr[1]-spec.xr[0])/(spec.yr[1]-spec.yr[0]);
          ctx.imageSmoothingEnabled=false;
          ctx.drawImage(raster,left,top,used,panel);
          ctx.strokeStyle=grid;
          ctx.strokeRect(left,top,used,panel);
          ctx.fillStyle=ink;
          ctx.font="10px system-ui,sans-serif";
          ctx.textAlign="center";
          for(let i=0;i<5;i++){
            const x=spec.xr[0]+(spec.xr[1]-spec.xr[0])*i/4;
            ctx.fillText(fmt(x,2),left+used*i/4,top+panel+13);
          }
          ctx.fillText("x [m]",left+used/2,top+panel+29);
          ctx.textAlign="right";
          [0,.5,1].forEach(i=>ctx.fillText(fmt(spec.yr[1]-(spec.yr[1]-spec.yr[0])*i,2),left-5,top+panel*i+3));
          ctx.save();ctx.translate(10,top+panel/2);ctx.rotate(-Math.PI/2);ctx.textAlign="center";ctx.fillText("y [m]",0,0);ctx.restore();
          cv.onpointermove=e=>{
            const a=(e.offsetX-left)/used, b=(e.offsetY-top)/panel;
            if(a<0||a>=1||b<0||b>=1)return;
            const x=spec.xr[0]+(spec.xr[1]-spec.xr[0])*a;
            const y=spec.yr[1]-(spec.yr[1]-spec.yr[0])*b;
            const val=raw[Math.floor(b*spec.ny)*spec.nx+Math.floor(a*spec.nx)];
            const msg=val===-32768?"Fuera del dominio fluido":v.name+" = "+fmt(val*v.step,3);
            note.textContent=item.name+" · x "+fmt(x,3)+" m · y "+fmt(y,3)+" m · "+msg;
          };
        };
        new ResizeObserver(callback).observe(cv);
        callback();
      });
      note.textContent=names.join("   /   ")+" · La escala de color es común por campo.";
    }
    function decode(s) {
      const bytes=Uint8Array.from(atob(s),ch=>ch.charCodeAt(0));
      return new Int16Array(bytes.buffer);
    }
    function paint(raw,range,kind,step) {
      const c=document.createElement("canvas");
      c.width=spec.nx;c.height=spec.ny;
      const ctx=c.getContext("2d");
      const frame=ctx.createImageData(spec.nx,spec.ny);
      const shades=kind==="sequential"?[[245,248,253],[26,111,152],[9,46,78]]:[[23,82,133],[243,246,246],[158,40,48]];
      for(let i=0;i<raw.length;i++){
        const a=raw[i];
        let rgb=[30,43,57];
        if(a!==-32768){
          const z=Math.min(1,Math.max(0,(a*step-range[0])/(range[1]-range[0])));
          const j=z<.5?0:1;
          const f=z*2-j;
          rgb=shades[j].map((v,k)=>Math.round(v+(shades[j+1][k]-v)*f));
        }
        frame.data.set([...rgb,255],i*4);
      }
      ctx.putImageData(frame,0,0);
      return c;
    }
  }
})
